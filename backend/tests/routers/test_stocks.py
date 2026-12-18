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
