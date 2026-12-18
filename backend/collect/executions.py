# 내 계좌 체결(한투)을 trade_executions에 쌓는다 (spec/05-차트.md "내 포지션"). 기법 꼬리표도 이때 붙인다
# 매일 수집(collect.run_all)에서는 최근 CATCH_UP_DAYS일(서버가 꺼졌던 날 따라잡기), 처음 한 번은 --since로 과거를 채운다
# 하루씩 조회한다: 한투는 한 번에 100줄까지만 주는데(연속조회 안 함) 하루에 100건을 넘게 체결할 일은 없다
# 3개월 이전 날은 다른 TR(CTSC9215R)로 받는다. 계좌는 TRADING_MODE가 mock이면 모의, 그 밖(off · live)은 실전 (조회만 한다)
# 사용: uv run python -m collect.executions                 (최근 7일)
#       uv run python -m collect.executions --since 2025-03-01
import sys
import time
from datetime import date, datetime, timedelta
from typing import Callable

from sqlalchemy.orm import Session

from bot.execution_store import load_rn_entries, load_rn_seconds, save_executions
from bot.open_positions import with_retry
from config import settings
from database import engine
from kis.account import parse_account
from kis.market_hours import now_kst
from kis.order import CCLD_PAGE_MAX, fetch_executions
from kis.session import trading_session
from rn.chart_position import tag_all

BROKER = 'kis'
CATCH_UP_DAYS = 7
INNER_DAYS = 89   # 이 날 수 안쪽은 '3개월 이내' 조회, 더 오래된 날은 '3개월 이전' 조회
SELL = '01'       # 한투 sll_buy_dvsn_cd (02는 매수)
WAIT = {False: 0.1, True: 0.6}   # 호출 사이 쉬는 초 (실전 · 모의). 모의투자는 초당 호출 제한이 낮다

FetchDay = Callable[[date, bool], list[dict]]   # (날짜, 3개월 이전인가) → 그날 체결 줄들 (한투 응답, kis.order.to_order 모양)

def weekdays(start: date, end: date) -> list[date]:
  return [start + timedelta(days=i) for i in range((end - start).days + 1) if (start + timedelta(days=i)).weekday() < 5]

def is_before(day: date, today: date) -> bool:
  return day < today - timedelta(days=INNER_DAYS)

def to_row(order: dict, account: str) -> dict:
  # 한투 체결조회 한 줄 → trade_executions 한 줄 (꼬리표는 아직 없음)
  return {
    'broker': BROKER, 'account': account, 'ord_dt': datetime.strptime(order['ord_dt'], '%Y%m%d').date(), 'order_id': order['odno'],
    'ord_tmd': order.get('ord_tmd') or None, 'stck_shrn_iscd': order['pdno'], 'name': order.get('prdt_name') or None,
    'side': 'sell' if order.get('sll_buy_dvsn_cd') == SELL else 'buy', 'order_price': order.get('ord_unpr'),
    'qty': order.get('tot_ccld_qty', 0), 'amount': order.get('tot_ccld_amt', 0),
  }

def fetch_rows(fetch_day: FetchDay, days: list[date], today: date, account: str, sleep: Callable[[float], None] = time.sleep, wait: float = 0.1) -> list[dict]:
  # 날짜마다 조회해 체결된 줄만 모은다. 한 날이 100줄이면 빠진 줄이 있을 수 있어 알린다
  rows = []
  for day in days:
    orders = fetch_day(day, is_before(day, today))
    if len(orders) >= CCLD_PAGE_MAX:
      print(f'⚠️ {day} 체결이 {CCLD_PAGE_MAX}줄 이상이라 일부가 빠졌을 수 있습니다', flush=True)
    rows += [to_row(o, account) for o in orders if o.get('tot_ccld_qty')]
    sleep(wait)
  return rows

def collect(since: date, today: date) -> int:
  # 실제 연결: 한투 조회 → 꼬리표 → 저장. 저장한 줄 수
  mock = settings.TRADING_MODE == 'mock'
  kis, account = trading_session(settings.TRADING_MODE), 'paper' if mock else 'live'
  acct = parse_account(kis.account_no)
  fetch_day = lambda day, before: with_retry(lambda: fetch_executions(acct, '', day, day, kis.get, before=before, mock=mock))
  rows = fetch_rows(fetch_day, weekdays(since, today), today, account, wait=WAIT[mock])
  with Session(engine) as db, db.begin():
    tagged = tag_all(rows, load_rn_entries(db, account), load_rn_seconds(db, account))
    return save_executions(db, tagged)

def parse_since(args: list[str], today: date) -> date:
  if '--since' in args:
    return date.fromisoformat(args[args.index('--since') + 1])
  return today - timedelta(days=CATCH_UP_DAYS)

if __name__ == '__main__':
  today = now_kst().date()
  since = parse_since(sys.argv[1:], today)
  print(f'체결 수집 {since} ~ {today} ({"모의" if settings.TRADING_MODE == "mock" else "실전"} 계좌)', flush=True)
  print(f'끝. 저장 {collect(since, today):,}줄')
