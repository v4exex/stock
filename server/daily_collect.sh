#!/usr/bin/env bash
# 서버에서 매일 장 마감 뒤 수집을 돌린다 (cron이 부른다: server/crontab). 봇 컨테이너가 켜져 있어야 한다
# 손으로 돌리기: bash ~/stock/server/daily_collect.sh
set -euo pipefail
cd "$(dirname "$0")/.."

# 앞 수집이 아직 돌고 있으면 겹쳐 돌리지 않는다
exec 9>"${TMPDIR:-/tmp}/stock_collect.lock"
flock -n 9 || { echo "$(date '+%F %T') 앞 수집이 아직 돌고 있어 건너뜀"; exit 1; }

echo "$(date '+%F %T') 수집 시작"
code=0
docker compose exec -T bot python -m collect.run_all </dev/null || code=$?
echo "$(date '+%F %T') 수집 끝 (종료 코드 $code)"
exit "$code"
