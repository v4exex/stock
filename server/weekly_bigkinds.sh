#!/usr/bin/env bash
# 빅카인즈 엑셀을 일주일에 한 번 DB에 넣는다 (cron이 부른다: server/crontab, 월요일 03:00)
# backend/data/bigkinds/inbox/*.xlsx → 봇 컨테이너로 복사 → collect.bigkinds로 news에 저장 → 성공한 파일만 processed/로 옮긴다
# 실패한 파일은 inbox에 남아 다음 주에 다시 넣는다 (같은 기사는 다시 넣어도 중복되지 않는다)
# 파일이 없으면 알리지 않고 작업 기록만 남긴다. 손으로 돌리기: bash ~/stock/server/weekly_bigkinds.sh
set -euo pipefail
cd "$(dirname "$0")/.."
source server/notify.sh

DIR=backend/data/bigkinds
INBOX="$DIR/inbox"
DONE="$DIR/processed"
TMP_IN_BOT=/tmp/bigkinds_inbox.xlsx
mkdir -p "$INBOX" "$DONE"

# 수집 · 배포와 겹치지 않는다 (배포는 봇 컨테이너를 다시 만든다)
exec 9>"${TMPDIR:-/tmp}/stock_collect.lock"
if ! flock -n 9; then
  echo "$(date '+%F %T') 수집 · 배포가 돌고 있어 건너뜀"
  notify "⚠️ [서버] 빅카인즈 넣기 건너뜀: 수집 · 배포가 돌고 있습니다. 파일은 inbox에 남아 있습니다"
  record_job bigkinds fail "건너뜀: 수집 · 배포가 돌고 있음"
  exit 1
fi

shopt -s nullglob
files=("$INBOX"/*.xlsx)
if [ "${#files[@]}" -eq 0 ]; then
  echo "$(date '+%F %T') inbox에 파일 없음"
  record_job bigkinds ok "넣을 파일 없음"
  exit 0
fi

# 옮길 곳에 같은 이름이 있으면 앞에 날짜를 붙인다 (덮어쓰지 않는다)
done_path() {
  local name; name="$(basename "$1")"
  if [ -e "$DONE/$name" ]; then echo "$DONE/$(date +%Y%m%d%H%M%S)_$name"; else echo "$DONE/$name"; fi
}

# 파일 하나를 넣고 저장 줄 수를 출력한다. 실패하면 0이 아닌 코드로 끝난다
import_one() {
  local out
  docker compose cp "$1" "bot:$TMP_IN_BOT" >&2 || return 1   # 복사가 안 되면 앞 파일을 다시 넣지 않게 멈춘다
  out="$(docker compose exec -T bot python -m collect.bigkinds "$TMP_IN_BOT" </dev/null 2>&1)"
  echo "$out" >&2
  grep -o '^끝\. 저장 [0-9,]*줄' <<<"$out" | grep -o '[0-9,]*줄' || return 1
}

ok=0; fail=0; total=0; failed=""
for f in "${files[@]}"; do
  echo "$(date '+%F %T') 넣기: $(basename "$f")"
  if saved="$(import_one "$f")"; then
    mv "$f" "$(done_path "$f")"
    echo "  저장 $saved" && ok=$((ok + 1)) && total=$((total + ${saved//[,줄]/}))
  else
    fail=$((fail + 1)); failed="$failed $(basename "$f")"
  fi
done

summary="${ok}개 넣음 · 총 ${total}줄"
echo "$(date '+%F %T') 끝: $summary${failed:+ / 실패:$failed}"
if [ "$fail" -eq 0 ]; then
  notify "✅ [서버] 빅카인즈 $summary"
  record_job bigkinds ok "$summary"
else
  notify "⚠️ [서버] 빅카인즈 ${fail}개 실패:$failed (inbox에 남김). 로그: ~/logs/bigkinds.log"
  record_job bigkinds fail "${fail}개 실패:$failed / $summary"
  exit 1
fi
