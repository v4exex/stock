# trade_executions(내 계좌 체결) 저장 · 조회와, 꼬리표 · 차트에 쓰는 RN 기록 읽기
# 체결 수집(collect/executions.py)과 차트 내 포지션 API(routers/position.py)가 같이 쓴다
from sqlalchemy import case, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from models import RnEntry, RnSecondOrder, TradeExecution

ENTRY_COLUMNS = ('ord_dt', 'odno', 'pdno', 'rn_lower', 'rn_upper', 'zone_price', 'hold_days', 'tot_ccld_qty', 'tot_ccld_amt', 'filled_dt')
SECOND_COLUMNS = ('ord_dt', 'odno', 'drop_pct', 'ord_rsvn_qty', 'ord_rsvn_unpr', 'rsvn_end_dt', 'rsvn_ord_rcit_dt', 'tot_ccld_qty', 'cncl_ord_dt')
EXECUTION_COLUMNS = ('broker', 'account', 'ord_dt', 'order_id', 'ord_tmd', 'stck_shrn_iscd', 'name', 'side', 'order_price', 'qty', 'amount', 'strategy', 'how')
KEY = ('broker', 'account', 'ord_dt', 'order_id')

def load_rn_entries(session: Session, account_type: str, code: str | None = None) -> list[dict]:
  # 그 계좌(live · paper)의 1차 기록. code를 주면 그 종목만
  query = select(*(getattr(RnEntry, c) for c in ENTRY_COLUMNS)).where(RnEntry.account_type == account_type)
  if code:
    query = query.where(RnEntry.pdno == code)
  return [dict(row) for row in session.execute(query.order_by(RnEntry.ord_dt, RnEntry.odno)).mappings()]

def load_rn_seconds(session: Session, account_type: str, code: str | None = None) -> list[dict]:
  # 그 계좌의 2차 예약 기록 + 종목코드(pdno)
  query = (select(*(getattr(RnSecondOrder, c) for c in SECOND_COLUMNS), RnEntry.pdno)
           .join(RnEntry, (RnEntry.ord_dt == RnSecondOrder.ord_dt) & (RnEntry.odno == RnSecondOrder.odno))
           .where(RnEntry.account_type == account_type))
  if code:
    query = query.where(RnEntry.pdno == code)
  return [dict(row) for row in session.execute(query.order_by(RnSecondOrder.ord_dt, RnSecondOrder.drop_pct)).mappings()]

def save_executions(session: Session, rows: list[dict]) -> int:
  # 같은 주문(증권사 · 계좌 · 주문일 · 주문번호)은 덮어쓴다 (체결이 늘었을 수 있다). 사용자가 고친 기법(how=manual)은 그대로 둔다
  if not rows:
    return 0
  stmt = insert(TradeExecution).values(rows)
  keep_manual = TradeExecution.how == 'manual'
  update = {c: stmt.excluded[c] for c in EXECUTION_COLUMNS if c not in KEY + ('strategy', 'how')}
  update['strategy'] = case((keep_manual, TradeExecution.strategy), else_=stmt.excluded.strategy)
  update['how'] = case((keep_manual, TradeExecution.how), else_=stmt.excluded.how)
  session.execute(stmt.on_conflict_do_update(index_elements=list(KEY), set_=update))
  return len(rows)

def load_executions(session: Session, account: str, code: str) -> list[dict]:
  # 차트용: 그 계좌 별칭(모든 증권사)의 한 종목 체결, 날짜 · 시각순
  query = (select(*(getattr(TradeExecution, c) for c in EXECUTION_COLUMNS))
           .where(TradeExecution.account == account, TradeExecution.stck_shrn_iscd == code)
           .order_by(TradeExecution.ord_dt, TradeExecution.ord_tmd))
  return [dict(row) for row in session.execute(query).mappings()]
