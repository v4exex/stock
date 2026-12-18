#!/usr/bin/env bash
# 서버에서 매일 장 마감 뒤 수집을 돌린다 (cron이 부른다: server/crontab). 봇 컨테이너가 켜져 있어야 한다
# 실패했을 때만 텔레그램으로 알린다(웹 알림에도 남는다). 성공은 작업 로그(job_runs)에만 남긴다 [사용자, 2026-12-18]
# 실패한 단계 이름은 collect.run_all의 마지막 줄 "끝. 실패: ..."에서 읽는다
# 손으로 돌리기: bash ~/stock/server/daily_collect.sh
set -euo pipefail
cd "$(dirname "$0")/.."
source server/notify.sh
day="$(date '+%m-%d')"

# 앞 수집이 아직 돌고 있으면 겹쳐 돌리지 않는다
exec 9>"${TMPDIR:-/tmp}/stock_collect.lock"
if ! flock -n 9; then
  echo "$(date '+%F %T') 앞 수집이 아직 돌고 있어 건너뜀"
  notify "⚠️ [서버] $day 수집 건너뜀: 앞 수집이 아직 돌고 있습니다"
  record_job collect fail "건너뜀: 앞 수집이 아직 돌고 있음"
  exit 1
fi

out="$(mktemp)"
trap 'rm -f "$out"' EXIT

echo "$(date '+%F %T') 수집 시작"
code=0
docker compose exec -T bot python -m collect.run_all </dev/null 2>&1 | tee "$out" || code=$?
echo "$(date '+%F %T') 수집 끝 (종료 코드 $code)"

# "끝. 실패: 없음" 또는 "끝. 실패: 뉴스, 공시". 이 줄이 없으면 수집이 끝까지 돌지 못한 것이다 (봇 컨테이너가 꺼짐 등)
result="$(grep '^끝\. 실패:' "$out" | tail -n 1 || true)"
if [ -z "$result" ]; then
  notify "❌ [서버] $day 수집이 끝까지 돌지 않았습니다 (종료 코드 $code). docker compose ps 로 봇 컨테이너를 확인하세요"
  record_job collect fail "끝까지 돌지 않음 (종료 코드 $code)"
elif [ "$code" -eq 0 ]; then
  record_job collect ok "${result#끝. }"
else
  notify "⚠️ [서버] $day 수집 끝 — ${result#끝. }. 로그: ~/logs/collect.log"
  record_job collect fail "${result#끝. }"
fi
exit "$code"
