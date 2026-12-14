# 새 1차 주문 한도(rn기법.md 9절)에 세는 종목: 보유 중인 종목 + 미체결(잔량이 남은) 매수 주문이 걸린 종목. 순수 함수
from typing import Iterable

def is_pending_buy(order: dict) -> bool:
  # 매수이고 잔량이 남아 있는 주문 (일부 체결 포함). 취소된 주문과 매도는 센다고 보지 않는다
  name = order.get('sll_buy_dvsn_cd_name', '')
  return '매수' in name and '취소' not in name and order.get('cncl_yn') != 'Y' and order.get('rmn_qty', 0) > 0

def open_codes(holdings: Iterable[dict], orders: Iterable[dict]) -> set[str]:
  # holdings는 kis.account의 보유 종목(pdno), orders는 kis.order.fetch_orders의 오늘 주문
  return {h['pdno'] for h in holdings} | {o['pdno'] for o in orders if is_pending_buy(o)}
