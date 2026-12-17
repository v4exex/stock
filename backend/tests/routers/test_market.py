# /api/market/indices: 응답 모양과 60초 캐시. 한투는 부르지 않는다 (가짜로 바꾼다)
from fastapi.testclient import TestClient

import routers.market as market
from main import app

def test_indices_endpoint_returns_fetched_list(monkeypatch):
  monkeypatch.setattr(market, 'indices_cached', lambda: {'fetched_at': '2026-12-17T15:32:00+09:00', 'indices': [{'key': 'KOSPI'}]})
  res = TestClient(app).get('/api/market/indices')
  assert res.status_code == 200 and res.json()['indices'] == [{'key': 'KOSPI'}]

def test_cache_reuses_result_within_seconds():
  calls, now = [], [0.0]
  def load():
    calls.append(1)
    return {'n': len(calls)}
  cached = market.make_cached(load, seconds=60, clock=lambda: now[0])
  assert cached() == {'n': 1}
  now[0] = 59
  assert cached() == {'n': 1} and len(calls) == 1
  now[0] = 60
  assert cached() == {'n': 2}
