# 1차 주문 기록(rn_entries) 한 줄 만들기와 중복 주문 키 만들기 (rn기법.md 12절). 순수 함수: DB는 건드리지 않는다
from datetime import date
from typing import Iterable

from rn.candidate import Candidate

ACCOUNT_TYPES = {'live': 'live', 'mock': 'paper'}   # TRADING_MODE → rn_entries.account_type (live: 실전, paper: 모의)

def account_type(trading_mode: str) -> str:
  # 주문을 낼 수 있는 모드(live · mock)만 기록한다. off는 주문이 없으니 기록도 없다
  if trading_mode not in ACCOUNT_TYPES:
    raise ValueError(f"주문 모드가 아니라 기록할 수 없습니다: {trading_mode}")
  return ACCOUNT_TYPES[trading_mode]

def entry_row(*, order: dict, ord_dt: date, code: str, as_of: date, candidate: Candidate, hold_days: int, qty: int, price: int,
              trading_mode: str) -> dict:
  # order는 kis.order.place_buy의 결과(odno 포함). zone_price는 가격을 바꿔 주문해도 알림의 원래 값을 남긴다
  return {
    'ord_dt': ord_dt, 'odno': order['odno'], 'pdno': code, 'account_type': account_type(trading_mode), 'as_of': as_of,
    'rn_lower': candidate.lower, 'rn_upper': candidate.upper, 'zone_price': candidate.zone_price, 'hold_days': hold_days,
    'ord_qty': qty, 'ord_unpr': price, 'tot_ccld_qty': None, 'tot_ccld_amt': None, 'filled_dt': None,   # 체결 사실은 마감 뒤 체결 확인 때 채운다
  }

def placed_keys(entries: Iterable[tuple[str, date]]) -> set[tuple[str, date, str]]:
  # (종목코드, 알림 기준일) 목록 → order_guard.check_order의 placed 키. rn_entries는 1차 주문만 담으므로 'first'다
  return {(code, as_of, 'first') for code, as_of in entries}
