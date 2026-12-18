# 종목 차트의 악재 공시 API (spec/06 "차트에 어떻게 그리나" · spec/05): admin만 (수집한 공시 · 기사는 guest에게 숨긴다)
# disclosures(한투 거래소 공시 제목)에서 theme/bad_disclosure.py 규칙에 걸린 것만 날짜순으로 돌려준다 (LLM 없음)
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from deps import admin_only, get_db
from models import Disclosure
from theme.bad_disclosure import bad_label

router = APIRouter(prefix='/api/chart', tags=['disclosures'], dependencies=[Depends(admin_only)])

def load_titles(db: Session, code: str) -> list[dict]:
  query = (select(Disclosure.data_dt, Disclosure.data_tm, Disclosure.hts_pbnt_titl_cntt)
           .where(Disclosure.iscd1 == code).order_by(Disclosure.data_dt, Disclosure.data_tm))
  return [{'data_dt': d, 'data_tm': t, 'title': title} for d, t, title in db.execute(query)]

def bad_only(rows: list[dict]) -> list[dict]:
  return [{**r, 'label': label} for r in rows if (label := bad_label(r['title']))]

@router.get('/{code}/disclosures')
def bad_disclosures(code: str, db: Session = Depends(get_db)) -> list[dict]:
  if not (code.isdigit() and len(code) == 6):
    raise HTTPException(status_code=400, detail=f'종목코드는 숫자 6자리여야 합니다: {code}')
  return bad_only(load_titles(db, code))
