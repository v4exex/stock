# 비교 전략의 단일 매수 거래 시뮬레이션 (비교 백테스트). 순수 함수
# 신호 다음 거래일 시가에 사서, 하루씩 일봉을 넘기며 손절 · 익절 · 청산 신호 · 만기 중 먼저 오는 쪽으로 전량 판다
# 정리 규칙은 RN(rn/position.py)과 맞춘다: 만기는 매수일 + hold_days가 지난 첫 거래일 시가, 신호는 신호 다음 거래일 시가
# 손절 · 익절은 지정가처럼 다룬다: 시가가 이미 넘었으면 시가, 아니면 그 가격. 같은 날 둘 다 닿으면 손절이 먼저(보수적)
# 매수한 날의 저가 · 고가도 손절 · 익절에 쓴다 (시가에 샀으므로)
from datetime import timedelta
from decimal import Decimal
from fractions import Fraction

from rn.fill import Entry
from rn.position import Buy, Exit, Trade
from rn.tick import ceil_to_tick, floor_to_tick

def stop_price(entry_price: int, stop: float) -> int:
  return floor_to_tick(Decimal(entry_price) * (1 - Decimal(str(stop))))

def take_price(entry_price: int, take: float | None) -> int | None:
  return None if take is None else ceil_to_tick(Decimal(entry_price) * (1 + Decimal(str(take))))

def intraday_exit(row: dict, stop: int, take: int | None) -> tuple[int, str] | None:
  # 그날 장중에 손절 · 익절에 닿았으면 (체결가, 사유). 손절 우선
  if row['stck_lwpr'] <= stop:
    return min(row['stck_oprc'], stop), '손절'
  if take is not None and row['stck_hgpr'] >= take:
    return max(row['stck_oprc'], take), '익절'
  return None

def simulate(entry: Entry, rows: list[dict], start: int, exit_flags: list[bool], amount: int,
             stop: float, take: float | None, hold_days: int) -> Trade:
  # rows[start]가 매수일(entry.date)이고 entry.price가 그날 시가. exit_flags[i]는 rows[i] 종가에 청산 조건이 참이었는가
  qty = Fraction(amount, entry.price)
  buys = (Buy(entry.date, entry.price, amount),)
  stop_at, take_at = stop_price(entry.price, stop), take_price(entry.price, take)
  last_day = entry.date + timedelta(days=hold_days)
  pending = False   # 어제 종가에 청산 신호가 났다 → 오늘 시가에 판다
  for i in range(start, len(rows)):
    row = rows[i]
    day = row['stck_bsop_date']
    if i > start and (pending or day > last_day):
      return Trade(entry, buys, (Exit(day, row['stck_oprc'], qty, '신호' if pending else '만기'),), True)
    hit = intraday_exit(row, stop_at, take_at)
    if hit:
      return Trade(entry, buys, (Exit(day, hit[0], qty, hit[1]),), True)
    pending = exit_flags[i]
  return Trade(entry, buys, (), False)
