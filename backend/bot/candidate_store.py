# 기법별 마지막 후보 종목 저장 · 조회 (strategy_candidates). 종목 화면 콤보박스가 읽는다 [사용자, 2026-12-18]
# 봇이 후보 알림(08:40 · 10 · 12 · 14시)을 만들 때, 그리고 텔레그램 '지금 후보 보기'를 누를 때 그 결과로 그 기법의 줄을 통째로 덮어쓴다. 화면에서 후보를 새로 구하지 않는다(1~2분 걸린다)
# 장중 알림은 "새 후보만" 보내지만 저장은 그때 구한 전체 후보다. 새 기법이 생기면 그 기법의 rows 함수와 저장 호출만 더한다
from datetime import date, datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from database import engine
from kis.market_hours import now_kst
from models import StrategyCandidate

COLUMNS = ('strategy', 'stck_shrn_iscd', 'name', 'note', 'as_of', 'source', 'computed_at')

def rn_rows(found: list[dict], as_of: date, source: str, at: datetime) -> list[dict]:
  # screening의 후보(found) → 저장할 줄. 설명은 "200,000선 · 매수가 208,000"
  return [{'strategy': 'rn', 'stck_shrn_iscd': f['code'], 'name': f['name'],
           'note': f"{f['candidate'].lower:,}선 · 매수가 {f['candidate'].zone_price:,}", 'as_of': as_of, 'source': source, 'computed_at': at}
          for f in found]

def replace_candidates(session: Session, strategy: str, rows: list[dict]) -> None:
  # 그 기법의 줄을 모두 지우고 새로 넣는다 (후보가 없어졌으면 비워진다)
  session.execute(delete(StrategyCandidate).where(StrategyCandidate.strategy == strategy))
  if rows:
    session.add_all(StrategyCandidate(**row) for row in rows)

def save_rn_candidates(found: list[dict], as_of: date, source: str, now=now_kst) -> None:
  with Session(engine) as db, db.begin():
    replace_candidates(db, 'rn', rn_rows(found, as_of, source, now()))

def load_candidates(session: Session) -> list[dict]:
  query = select(*(getattr(StrategyCandidate, c) for c in COLUMNS)).order_by(StrategyCandidate.strategy, StrategyCandidate.name)
  return [dict(row) for row in session.execute(query).mappings()]
