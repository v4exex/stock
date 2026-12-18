# 전 종목 스크리너 (rn기법.md 7절). 일봉 → 선 상태 · 신호 후 미매수 → "내일 후보". 순수 함수
# 분할은 12절대로 처리한다: 마지막 분할일부터 상태를 새로 계산하고, 분할일 하루의 신호는 건너뛴다
from datetime import date

from screening.daily_clean import drop_halted, since_last_split, split_dates
from screening.envelope import envelope_fields
from rn.candidate import Candidate, pick_candidate
from rn.missed import track_missed
from rn.state import Candle, latest_touch_start, scan

Row = dict

def to_candles(rows: list[Row]) -> list[Candle]:
  return [Candle(r['stck_bsop_date'], r['stck_hgpr'], r['stck_lwpr']) for r in rows]

def _usable_rows(rows: list[Row]) -> tuple[list[Row], date | None]:
  # 분할 감지는 정지 봉을 거르기 전에 한다. (쓸 일봉, 마지막 분할일)
  dates = split_dates(rows)
  return drop_halted(since_last_split(rows)), (dates[-1] if dates else None)

def is_current(rows: list[Row], as_of: date) -> bool:
  # 기준일에 정상 거래된 종목만 본다 (거래정지 · 데이터 누락 종목의 옛 후보를 막는다)
  return bool(rows) and rows[-1]['stck_bsop_date'] == as_of and rows[-1]['acml_vol'] > 0

def screen_stock(rows: list[Row]) -> tuple[Candidate | None, int | None, date | None]:
  # 날짜순 일봉 → (후보 선 하나 또는 None, 마지막 종가, 그 후보 선의 상단을 가장 최근에 닿기 시작한 날)
  usable, split_day = _usable_rows(rows)
  if not usable:
    return None, None, None
  candles = to_candles(usable)
  signals, armed = scan(candles)
  signals = [s for s in signals if s.date != split_day]
  missed = track_missed(candles, signals)
  close = usable[-1]['stck_clpr']
  candidate = pick_candidate(armed, close, missed)
  touch = latest_touch_start(candles, candidate.upper) if candidate else None
  return candidate, close, touch

def alert_order(found: dict) -> tuple[bool, int, int]:
  # 알림 정렬 키: Envelope 하단 근접 종목이 먼저(rn/config.py ENVELOPE_*), 그다음 7절대로 상단 터치 후 경과일이 짧은 순, 같으면 시가총액이 큰 순
  return not found.get('env_near', False), found['days_since_touch'], -found['market_cap']

def screen_all(universe: list[dict], rows_by_code: dict[str, list[Row]], as_of: date) -> list[dict]:
  # 유니버스 종목마다 후보를 구해 종목 정보(+ Envelope 하단 근접)와 붙이고, alert_order 순으로 돌려준다
  found = []
  for stock in universe:
    rows = rows_by_code.get(stock['code'], [])
    if not is_current(rows, as_of):
      continue
    candidate, close, touch = screen_stock(rows)
    if candidate:
      # limit_base: 가격제한폭(±30%)의 기준이 되는 전일 종가. 확정 일봉 기준 알림에서는 다음 거래일의 전일 종가가 곧 이 종가다
      found.append({**stock, 'close': close, 'candidate': candidate, 'touch_date': touch,
                    'days_since_touch': (as_of - touch).days, 'limit_base': close,
                    **envelope_fields(_usable_rows(rows)[0], candidate.zone_price)})
  return sorted(found, key=alert_order)
