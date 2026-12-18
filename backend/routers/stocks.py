# 종목 찾기 API (spec/05-차트.md "종목 찾기"): 이름 일부 → 종목, 기법별 후보 종목. 로그인한 사람 모두 (차트처럼 guest도)
# 이름은 한투 종목 마스터(routers.chart.stock_master), 차트를 볼 수 있게 일봉이 있는 종목만 돌려준다
# 기법별 후보는 봇이 마지막 후보 알림 때 저장한 것(bot/candidate_store.py)을 읽는다. 후보를 새로 구하는 데 1~2분 걸려 화면에서 구하지 않는다
import time

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from bot.candidate_store import load_candidates
from deps import current_role, get_db
from models import DailyPrice
from routers.chart import stock_master

router = APIRouter(prefix='/api/stocks', tags=['stocks'], dependencies=[Depends(current_role)])

LIMIT = 10
CODES_TTL = 600   # 일봉 있는 종목 목록을 기억하는 초 (읽는 데 0.2초쯤 걸려 글자마다 읽지 않는다. 새 종목은 하루 한 번 늘어난다)
_codes_cache: dict = {'at': None, 'codes': set()}
MARKET_NAME = {'kospi': '코스피', 'kosdaq': '코스닥'}
STRATEGIES = {'rn': 'RN'}   # 콤보박스를 만들 기법 (키 → 이름). 새 기법은 여기에 한 줄 + 후보 저장(bot/candidate_store.py)
SOURCE_NAME = {'morning': '아침 알림', 'live': '장중 알림', 'now': '지금 후보 보기'}

def charted_codes(db: Session, clock=time.monotonic) -> set[str]:
  # 일봉이 있는 종목코드. CODES_TTL초 동안 기억한다
  now = clock()
  if _codes_cache['at'] is None or now - _codes_cache['at'] > CODES_TTL:
    _codes_cache.update(at=now, codes=set(db.scalars(select(DailyPrice.stck_shrn_iscd).distinct())))
  return _codes_cache['codes']

def rank(name: str, query: str) -> tuple[int, int, str]:
  # 이름이 검색어로 시작하면 먼저, 그다음 짧은 이름, 같으면 가나다순
  return (0 if name.lower().startswith(query) else 1, len(name), name)

def search(stocks: list[dict], codes: set[str], query: str, limit: int = LIMIT) -> list[dict]:
  # 이름에 검색어가 들어간 종목(대소문자 무시, 띄어쓰기 무시) 또는 종목코드가 같은 종목
  q = query.strip().lower().replace(' ', '')
  if not q:
    return []
  found = [s for s in stocks if s['code'] in codes and (q in s['name'].lower().replace(' ', '') or s['code'] == q)]
  found.sort(key=lambda s: rank(s['name'].replace(' ', ''), q))
  return [{'code': s['code'], 'name': s['name'], 'market': MARKET_NAME.get(s['market'], s['market'])} for s in found[:limit]]

@router.get('/search')
def search_stocks(q: str = '', db: Session = Depends(get_db)) -> list[dict]:
  return search(list(stock_master().values()), charted_codes(db), q)

def candidates_view(rows: list[dict], strategies: dict[str, str] = STRATEGIES) -> dict:
  # 저장된 후보 줄들 → { 기법: { label, as_of, source, computed_at, items } }. 후보가 없는 기법도 빈 목록으로 보여 콤보박스는 늘 있다
  view = {}
  for key, label in strategies.items():
    mine = [r for r in rows if r['strategy'] == key]
    first = mine[0] if mine else None
    view[key] = {'label': label, 'as_of': first['as_of'].isoformat() if first else None,
                 'source': SOURCE_NAME.get(first['source'], first['source']) if first else None,
                 'computed_at': first['computed_at'].isoformat(timespec='seconds') if first else None,
                 'items': [{'code': r['stck_shrn_iscd'], 'name': r['name'], 'note': r['note']} for r in mine]}
  return view

@router.get('/candidates')
def strategy_candidates(db: Session = Depends(get_db)) -> dict:
  return candidates_view(load_candidates(db))
