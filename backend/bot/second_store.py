# rn_second_orders(2차 예약 기록) 저장과 조회
from datetime import date, timedelta

from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from models import RnEntry, RnSecondOrder
from rn.config import HOLD_DAYS_CHOICES

ENTRY_COLUMNS = ('ord_dt', 'odno', 'pdno', 'zone_price', 'hold_days', 'filled_dt', 'tot_ccld_amt')

def _is_row(key: dict):
  return (RnSecondOrder.ord_dt == key['ord_dt'], RnSecondOrder.odno == key['odno'], RnSecondOrder.drop_pct == key['drop_pct'])

def load_filled_entries(session: Session, today: date) -> list[dict]:
  # 2차 허용 기간이 남아 있을 수 있는 실전 1차 체결 기록. 정확한 기한은 부르는 쪽이 hold_days로 계산한다
  since = today - timedelta(days=max(HOLD_DAYS_CHOICES) // 2)
  query = (select(*(getattr(RnEntry, c) for c in ENTRY_COLUMNS))
           .where(RnEntry.account_type == 'live', RnEntry.filled_dt >= since).order_by(RnEntry.ord_dt, RnEntry.odno))
  return [dict(row) for row in session.execute(query).mappings()]

def load_reserved_keys(session: Session) -> set[tuple[date, str, int]]:
  # 이미 보냈거나 보냈는지 모르는 예약. 취소한 예약도 들어 있어 다시 보내지 않는다
  return {tuple(row) for row in session.execute(select(RnSecondOrder.ord_dt, RnSecondOrder.odno, RnSecondOrder.drop_pct))}

def save_second(session: Session, row: dict) -> None:
  # 같은 예약이 이미 있으면 오류가 난다: 부르는 쪽은 보내지 않는다
  session.execute(insert(RnSecondOrder).values(row))

def mark_second_seq(session: Session, key: dict, seq: str) -> None:
  session.execute(update(RnSecondOrder).where(*_is_row(key)).values(rsvn_ord_seq=seq))

def delete_second(session: Session, key: dict) -> None:
  # 한투가 확실히 거절한 예약만 지운다. 다음 확인 때 다시 시도한다
  session.execute(delete(RnSecondOrder).where(*_is_row(key)))
