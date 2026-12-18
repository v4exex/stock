#!/usr/bin/env bash
# 빅카인즈 주간 특징주 엑셀을 호스트 Playwright로 받아 inbox/에 넣는다 (cron: server/crontab, 일요일 22:30)
# 웹 작업 로그(bigkinds_fetch)에는 성공 · 실패 모두 남기고, 텔레그램 알림은 실패했을 때만 이 스크립트에서 보낸다
# 손으로 돌리기: bash ~/stock/server/weekly_bigkinds_fetch.sh
set -euo pipefail
cd "$(dirname "$0")/.."
source server/notify.sh
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"

out=""
ok_summary=""

finish() {
  # 어느 줄에서 멈췄든(set -e) 여기로 온다. 임시 로그를 지우고 작업 로그 · 실패 알림을 남긴다
  local code=$?
  local err=""
  if [ -n "$out" ] && [ -f "$out" ]; then
    err="$(grep '^실패: ' "$out" | tail -n 1 || true)"
    err="${err#실패: }"
    if [ -z "$err" ]; then
      err="$(grep -v '^[[:space:]]*$' "$out" | tail -n 1 || true)"
    fi
    rm -f "$out"
  fi
  if [ "$code" -eq 0 ] && [ -n "$ok_summary" ]; then
    record_job bigkinds_fetch ok "$ok_summary"
  else
    err="${err:-실패 (종료 코드 $code)}"
    err="${err:0:200}"
    notify "⚠️ [서버] 빅카인즈 받기 실패: $err"
    record_job bigkinds_fetch fail "$err"
    [ "$code" -ne 0 ] || exit 1
  fi
}
trap finish EXIT

out="$(mktemp)"
echo "$(date '+%F %T') 빅카인즈 주간 수집 시작"
(cd backend && uv run --group crawl python -m collect.bigkinds_weekly </dev/null) 2>&1 | tee "$out"

# "완료: [특징주]20261209~20261218.xlsx · 768건 (검색 768건)" → "[특징주]20261209~20261218.xlsx · 768건"
done_line="$(grep '^완료: ' "$out" | tail -n 1 || true)"
ok_summary="${done_line#완료: }"
ok_summary="${ok_summary% (*}"
echo "$(date '+%F %T') 빅카인즈 주간 수집 끝: $ok_summary"
