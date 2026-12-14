# 한투에서 지금 한도에 세는 종목(보유 + 미체결 매수)을 조회한다. 실전/모의는 TRADING_MODE를 따른다
import time
from typing import Callable, TypeVar

from kis.account import fetch_balance, parse_account
from kis.market_hours import now_kst
from kis.order import fetch_orders
from kis.session import Session, trading_session
from rn.positions import open_codes

T = TypeVar('T')
TRIES = 3          # 모의 서버가 가끔 500을 준다. 조회는 반복해도 안전해서 몇 번 다시 시도한다 (주문 POST에는 쓰지 않는다)
WAIT_SECONDS = 1.0

def with_retry(fn: Callable[[], T], tries: int = TRIES, wait: float = WAIT_SECONDS, sleep: Callable[[float], None] = time.sleep) -> T:
  for attempt in range(tries):
    try:
      return fn()
    except Exception:
      if attempt == tries - 1:
        raise
      sleep(wait)

def fetch_open_codes(session: Session | None = None) -> set[str]:
  # 계속 실패하면 예외가 그대로 올라간다. 부르는 쪽이 "알 수 없음"으로 다룬다
  session = session or trading_session()
  account = parse_account(session.account_no)
  holdings = with_retry(lambda: fetch_balance(account, session.get)).holdings
  orders = with_retry(lambda: fetch_orders(account, now_kst().date(), get=session.get))
  return open_codes(holdings, orders)
