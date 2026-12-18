# 종목 차트 API (spec/05-차트.md): 일봉 + 기법의 선(지금은 RN). 로그인한 사람 모두 (guest도 차트를 본다)
# RN 상태는 앞선 기록이 있어야 맞게 나오므로 일봉 전체로 계산하고(screen_stock, 알림과 같은 코드), 화면에는 최근 days개만 보낸다
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from deps import current_role, get_db
from kis.universe import TAIL, download_master, parse_master
from models import DailyPrice
from rn.price import rn_lines as ladder_upto, second_buy_price
from screening.screener import screen_stock

router = APIRouter(prefix='/api/chart', tags=['chart'], dependencies=[Depends(current_role)])

ROW_FIELDS = ('stck_bsop_date', 'stck_oprc', 'stck_hgpr', 'stck_lwpr', 'stck_clpr', 'acml_tr_pbmn')   # 아래 칸은 거래대금
DEFAULT_DAYS = 250   # 거래일로 1년쯤
MAX_DAYS = 1500

@lru_cache(maxsize=1)
def stock_names() -> dict[str, str]:
  # 한투 종목 마스터(코스피 · 코스닥)에서 코드 → 이름. 처음 한 번 받고 기억한다
  return {s['code']: s['name'] for market in TAIL for s in parse_master(download_master(market), market)}

def name_of(code: str) -> str | None:
  try:
    return stock_names().get(code)
  except Exception:
    return None   # 이름을 못 받아도 차트는 보인다

def load_daily(db: Session, code: str) -> list[dict]:
  query = select(DailyPrice).where(DailyPrice.stck_shrn_iscd == code).order_by(DailyPrice.stck_bsop_date)
  return [{c.name: getattr(r, c.name) for c in DailyPrice.__table__.columns} for r in db.scalars(query)]

def rn_lines(rows: list[dict]) -> dict | None:
  # 지금 후보 선 하나 (텔레그램 알림과 같은 계산). 없으면 None
  candidate, close, touch = screen_stock(rows)
  if candidate is None:
    return None
  return {
    'lower': candidate.lower, 'upper': candidate.upper, 'zone_price': candidate.zone_price,
    'second_price': second_buy_price(candidate.zone_price),   # 참고: 매수가 기준 -20% (실전 2차는 실제 체결가 기준)
    'below': candidate.below, 'distance': float(candidate.distance),
    'touch_date': touch.isoformat() if touch else None,
  }

def ladder_in(rows: list[dict]) -> list[int]:
  # 보이는 가격 범위(최저가 ~ 최고가) 안의 RN선. 후보가 없어도 라운드넘버 자리를 흐리게 보여 주려는 것
  # 범위 밖 선은 넣지 않는다: 가격선도 세로축 범위에 들어가 차트가 납작해진다
  if not rows:
    return []
  low, high = min(r['stck_lwpr'] for r in rows), max(r['stck_hgpr'] for r in rows)
  return [line for line in ladder_upto(high) if line >= low]

def chart_of(code: str, rows: list[dict], days: int) -> dict:
  recent = rows[-days:]
  return {
    'code': code,
    'name': name_of(code),
    'rows': [{f: (r[f].isoformat() if f == 'stck_bsop_date' else r[f]) for f in ROW_FIELDS} for r in recent],
    'rn': rn_lines(rows) if rows else None,
    'ladder': ladder_in(recent),
  }

@router.get('/{code}')
def chart(code: str, days: int = DEFAULT_DAYS, db: Session = Depends(get_db)) -> dict:
  if not (code.isdigit() and len(code) == 6):
    raise HTTPException(status_code=400, detail=f'종목코드는 숫자 6자리여야 합니다: {code}')
  rows = load_daily(db, code)
  if not rows:
    raise HTTPException(status_code=404, detail=f'{code}의 일봉이 없습니다 (수집 대상 종목인지 확인해 주세요)')
  return chart_of(code, rows, max(1, min(days, MAX_DAYS)))
