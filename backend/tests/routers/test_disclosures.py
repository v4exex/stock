# /api/chart/{code}/disclosures: admin만 · 악재 공시만 (DB 없음, 읽는 함수를 바꿔 끼운다)
from datetime import date

from fastapi.testclient import TestClient

import routers.disclosures as disclosures
from deps import get_db
from main import app
from tests.routers.auth_helpers import auth_header, use_test_auth

client = TestClient(app)
ROWS = [{'data_dt': date(2026, 3, 2), 'data_tm': '160000', 'title': '(주)예시 유상증자결정(주주배정후 실권주 일반공모)'},
        {'data_dt': date(2026, 3, 3), 'data_tm': '090000', 'title': '(주)예시 단일판매ㆍ공급계약체결'}]

def test_bad_only_keeps_bad_with_label():
  assert disclosures.bad_only(ROWS) == [{**ROWS[0], 'label': '유상증자'}]

def test_endpoint_is_admin_only(monkeypatch):
  use_test_auth(monkeypatch)
  app.dependency_overrides[get_db] = lambda: None
  monkeypatch.setattr(disclosures, 'load_titles', lambda db, code: ROWS)
  try:
    assert client.get('/api/chart/009150/disclosures', headers=auth_header('guest')).status_code == 403
    ok = client.get('/api/chart/009150/disclosures', headers=auth_header('admin')).json()
    assert ok == [{'data_dt': '2026-03-02', 'data_tm': '160000', 'title': ROWS[0]['title'], 'label': '유상증자'}]
    assert client.get('/api/chart/abc/disclosures', headers=auth_header('admin')).status_code == 400
  finally:
    app.dependency_overrides.clear()
