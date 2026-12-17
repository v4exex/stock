#!/usr/bin/env bash
# 서버에 새 코드를 올린다: git pull → 이미지 다시 만들기 → (DB 구조가 바뀌었으면 백업 뒤 마이그레이션) → 바뀐 컨테이너만 다시 켜기 → 상태 확인
# 컨테이너: db · bot(텔레그램 봇) · api(웹 API) · web(웹 화면, nginx)
# 사용: bash ~/stock/server/deploy.sh          (15:55~16:05에는 멈춘다)
#       bash ~/stock/server/deploy.sh --force  (시각 검사만 건너뛴다. 수집 중이면 여전히 멈춘다)
# 직접 터미널에서 돌리는 것이라 텔레그램으로 알리지 않는다
set -euo pipefail
cd "$(dirname "$0")/.."

# 1) 수집 중이면 멈춘다: 수집은 봇 컨테이너 안에서 돌아 봇을 다시 켜면 같이 끊긴다
#    daily_collect.sh와 같은 잠금을 배포가 끝날 때까지 잡고 있어서, 배포 중에는 수집도 시작하지 않는다
exec 9>"${TMPDIR:-/tmp}/stock_collect.lock"
flock -n 9 || { echo "수집이 돌고 있어 배포하지 않습니다. 끝난 뒤(~/logs/collect.log의 '수집 끝') 다시 실행하세요"; exit 1; }

# 2) 16:00 2차 예약 · 예약 취소와 겹치지 않게 한다 (봇이 그 시각에 꺼져 있으면 켤 때 따라잡지만, 일부러 겹치지 않는다)
now="$(date +%H%M)"
if [ "${1:-}" != "--force" ] && [ "$now" -ge 1555 ] && [ "$now" -le 1605 ]; then
  echo "15:55~16:05에는 배포하지 않습니다 (16:00 2차 예약). 16:05 뒤에 하거나 --force를 붙이세요"
  exit 1
fi

# 3) 코드 받기. 앞으로 감기(fast-forward)만 한다: 서버에서 고친 파일과 충돌하면 여기서 멈추고 아무것도 다시 켜지 않는다
echo "── git pull"
git pull --ff-only

# 4) 이미지만 먼저 만든다 (아직 컨테이너는 그대로 돈다)
echo "── docker compose build"
docker compose build

# 5) DB 구조가 바뀌었으면(alembic/versions에 새 파일) 백업한 뒤 마이그레이션한다
alembic_rev() { docker compose run --rm --no-deps -T bot alembic "$1" </dev/null 2>/dev/null | awk 'NF {print $1}' | tail -n 1; }
current="$(alembic_rev current)"
head="$(alembic_rev heads)"
if [ -z "$head" ]; then
  echo "❌ 마이그레이션 상태를 읽지 못했습니다 (db가 떠 있는지 확인: docker compose ps)"
  exit 1
fi
if [ "$current" != "$head" ]; then
  echo "── DB 구조 변경: ${current:-없음} → $head. 먼저 백업합니다"
  bash server/backup_db.sh
  docker compose run --rm --no-deps -T bot alembic upgrade head </dev/null
else
  echo "── DB 구조 변경 없음 ($head)"
fi

# 6) 바뀐 컨테이너만 다시 만든다 (DB 데이터는 볼륨에 남는다. down -v는 쓰지 않는다)
echo "── docker compose up -d"
docker compose up -d

# 7) 떠 있는지 본다. 설정 오류(.env의 잘못된 값 등)면 켜졌다가 곧 꺼지므로 조금 기다렸다 본다
sleep 5
echo "── 상태"
docker compose ps
echo "── 봇 로그 (최근 15줄)"
docker compose logs --tail 15 bot
running="$(docker compose ps --status running --services)"
missing=""
for service in bot api web; do
  grep -qx "$service" <<<"$running" || missing="$missing $service"
done
if [ -n "$missing" ]; then
  echo "❌ 떠 있지 않은 컨테이너:$missing — docker compose logs --tail 50 <이름> 으로 확인하세요"
  exit 1
fi
echo "✅ 배포 끝 ($(git log -1 --format='%h %s')). 웹: http://192.168.219.106 (집) · http://100.66.119.17 (Tailscale)"
