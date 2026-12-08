# 1차 매수 체결 판정 (rn기법.md 8절, 백테스트용). 순수 함수
# 신호(rn_state.Signal)가 난 날이 체결일이다. 여기서는 그날 실제로 몇 원에 체결됐는지만 정한다
from typing import NamedTuple

from rn_state import Signal

class Entry(NamedTuple):
  date: object
  lower: int        # 선 L
  upper: int        # 위쪽 선 U
  zone_price: int   # 걸어 둔 지정가
  price: int        # 실제 체결가
  armed_since: object = None   # 그 선의 상단을 마지막으로 터치한 날 (경과일 분석용)

def first_buy_fill(open_price: int, low: int, zone_price: int) -> int | None:
  # 저가가 zone_price 이하이면 체결. 시가가 이미 zone_price 이하(갭하락)이면 시가, 아니면 zone_price에 체결한다
  # zone_price를 인자로 받는 이유: 오버슈팅 실험(9절)이 지정가를 바꿔 같은 함수를 쓰게 하려는 것
  if low > zone_price:
    return None
  return open_price if open_price <= zone_price else zone_price

def entry_from_signal(signal: Signal, row: dict) -> Entry | None:
  # 신호와 그날 일봉 → 체결 기록. 체결되지 않으면 None
  price = first_buy_fill(row['stck_oprc'], row['stck_lwpr'], signal.zone_price)
  if price is None:
    return None
  return Entry(signal.date, signal.lower, signal.upper, signal.zone_price, price, signal.armed_since)

def entries_from_signals(signals: list[Signal], rows: list[dict]) -> list[Entry]:
  # rows는 신호를 구한 때와 같은 일봉 목록이어야 한다 (날짜로 찾는다)
  by_date = {r['stck_bsop_date']: r for r in rows}
  entries = (entry_from_signal(s, by_date[s.date]) for s in signals)
  return [e for e in entries if e is not None]
