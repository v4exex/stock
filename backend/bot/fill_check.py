# 1차 주문의 체결을 확인해 rn_entries에 체결일(filled_dt) · 체결 수량 · 체결 금액을 채운다 (rn기법.md 12절). 마감 뒤 하루 한 번 돌리는 것이 목적이다
# 1차는 일반 지정가라 낸 날 장이 끝나면 사라진다. 그래서 체결일 = 주문일이고, 일부 체결도 체결로 본다 (남은 수량은 사용자가 따로 주문한다)
# 체결된 주문은 사라지지 않아 봇이 꺼져 있던 날도 나중에 확인할 수 있다 — 최근 CATCH_UP_DAYS일 안에 낸 주문까지 따라잡는다
# 낸 날 장 마감 전에는 체결이 더 늘 수 있어 확인하지 않는다 (include_today=False): 지금까지의 일부 체결을 최종 값으로 적는 일을 막는다
# 사용: uv run python -m bot.fill_check   (TRADING_MODE가 live 또는 mock일 때. 기록의 account_type이 지금 모드와 같은 줄만 확인한다)
import sys
from datetime import date, timedelta
from typing import Callable

from sqlalchemy.orm import Session

from bot.entry_store import load_unfilled_entries, mark_filled
from bot.fill_text import fill_text, failure_text, holding_line
from bot.open_positions import fetch_holdings, with_retry
from bot.second_text import MOCK_NOTE
from config import settings
from database import engine
from kis.account import parse_account
from kis.market_hours import now_kst
from kis.order import fetch_orders
from kis.session import Session as KisSession, trading_session
from rn.entry import account_type

CATCH_UP_DAYS = 3   # 봇이 꺼져 있던 날을 따라잡는 범위. 체결 안 된 주문은 낸 날 만료되지만 체결된 주문의 체결일을 놓치지 않으려는 것이다

Fetch = Callable[[date, str, str], list[dict]]   # (주문일, 종목코드, 주문번호) → 그 주문의 체결조회 줄들

def fill_totals(orders: list[dict]) -> dict:
  # 한 주문번호의 줄들(원 주문 + 취소 주문)을 합친다. 취소 주문 줄은 체결 0이라 값에 영향이 없다
  return {
    'tot_ccld_qty': sum(o.get('tot_ccld_qty', 0) for o in orders),
    'tot_ccld_amt': sum(o.get('tot_ccld_amt', 0) for o in orders),
    'prdt_name': next((o['prdt_name'] for o in orders if o.get('prdt_name')), ''),
  }

def due_entries(entries: list[dict], mode_account_type: str, today: date, include_today: bool) -> list[dict]:
  # 지금 모드의 계좌 기록만 확인한다 (모의 주문번호를 실전 계좌로 조회하는 일을 막는다). 장 마감 전에는 오늘 주문을 뺀다
  return [e for e in entries if e['account_type'] == mode_account_type and (include_today or e['ord_dt'] < today)]

def check_fills(entries: list[dict], fetch: Fetch) -> tuple[list[dict], list[tuple[dict, Exception]]]:
  # (체결된 기록 + 체결 합계, (확인에 실패한 기록, 오류)). 한 건이 실패해도 나머지는 계속 확인한다. 체결 수량이 하나라도 있으면 체결이다
  filled, failed = [], []
  for entry in entries:
    try:
      totals = fill_totals(fetch(entry['ord_dt'], entry['pdno'], entry['odno']))
    except Exception as error:
      failed.append((entry, error))
      continue
    if totals['tot_ccld_qty'] > 0:
      filled.append({**entry, **totals})
  return filled, failed

def run_fill_check(mode: str, today: date, include_today: bool, kis: KisSession | None = None) -> tuple[list[dict], list[tuple[dict, Exception]]]:
  # 실제 연결: 확인할 기록 읽기 → 한투 조회 → 체결 기록. 새로 체결로 확인한 기록과 실패한 기록을 돌려준다
  kis = kis or trading_session(mode)
  account = parse_account(kis.account_no)
  fetch = lambda day, code, odno: with_retry(lambda: fetch_orders(account, day, code, odno, kis.get))
  with Session(engine) as db:
    entries = due_entries(load_unfilled_entries(db, today - timedelta(days=CATCH_UP_DAYS)), account_type(mode), today, include_today)
  filled, failed = check_fills(entries, fetch)
  with Session(engine) as db, db.begin():
    for entry in filled:
      mark_filled(db, entry)
  return filled, failed

def holdings_by_code(kis: KisSession) -> dict[str, dict] | None:
  # 지금 잔고(종목코드 → 한 줄). 조회에 실패하면 None: 체결 알림은 그대로 보내고 '확인하지 못함'만 붙인다
  try:
    return {h['pdno']: h for h in fetch_holdings(parse_account(kis.account_no), kis)}
  except Exception:
    return None

def fill_lines(label: str, filled: list[dict], holdings: dict[str, dict] | None, live: bool) -> list[str]:
  return [fill_text(label, e, holding_line(e['pdno'], holdings, live)) for e in filled]

def make_live_check(mode: str) -> Callable[[bool], str | None]:
  # 봇이 부르는 모양: include_today를 받아 보낼 알림 글(없으면 None)을 돌려준다. 체결이 있으면 지금 보유 여부를 함께 적는다
  def check(include_today: bool) -> str | None:
    kis = trading_session(mode)
    filled, failed = run_fill_check(mode, now_kst().date(), include_today, kis)
    holdings = holdings_by_code(kis) if filled else {}
    note = [MOCK_NOTE] if filled and mode == 'mock' else []
    lines = fill_lines(kis.label, filled, holdings, mode == 'live') + note + ([failure_text(kis.label, failed)] if failed else [])
    return '\n\n'.join(lines) or None
  return check

if __name__ == '__main__':
  if settings.TRADING_MODE not in ('live', 'mock'):
    raise SystemExit('.env의 TRADING_MODE가 live 또는 mock일 때만 확인합니다')
  sys.stdout.reconfigure(encoding='utf-8')   # 윈도 터미널(cp949)에서 이모지 알림 글을 그대로 보여 준다
  text = make_live_check(settings.TRADING_MODE)(True)
  print(text or '새로 체결된 1차 주문이 없습니다')
