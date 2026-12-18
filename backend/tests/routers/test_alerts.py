# /api/alerts: admin만 · 최신이 먼저 · limit (DB 없음, 읽는 함수를 바꿔 끼운다)
from fastapi.testclient import TestClient

import routers.alerts as alerts
from deps import get_db
from main import app
from tests.routers.auth_helpers import auth_header, use_test_auth

client = TestClient(app)
ROW = {'id': 3, 'created_at': '2026-12-18T15:45:00+09:00', 'kind': 'trade', 'text': '✅ 1차 체결', 'link': '/chart/005930'}

def test_admin_only_and_limit(monkeypatch):
  use_test_auth(monkeypatch)
  app.dependency_overrides[get_db] = lambda: None
  asked = []
  monkeypatch.setattr(alerts, 'load_alerts', lambda db, limit: asked.append(limit) or [ROW])
  try:
    assert client.get('/api/alerts', headers=auth_header('guest')).status_code == 403
    assert client.get('/api/alerts').status_code == 401
    assert client.get('/api/alerts', headers=auth_header('admin')).json() == [ROW]
    client.get('/api/alerts?limit=5000', headers=auth_header('admin'))
    assert asked == [100, 200]
  finally:
    app.dependency_overrides.clear()
