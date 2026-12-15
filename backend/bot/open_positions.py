# 한투에서 한도에 세는 보유 종목과 오늘 주문을 조회한다. 실전/모의는 TRADING_MODE를 따른다
import time
from typing import Callable, TypeVar

from kis.account import Account, fetch_balance, parse_account
from kis.market_hours import now_kst
from kis.order import fetch_orders
from kis.session import Session, trading_session
from rn.positions import held_codes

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

def fetch_holdings(account: Account, session: Session) -> list[dict]:
  return with_retry(lambda: fetch_balance(account, session.get)).holdings

def fetch_today_orders(account: Account, session: Session) -> list[dict]:
  return with_retry(lambda: fetch_orders(account, now_kst().date(), get=session.get))

def fetch_held_codes(session: Session | None = None) -> set[str]:
  # 계속 실패하면 예외가 그대로 올라간다. 부르는 쪽이 "알 수 없음"으로 다룬다
  session = session or trading_session()
  return held_codes(fetch_holdings(parse_account(session.account_no), session))
