# /api/chart/{code}/position: admin만 · DB에서 읽기 (한투 없음, 읽는 함수를 바꿔 끼운다)
from datetime import date

from fastapi.testclient import TestClient

import routers.position as position
from deps import get_db
from main import app
from tests.routers.auth_helpers import auth_header, use_test_auth
from tests.rn.test_chart_position import ENTRY, SECOND, execution

client = TestClient(app)

def test_endpoint_is_admin_only_and_reads_store(monkeypatch):
  use_test_auth(monkeypatch)
  app.dependency_overrides[get_db] = lambda: None
  asked = []
  monkeypatch.setattr(position, 'load_rn_entries', lambda db, account, code: asked.append((account, code)) or [ENTRY])
  monkeypatch.setattr(position, 'load_rn_seconds', lambda db, account, code: [SECOND])
  monkeypatch.setattr(position, 'load_executions', lambda db, account, code: [
    {**execution(date(2026, 10, 1), '0000123', 'buy', 10, 780000, 78000), 'strategy': 'rn', 'how': 'bot'}])
  monkeypatch.setattr(position.settings, 'TRADING_MODE', 'off')
  try:
    assert client.get('/api/chart/005930/position', headers=auth_header('guest')).status_code == 403
    assert client.get('/api/chart/005930/position').status_code == 401
    ok = client.get('/api/chart/005930/position', headers=auth_header('admin')).json()
    assert ok['account'] == 'live' and asked == [('live', '005930')]
    assert ok['executions'][0]['label'] == '1차' and ok['entries'][0]['avg_price'] == 78000
    assert client.get('/api/chart/abc/position', headers=auth_header('admin')).status_code == 400
  finally:
    app.dependency_overrides.clear()

def test_mock_mode_reads_paper_account(monkeypatch):
  monkeypatch.setattr(position.settings, 'TRADING_MODE', 'mock')
  assert position.account_alias() == 'paper'
