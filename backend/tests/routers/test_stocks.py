# /api/stocks/search: 이름 일부로 종목 찾기 (DB · 한투 없음, 마스터 · 일봉 종목을 바꿔 끼운다)
from fastapi.testclient import TestClient

import routers.stocks as stocks
from deps import get_db
from main import app
from tests.routers.auth_helpers import auth_header, use_test_auth

client = TestClient(app)
MASTER = [{'code': '009150', 'name': '삼성전기', 'market': 'kospi'}, {'code': '005930', 'name': '삼성전자', 'market': 'kospi'},
          {'code': '028260', 'name': '삼성물산', 'market': 'kospi'}, {'code': '247540', 'name': '에코프로비엠', 'market': 'kosdaq'},
          {'code': '000660', 'name': 'SK하이닉스', 'market': 'kospi'}, {'code': '207940', 'name': '삼성바이오로직스', 'market': 'kospi'}]
CHARTED = {'009150', '005930', '247540', '000660', '207940'}   # 삼성물산은 일봉이 없다

def test_search_by_part_of_name_only_charted():
  assert [s['name'] for s in stocks.search(MASTER, CHARTED, '삼성')] == ['삼성전기', '삼성전자', '삼성바이오로직스']
  assert stocks.search(MASTER, CHARTED, '프로') == [{'code': '247540', 'name': '에코프로비엠', 'market': '코스닥'}]

def test_search_prefers_prefix_ignores_case_and_spaces():
  assert [s['name'] for s in stocks.search(MASTER, CHARTED, 'sk하이')] == ['SK하이닉스']
  assert [s['name'] for s in stocks.search(MASTER, CHARTED, '삼성 전자')] == ['삼성전자']
  assert [s['code'] for s in stocks.search(MASTER, CHARTED, '005930')] == ['005930']
  assert stocks.search(MASTER, CHARTED, '  ') == []

def test_endpoint_needs_login(monkeypatch):
  use_test_auth(monkeypatch)
  app.dependency_overrides[get_db] = lambda: None
  monkeypatch.setattr(stocks, 'stock_master', lambda: {s['code']: s for s in MASTER})
  monkeypatch.setattr(stocks, 'charted_codes', lambda db: CHARTED)
  try:
    assert client.get('/api/stocks/search?q=삼성').status_code == 401
    ok = client.get('/api/stocks/search', params={'q': '전기'}, headers=auth_header('guest'))
    assert ok.status_code == 200 and ok.json() == [{'code': '009150', 'name': '삼성전기', 'market': '코스피'}]
  finally:
    app.dependency_overrides.clear()

from datetime import date, datetime

from kis.market_hours import KST

def candidate_row(code, name, source='morning'):
  return {'strategy': 'rn', 'stck_shrn_iscd': code, 'name': name, 'note': '200,000선 · 매수가 208,000', 'as_of': date(2026, 12, 17),
          'source': source, 'computed_at': datetime(2026, 12, 18, 8, 40, tzinfo=KST)}

def test_candidates_view_groups_by_strategy_and_keeps_empty_ones():
  view = stocks.candidates_view([candidate_row('009150', '삼성전기'), candidate_row('001570', '금양')])
  assert view['rn']['label'] == 'RN' and view['rn']['source'] == '아침 알림' and view['rn']['as_of'] == '2026-12-17'
  assert [i['code'] for i in view['rn']['items']] == ['009150', '001570'] and view['rn']['items'][0]['note'].startswith('200,000선')
  empty = stocks.candidates_view([], {'rn': 'RN', 'x': '다른 기법'})
  assert empty['rn']['items'] == [] and empty['x'] == {'label': '다른 기법', 'as_of': None, 'source': None, 'computed_at': None, 'items': []}

def test_candidates_endpoint_needs_login(monkeypatch):
  use_test_auth(monkeypatch)
  app.dependency_overrides[get_db] = lambda: None
  monkeypatch.setattr(stocks, 'load_candidates', lambda db: [candidate_row('009150', '삼성전기', 'live')])
  try:
    assert client.get('/api/stocks/candidates').status_code == 401
    ok = client.get('/api/stocks/candidates', headers=auth_header('guest')).json()
    assert ok['rn']['items'][0]['name'] == '삼성전기' and ok['rn']['source'] == '장중 알림'
  finally:
    app.dependency_overrides.clear()
