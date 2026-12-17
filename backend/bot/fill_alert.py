# 장중 체결 알림 (continue.md 할 일 3): 자동 취소가 1분마다 받는 오늘 주문 목록에서 체결 수량이 늘어난 주문만 알린다
# 조회를 따로 하지 않는다(bot.auto_cancel.check_once가 받은 목록을 쓴다). 매수 · 매도 모두, 늘어난 만큼만 알린다
# 봇을 켠 뒤 첫 목록은 기준값으로만 쓴다: 다시 켤 때마다 이미 체결된 주문을 또 알리지 않게. DB 기록(체결 확정)은 15:45 체결 확인이 한다
from typing import Iterable

FillKey = tuple[str, str]   # (ord_dt, odno): 주문번호는 날마다 다시 매겨질 수 있어 주문일과 함께 쓴다

class FillMemory:
  # 켜 있는 동안 주문별 누적 체결 수량을 기억한다. ready가 False면 아직 기준값이 없다
  def __init__(self) -> None:
    self.seen: dict[FillKey, int] = {}
    self.ready = False

def fill_key(order: dict) -> FillKey:
  return order['ord_dt'], order['odno']

def filled_now(orders: Iterable[dict]) -> dict[FillKey, int]:
  return {fill_key(o): o.get('tot_ccld_qty', 0) for o in orders if o.get('tot_ccld_qty', 0) > 0}

def new_fills(orders: Iterable[dict], seen: dict[FillKey, int]) -> list[tuple[dict, int]]:
  # (주문, 이번에 늘어난 체결 수량). 처음 보는 주문은 0에서 늘어난 것으로 본다
  return [(o, o.get('tot_ccld_qty', 0) - seen.get(fill_key(o), 0)) for o in orders if o.get('tot_ccld_qty', 0) > seen.get(fill_key(o), 0)]

def side(order: dict) -> str:
  name = order.get('sll_buy_dvsn_cd_name', '')
  return '매도' if '매도' in name else '매수' if '매수' in name else name or '주문'

def fill_line(order: dict, added: int) -> str:
  total, amount = order.get('tot_ccld_qty', 0), order.get('tot_ccld_amt', 0)
  average = f' · 평균 {amount // total:,}원' if total and amount else ''
  return (f"· {order.get('prdt_name') or order['pdno']} ({order['pdno']}) {side(order)} {added:,}주 체결 "
          f"(누적 {total:,}/{order.get('ord_qty', 0):,}주{average}) · 주문번호 {order['odno']}")

def fills_text(label: str, fills: list[tuple[dict, int]]) -> str | None:
  if not fills:
    return None
  return '\n'.join([f'💰 [{label}] 체결'] + [fill_line(o, n) for o, n in fills])

def check_fills(label: str, orders: list[dict], memory: FillMemory) -> str | None:
  # 늘어난 체결을 글로 돌려주고 기억을 지금 값으로 바꾼다. 첫 호출은 기준값만 잡고 None
  text = fills_text(label, new_fills(orders, memory.seen)) if memory.ready else None
  memory.seen, memory.ready = filled_now(orders), True
  return text
