# rn_entries(1차 주문 기록) 저장과 조회. 주문이 접수된 뒤에만 저장한다
from datetime import date

from sqlalchemy import select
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
