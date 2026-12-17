# 시장 정보 API (spec/02-대시보드-지수.md). 한투 시세 조회만 한다
import time
from typing import Callable

from fastapi import APIRouter

from kis.market_hours import now_kst
from kis.market_index import fetch_all

router = APIRouter(prefix='/api/market', tags=['market'])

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
  now = now_kst()
  return {'fetched_at': now.isoformat(timespec='seconds'), 'indices': fetch_all(now.date())}

indices_cached = make_cached(load_indices)

@router.get('/indices')
def indices() -> dict:
  return indices_cached()
