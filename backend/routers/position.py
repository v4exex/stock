# 종목 차트의 내 포지션 API (spec/05-차트.md "내 포지션"): admin만 (guest에게 계좌 · 매매를 숨긴다, spec/04-로그인.md)
# RN 기록(rn_entries · rn_second_orders)과 저장된 체결(trade_executions, collect/executions.py가 매일 쌓는다)을 읽는다. 한투는 부르지 않는다
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from bot.execution_store import load_executions, load_rn_entries, load_rn_seconds
from config import settings
from deps import admin_only, get_db
from rn.chart_position import position_view

router = APIRouter(prefix='/api/chart', tags=['position'], dependencies=[Depends(admin_only)])

def account_alias() -> str:
  # TRADING_MODE가 mock이면 모의(paper), 그 밖(off · live)은 실전(live)
  return 'paper' if settings.TRADING_MODE == 'mock' else 'live'

@router.get('/{code}/position')
def position(code: str, db: Session = Depends(get_db)) -> dict:
  if not (code.isdigit() and len(code) == 6):
    raise HTTPException(status_code=400, detail=f'종목코드는 숫자 6자리여야 합니다: {code}')
  account = account_alias()
  view = position_view(load_rn_entries(db, account, code), load_rn_seconds(db, account, code), load_executions(db, account, code))
  return {'code': code, 'account': account, **view}
