# 종목 수급 API (spec/05-차트.md "오른쪽 칸"): 외국인 · 기관 · 개인 순매수 (investor_daily_trades). 로그인한 사람 모두 (차트처럼 시장 데이터)
# 금액은 API 값 그대로 백만 원 단위. 최근 days일(최신이 먼저) + 5 · 10 · 20일 합계
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from deps import current_role, get_db
from models import InvestorDailyTrade

router = APIRouter(prefix='/api/chart', tags=['investors'], dependencies=[Depends(current_role)])

FIELDS = ('stck_bsop_date', 'frgn_ntby_qty', 'orgn_ntby_qty', 'prsn_ntby_qty', 'frgn_ntby_tr_pbmn', 'orgn_ntby_tr_pbmn', 'prsn_ntby_tr_pbmn')
AMOUNTS = ('frgn_ntby_tr_pbmn', 'orgn_ntby_tr_pbmn', 'prsn_ntby_tr_pbmn')
SUM_DAYS = (5, 10, 20)
MAX_DAYS = 60

def load_recent(db: Session, code: str, days: int) -> list[dict]:
  query = (select(*(getattr(InvestorDailyTrade, f) for f in FIELDS)).where(InvestorDailyTrade.stck_shrn_iscd == code)
           .order_by(InvestorDailyTrade.stck_bsop_date.desc()).limit(days))
  return [dict(row) for row in db.execute(query).mappings()]

def sums(rows: list[dict]) -> list[dict]:
  # 최근 n일 순매수 금액 합계 (rows는 최신이 먼저). 일수가 모자라면 있는 만큼
  return [{'days': n, **{f: sum(r[f] for r in rows[:n]) for f in AMOUNTS}} for n in SUM_DAYS]

def investors_view(rows: list[dict]) -> dict:
  return {'rows': [{**r, 'stck_bsop_date': r['stck_bsop_date'].isoformat()} for r in rows], 'sums': sums(rows)}

@router.get('/{code}/investors')
def investors(code: str, days: int = 20, db: Session = Depends(get_db)) -> dict:
  if not (code.isdigit() and len(code) == 6):
    raise HTTPException(status_code=400, detail=f'종목코드는 숫자 6자리여야 합니다: {code}')
  return investors_view(load_recent(db, code, max(max(SUM_DAYS), min(days, MAX_DAYS))))
