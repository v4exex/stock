# 종목 차트의 내 포지션 API (spec/05-차트.md): admin만 (guest에게 계좌 · 매매를 숨긴다, spec/04-로그인.md)
# 이 종목의 RN 기록(rn_entries · rn_second_orders)이 있을 때만 한투 체결 조회를 부른다. 체결은 DB에 저장하지 않는다 (rn기법.md 12절)
from datetime import date
from typing import Callable

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from config import settings
from deps import admin_only, get_db
from kis.account import parse_account
from kis.market_hours import now_kst
from kis.order import fetch_executions
from kis.session import trading_session
from models import RnEntry, RnSecondOrder
from rn.chart_position import position_view, query_periods

router = APIRouter(prefix='/api/chart', tags=['position'], dependencies=[Depends(admin_only)])

ENTRY_COLUMNS = ('ord_dt', 'odno', 'rn_lower', 'rn_upper', 'zone_price', 'hold_days', 'tot_ccld_qty', 'tot_ccld_amt', 'filled_dt')
SECOND_COLUMNS = ('ord_dt', 'odno', 'drop_pct', 'ord_rsvn_qty', 'ord_rsvn_unpr', 'rsvn_end_dt', 'rsvn_ord_rcit_dt', 'tot_ccld_qty', 'cncl_ord_dt')

Fetch = Callable[[date, date, bool], list[dict]]   # (시작, 끝, 3개월 이전인가) → 그 종목의 체결 줄들

def load_entries(db: Session, code: str, account_type: str) -> list[dict]:
  query = (select(*(getattr(RnEntry, c) for c in ENTRY_COLUMNS))
           .where(RnEntry.pdno == code, RnEntry.account_type == account_type).order_by(RnEntry.ord_dt, RnEntry.odno))
  return [dict(row) for row in db.execute(query).mappings()]

def load_seconds(db: Session, code: str, account_type: str) -> list[dict]:
  query = (select(*(getattr(RnSecondOrder, c) for c in SECOND_COLUMNS))
           .join(RnEntry, (RnEntry.ord_dt == RnSecondOrder.ord_dt) & (RnEntry.odno == RnSecondOrder.odno))
           .where(RnEntry.pdno == code, RnEntry.account_type == account_type)
           .order_by(RnSecondOrder.ord_dt, RnSecondOrder.drop_pct))
  return [dict(row) for row in db.execute(query).mappings()]

def fetch_all(fetch: Fetch, start: date, today: date) -> list[dict]:
  # 첫 1차 주문일부터 오늘까지 (3개월 이내 · 이전을 나눠 받는다)
  return [row for begin, end, before in query_periods(start, today) for row in fetch(begin, end, before)]

def build(entries: list[dict], seconds: list[dict], fetch: Fetch, today: date) -> dict:
  # 기록이 없으면 한투를 부르지 않는다. 조회가 실패해도 기록(평단 · 2차 예약 · 익절선)은 보이고 오류 글만 붙인다
  if not entries:
    return {'entries': [], 'executions': [], 'error': None}
  try:
    orders, error = fetch_all(fetch, entries[0]['ord_dt'], today), None
  except Exception as e:
    orders, error = [], f'한투 체결 조회에 실패했습니다: {e}'
  return {**position_view(entries, seconds, orders), 'error': error}

@router.get('/{code}/position')
def position(code: str, db: Session = Depends(get_db)) -> dict:
  if not (code.isdigit() and len(code) == 6):
    raise HTTPException(status_code=400, detail=f'종목코드는 숫자 6자리여야 합니다: {code}')
  mock = settings.TRADING_MODE == 'mock'   # off · live는 실전 계좌 기록을 본다
  kis = trading_session(settings.TRADING_MODE)
  account_type = 'paper' if mock else 'live'
  def fetch(begin: date, end: date, before: bool) -> list[dict]:
    return fetch_executions(parse_account(kis.account_no), code, begin, end, kis.get, before=before, mock=mock)
  result = build(load_entries(db, code, account_type), load_seconds(db, code, account_type), fetch, now_kst().date())
  return {'code': code, 'account': kis.label, **result}
