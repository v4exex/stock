# 종목 차트 API (spec/05-차트.md): 일봉 + 기법의 선(지금은 RN) + 종목 시장의 지수(코스피 · 코스닥). 로그인한 사람 모두 (guest도 차트를 본다)
# RN 상태는 앞선 기록이 있어야 맞게 나오므로 일봉 전체로 계산하고(screen_stock, 알림과 같은 코드), 화면에는 최근 days개만 보낸다
from datetime import date
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from deps import current_role, get_db
from kis.universe import TAIL, download_master, parse_master
from models import DailyPrice, IndexDailyPrice
from rn.price import rn_lines as ladder_upto, second_buy_price
from screening.screener import screen_stock

router = APIRouter(prefix='/api/chart', tags=['chart'], dependencies=[Depends(current_role)])

ROW_FIELDS = ('stck_bsop_date', 'stck_oprc', 'stck_hgpr', 'stck_lwpr', 'stck_clpr', 'acml_tr_pbmn')   # 아래 칸은 거래대금
DEFAULT_DAYS = 250   # 거래일로 1년쯤
MAX_DAYS = 1500

INDEX_OF_MARKET = {'kospi': ('0001', '코스피'), 'kosdaq': ('1001', '코스닥')}   # 종목 시장 → 함께 보일 지수 (업종 코드, 이름)

@lru_cache(maxsize=1)
def stock_master() -> dict[str, dict]:
  # 한투 종목 마스터(코스피 · 코스닥)에서 코드 → 종목 정보(name · market). 처음 한 번 받고 기억한다
  return {s['code']: s for market in TAIL for s in parse_master(download_master(market), market)}

def stock_names() -> dict[str, str]:
  return {code: s['name'] for code, s in stock_master().items()}

def master_field(code: str, field: str) -> str | None:
  try:
    return stock_master().get(code, {}).get(field)
  except Exception:
    return None   # 마스터를 못 받아도 차트는 보인다

def name_of(code: str) -> str | None:
  return master_field(code, 'name')

def market_of(code: str) -> str | None:
  return master_field(code, 'market')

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
    'days_since_touch': (rows[-1]['stck_bsop_date'] - touch).days if touch else None,   # 마지막 일봉일 기준 달력일 (알림의 경과일과 같다)
  }

def ladder_in(rows: list[dict]) -> list[int]:
  # RN선 후보: 1,000원부터 최고가 × 10까지 (스무 개 남짓). 화면이 지금 가격축에 보이는 범위 안의 선만 그린다 (12-18, 확대 · 끌기 따라 바뀜)
  if not rows:
    return []
  return ladder_upto(max(r['stck_hgpr'] for r in rows) * 10)

def chart_of(code: str, rows: list[dict], days: int) -> dict:
  recent = rows[-days:]
  return {
    'code': code,
    'name': name_of(code),
    'rows': [{f: (r[f].isoformat() if f == 'stck_bsop_date' else r[f]) for f in ROW_FIELDS} for r in recent],
    'rn': rn_lines(rows) if rows else None,
    'ladder': ladder_in(recent),
  }

def load_index(db: Session, index_code: str, start: date, end: date) -> list[dict]:
  query = (select(IndexDailyPrice.stck_bsop_date, IndexDailyPrice.bstp_nmix_prpr)
           .where(IndexDailyPrice.bstp_cls_code == index_code, IndexDailyPrice.stck_bsop_date.between(start, end))
           .order_by(IndexDailyPrice.stck_bsop_date))
  return [{'stck_bsop_date': d.isoformat(), 'bstp_nmix_prpr': float(p)} for d, p in db.execute(query)]

def index_chart(db: Session, code: str, rows: list[dict]) -> dict | None:
  # 종목 시장의 지수(코스피 · 코스닥) 종가를 차트와 같은 기간만. 시장을 모르거나 지수 일봉이 없으면 None
  market = market_of(code)
  if market not in INDEX_OF_MARKET or not rows:
    return None
  index_code, name = INDEX_OF_MARKET[market]
  start, end = date.fromisoformat(rows[0]['stck_bsop_date']), date.fromisoformat(rows[-1]['stck_bsop_date'])
  index_rows = load_index(db, index_code, start, end)
  return {'code': index_code, 'name': name, 'rows': index_rows} if index_rows else None

@router.get('/{code}')
def chart(code: str, days: int = DEFAULT_DAYS, db: Session = Depends(get_db)) -> dict:
  if not (code.isdigit() and len(code) == 6):
    raise HTTPException(status_code=400, detail=f'종목코드는 숫자 6자리여야 합니다: {code}')
  rows = load_daily(db, code)
  if not rows:
    raise HTTPException(status_code=404, detail=f'{code}의 일봉이 없습니다 (수집 대상 종목인지 확인해 주세요)')
  result = chart_of(code, rows, max(1, min(days, MAX_DAYS)))
  return {**result, 'index': index_chart(db, code, result['rows'])}
