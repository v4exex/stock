# 장중 현재가 기준 후보 (rn기법.md 12절 · 버튼용). 오늘 장중 봉을 받아 확정 일봉 뒤에 붙여 계산하고 DB에는 저장하지 않는다
# 같은 날 상단 · 하단이 모두 닿은 선은 6절 규칙 그대로 체결을 기록하지 않는다 (장중에도 같은 규칙)
from datetime import date
from typing import Callable

from kis.daily import fetch_page
from screening.screener import screen_all

Row = dict

def with_live_bar(rows: list[Row], bar: Row) -> list[Row]:
  # 확정 일봉에 같은 날짜 행이 있으면(장중에 저장된 반쪽 행) 장중 봉으로 바꾼다
  return [r for r in rows if r['stck_bsop_date'] < bar['stck_bsop_date']] + [bar]

def fetch_live_bars(
  codes: list[str], today: date, fetch: Callable[[str, date, date], list[Row]] = fetch_page,
) -> tuple[dict[str, Row], list[str]]:
  # 종목마다 오늘 봉 한 건을 받는다 → (종목 → 오늘 봉, 실패한 종목). 오늘 봉이 없는 종목(휴장 · 정지)은 건너뛴다
  bars, failed = {}, []
  for code in codes:
    try:
      page = fetch(code, today, today)
    except Exception:
      failed.append(code)
      continue
    bar = next((r for r in page if r['stck_bsop_date'] == today), None)
    if bar:
      bars[code] = bar
  return bars, failed

def screen_now(universe: list[dict], rows_by_code: dict[str, list[Row]], live_bars: dict[str, Row], today: date) -> list[dict]:
  # 확정 일봉 + 오늘 장중 봉으로 후보를 구한다. 오늘 봉이 없는 종목은 screen_all이 걸러낸다
  merged = {code: with_live_bar(rows, live_bars[code]) if code in live_bars else rows for code, rows in rows_by_code.items()}
  return [{**f, 'limit_base': prev_close(rows_by_code[f['code']], today, f['close'])} for f in screen_all(universe, merged, today)]

def prev_close(rows: list[Row], today: date, default: int) -> int:
  # 오늘 이전 마지막 확정 종가 = 장중 가격제한폭의 기준 (없으면 default)
  past = [r for r in rows if r['stck_bsop_date'] < today]
  return past[-1]['stck_clpr'] if past else default
