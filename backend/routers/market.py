# 시장 정보 API (spec/02-대시보드-지수.md). 한투 시세 조회 + 업비트 공개 시세(비트코인)만 한다
import time
from typing import Callable

from fastapi import APIRouter, Depends

from deps import current_role
from kis.market_hours import now_kst
from kis.market_index import fetch_all
from upbit.ticker import fetch_bitcoin

router = APIRouter(prefix='/api/market', tags=['market'], dependencies=[Depends(current_role)])   # 로그인한 사람만 (admin · guest)

CACHE_SECONDS = 60   # 대시보드를 열 때마다 한투를 7번 부르지 않게 잠깐 기억한다

def make_cached(load: Callable[[], dict], seconds: float = CACHE_SECONDS, clock: Callable[[], float] = time.monotonic) -> Callable[[], dict]:
  # 마지막 결과를 seconds 동안 그대로 돌려준다
  memory: dict = {}
  def cached() -> dict:
    now = clock()
    if 'value' not in memory or now - memory['at'] >= seconds:
      memory.update(value=load(), at=now)
    return memory['value']
  return cached

def load_indices() -> dict:
  # 한투 지수들 뒤에 업비트 비트코인을 붙인다 (한투에 비트코인이 없다)
  now = now_kst()
  return {'fetched_at': now.isoformat(timespec='seconds'), 'indices': [*fetch_all(now.date()), fetch_bitcoin()]}

indices_cached = make_cached(load_indices)

@router.get('/indices')
def indices() -> dict:
  return indices_cached()
