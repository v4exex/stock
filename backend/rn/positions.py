# 보유 한도(rn기법.md 9절): 한도에 세는 것은 체결되어 보유 중인 종목뿐이다. 미체결 주문은 세지 않는다 (RN존 매수는 많이 떨어져야 체결돼서 주문만 여러 종목에 걸어 둘 수 있다)
# 보유가 한도(MAX_POSITIONS)에 차면 아직 체결되지 않은 새 종목의 매수 주문은 취소한다. 순수 함수
from typing import Iterable

from rn.config import MAX_POSITIONS

def is_pending_buy(order: dict) -> bool:
  # 매수이고 잔량이 남아 있는 주문 (일부 체결 포함). 취소된 주문과 매도는 세지 않는다
  name = order.get('sll_buy_dvsn_cd_name', '')
  return '매수' in name and '취소' not in name and order.get('cncl_yn') != 'Y' and order.get('rmn_qty', 0) > 0

def held_codes(holdings: Iterable[dict]) -> set[str]:
  # holdings는 kis.account의 보유 종목(pdno)
  return {h['pdno'] for h in holdings}

def excess_pending_buys(holdings: Iterable[dict], orders: Iterable[dict], limit: int = MAX_POSITIONS) -> list[dict]:
  # 보유가 한도 이상이면 취소할 주문: 보유하지 않은 종목의 미체결 매수. 이미 보유한 종목의 미체결(2차 매수 등)은 기법의 일부라 남긴다
  held = held_codes(holdings)
  if len(held) < limit:
    return []
  return [o for o in orders if is_pending_buy(o) and o['pdno'] not in held]
