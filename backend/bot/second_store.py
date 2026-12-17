# rn_second_orders(2차 예약 기록) 저장과 조회
from datetime import date, timedelta

from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from models import RnEntry, RnSecondOrder
from rn.config import HOLD_DAYS_CHOICES

ENTRY_COLUMNS = ('ord_dt', 'odno', 'pdno', 'zone_price', 'hold_days', 'filled_dt', 'tot_ccld_qty', 'tot_ccld_amt')
SECOND_COLUMNS = ('ord_dt', 'odno', 'drop_pct', 'ord_rsvn_qty', 'ord_rsvn_unpr', 'rsvn_ord_rcit_dt', 'rsvn_ord_seq')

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

def load_open_seconds(session: Session, today: date) -> list[dict]:
  # 아직 취소하지 않았고 종료일이 지나지 않은 예약 + 종목코드. 접수됐는지 모르는 예약(순번 없음)도 들어 있다
  query = (select(*(getattr(RnSecondOrder, c) for c in SECOND_COLUMNS), RnEntry.pdno)
           .join(RnEntry, (RnEntry.ord_dt == RnSecondOrder.ord_dt) & (RnEntry.odno == RnSecondOrder.odno))
           .where(RnEntry.account_type == 'live', RnSecondOrder.cncl_ord_dt.is_(None), RnSecondOrder.rsvn_end_dt >= today)
           .order_by(RnSecondOrder.ord_dt, RnSecondOrder.odno, RnSecondOrder.drop_pct))
  return [dict(row) for row in session.execute(query).mappings()]

def mark_second_cancelled(session: Session, key: dict, day: date) -> None:
  session.execute(update(RnSecondOrder).where(*_is_row(key)).values(cncl_ord_dt=day))
