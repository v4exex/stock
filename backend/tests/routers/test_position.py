# /api/chart/{code}/position: admin만 · 기록이 없으면 한투를 부르지 않음 · 조회 실패해도 기록은 보임 (DB · 한투 없음)
from datetime import date

from fastapi.testclient import TestClient

import routers.position as position
from deps import get_db
from main import app
from tests.routers.auth_helpers import auth_header, use_test_auth
from tests.rn.test_chart_position import ENTRY, SECOND, order

client = TestClient(app)
TODAY = date(2026, 12, 18)

def test_no_entries_skips_kis():
  def fetch(begin, end, before):
    raise AssertionError('한투를 부르면 안 된다')
  assert position.build([], [], fetch, TODAY) == {'entries': [], 'executions': [], 'error': None}

def test_fetches_from_first_order_and_merges_periods():
  asked = []
  def fetch(begin, end, before):
    asked.append((begin, before))
    return [order('20261001', '0000123', '02', 10, 780000, 78000)] if not before else []
  result = position.build([{**ENTRY, 'ord_dt': date(2026, 6, 1)}], [SECOND], fetch, TODAY)
  assert asked == [(date(2026, 6, 1), True), (date(2026, 9, 20), False)] and result['error'] is None
  assert len(result['executions']) == 1 and result['entries'][0]['avg_price'] == 78000

def test_kis_failure_keeps_entries_with_error():
  def fetch(begin, end, before):
    raise RuntimeError('KIS 오류')
  result = position.build([ENTRY], [SECOND], fetch, TODAY)
  assert result['executions'] == [] and len(result['entries']) == 1 and '체결 조회에 실패' in result['error']

def test_endpoint_is_admin_only(monkeypatch):
  use_test_auth(monkeypatch)
  app.dependency_overrides[get_db] = lambda: None
  monkeypatch.setattr(position, 'load_entries', lambda db, code, account_type: [])
  monkeypatch.setattr(position, 'load_seconds', lambda db, code, account_type: [])
  try:
    assert client.get('/api/chart/009150/position', headers=auth_header('guest')).status_code == 403
    assert client.get('/api/chart/009150/position').status_code == 401
    ok = client.get('/api/chart/009150/position', headers=auth_header('admin'))
    assert ok.status_code == 200 and ok.json()['entries'] == [] and ok.json()['code'] == '009150'
    assert client.get('/api/chart/abc/position', headers=auth_header('admin')).status_code == 400
  finally:
    app.dependency_overrides.clear()
