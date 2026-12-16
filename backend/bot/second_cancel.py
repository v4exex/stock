# 1차 물량을 전부 판 종목(잔고에 없음)의 남은 2차 기간예약을 취소하고 알린다 (rn기법.md 12절). 일부만 팔았으면 유지한다
# 순서: 한투 예약 조회 → 우리 예약 찾기 → 취소 → 취소일 기록. 취소는 두 번 보내도 해가 없어서 실패하면 다음 확인 때 다시 시도한다
# 실전(TRADING_MODE=live)에서만 돈다. 하루 한 번 확인이라 판 당일에 이미 나간 주문은 막지 못한다
from datetime import date
from itertools import groupby
from typing import Callable, NamedTuple

from sqlalchemy.orm import Session

from bot.open_positions import fetch_holdings, with_retry
from bot.second_order import is_ready
from bot.second_store import load_open_seconds, mark_second_cancelled
from bot.second_text import cancel_failed_text, cancel_text
from database import engine
from kis.account import parse_account
from kis.market_hours import now_kst
from kis.order_resv import BUY, cancel_resv, fetch_recent_resv
from kis.session import trading_session

Result = tuple[dict, str, str]   # (예약 행, 상태, 사유)

class CancelIo(NamedTuple):
  # 바깥과 닿는 일들. 테스트에서는 가짜로 바꾼다
  fetch: Callable[[str], list[dict]]   # 종목코드 → 한투에 남은 예약
  cancel: Callable[[dict], None]       # 한투 예약 한 건 취소
  mark: Callable[[dict], None]         # 취소일 기록

def sold_out_rows(rows: list[dict], held: set[str]) -> list[dict]:
  # 예약은 보유 중인 종목에만 걸었으므로, 지금 잔고에 없으면 전부 판 것이다
  return [r for r in rows if r['pdno'] not in held]

def is_same_resv(row: dict, resv: dict) -> bool:
  # 종목 · 매수 · 가격 · 수량이 같고, 순번을 알면 순번까지 같아야 우리 예약이다 (사용자가 따로 건 예약을 건드리지 않게)
  # 순번을 모르는 예약(접수 응답을 못 받음)은 접수일로 대신 맞춘다
  same = (resv['pdno'] == row['pdno'] and resv['sll_buy_dvsn_cd'] == BUY
          and resv.get('ord_rsvn_unpr') == row['ord_rsvn_unpr'] and resv.get('ord_rsvn_qty') == row['ord_rsvn_qty'])
  if row['rsvn_ord_seq']:
    return same and resv['rsvn_ord_seq'].lstrip('0') == row['rsvn_ord_seq'].lstrip('0')
  return same and resv['rsvn_ord_rcit_dt'] == f"{row['rsvn_ord_rcit_dt']:%Y%m%d}"

def cancel_one(row: dict, resvs: list[dict], io: CancelIo) -> Result:
  resv = next((r for r in resvs if is_same_resv(row, r)), None)
  if not resv:
    return row, 'missing', ''
  if resv.get('tot_ccld_qty', 0) >= row['ord_rsvn_qty']:   # 다 사진 예약은 취소할 것이 없다
    return row, 'done', ''
  try:
    io.cancel(resv)
  except Exception as error:
    return row, 'failed', str(error)
  try:
    io.mark(row)
  except Exception as error:
    return row, 'unsaved', str(error)
  return row, 'cancelled', ''

def cancel_stock(label: str, code: str, rows: list[dict], io: CancelIo) -> str | None:
  # 종목 하나의 예약들을 취소하고 알림 글을 만든다. 알릴 것이 없으면 None
  try:
    resvs = io.fetch(code)
  except Exception as error:
    return cancel_text(label, code, [(r, 'failed', str(error)) for r in rows])
  results = [r for r in (cancel_one(row, resvs, io) for row in rows) if r[1] != 'done']
  return cancel_text(label, code, results) if results else None

def cancel_all(label: str, rows: list[dict], held: set[str], io: CancelIo) -> list[str]:
  code_of = lambda r: r['pdno']
  groups = groupby(sorted(sold_out_rows(rows, held), key=code_of), key=code_of)
  return [text for code, group in groups if (text := cancel_stock(label, code, list(group), io))]

def _mark(row: dict, today: date) -> None:
  with Session(engine) as db, db.begin():
    mark_second_cancelled(db, row, today)

def run_second_cancels() -> str | None:
  # 실제 연결: DB의 예약 기록 + 한투 잔고 → 취소 → 알림 글
  kis, today = trading_session('live'), now_kst().date()
  with Session(engine) as db:
    rows = load_open_seconds(db, today)
  if not rows:
    return None
  account = parse_account(kis.account_no)
  held = {h['pdno'] for h in fetch_holdings(account, kis)}
  io = CancelIo(fetch=lambda code: with_retry(lambda: fetch_recent_resv(account, today, code, kis.get)),
                cancel=lambda resv: cancel_resv(account, resv, kis.post),
                mark=lambda row: _mark(row, today))
  return '\n\n'.join(cancel_all(kis.label, rows, held, io)) or None

def live_cancel_check(include_today: bool = True) -> str | None:
  # 반복 작업이 부르는 모양. 취소를 못 하면 판 종목이 다시 사질 수 있어 오류도 글로 알린다
  if not is_ready(now_kst()):
    return None
  try:
    return run_second_cancels()
  except Exception as error:
    return cancel_failed_text('실전', error)
