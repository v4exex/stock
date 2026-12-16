# rn_entries(1차 주문 기록) 저장과 조회. 주문이 접수된 뒤에만 저장한다
from datetime import date

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from models import RnEntry
from rn.entry import placed_keys

def save_entry(session: Session, row: dict) -> None:
  # 같은 주문(주문일 · 주문번호)을 두 번 저장해도 한 줄만 남긴다
  session.execute(insert(RnEntry).values(row).on_conflict_do_nothing(index_elements=['ord_dt', 'odno']))

def load_placed_keys(session: Session) -> set[tuple[str, date, str]]:
  # 이미 1차 주문을 낸 (종목코드, 알림 기준일). order_guard.check_order의 중복 방지 기준
  return placed_keys(session.execute(select(RnEntry.pdno, RnEntry.as_of)).all())

def load_unfilled_entries(session: Session, since: date) -> list[dict]:
  # 체결일(filled_dt)이 비어 있고 since 이후에 낸 1차 주문. 체결 확인 대상
  cols = (RnEntry.ord_dt, RnEntry.odno, RnEntry.pdno, RnEntry.account_type, RnEntry.ord_qty, RnEntry.ord_unpr)
  query = select(*cols).where(RnEntry.filled_dt.is_(None), RnEntry.ord_dt >= since).order_by(RnEntry.ord_dt, RnEntry.odno)
  return [dict(zip(('ord_dt', 'odno', 'pdno', 'account_type', 'ord_qty', 'ord_unpr'), row)) for row in session.execute(query).all()]

def load_filled_entries(session: Session, account_type: str) -> list[dict]:
  # 그 계좌(live · paper)의 체결된 1차 기록 전부. 보유 만기 계산용
  query = select(RnEntry.pdno, RnEntry.filled_dt, RnEntry.hold_days).where(RnEntry.account_type == account_type, RnEntry.filled_dt.is_not(None))
  return [dict(row) for row in session.execute(query).mappings()]

def mark_filled(session: Session, entry: dict) -> None:
  # entry: 체결로 확인한 기록 (ord_dt · odno · tot_ccld_qty · tot_ccld_amt). 1차는 당일 주문이라 체결일 = 주문일이다
  session.execute(update(RnEntry).where(RnEntry.ord_dt == entry['ord_dt'], RnEntry.odno == entry['odno']).values(
    filled_dt=entry['ord_dt'], tot_ccld_qty=entry['tot_ccld_qty'], tot_ccld_amt=entry['tot_ccld_amt']))
