# /api/chart/{code}/investors: 로그인한 사람 모두 · 최근 줄 + 5 · 10 · 20일 합계 (DB 없음)
from datetime import date, timedelta

from fastapi.testclient import TestClient

import routers.investors as investors
from deps import get_db
from main import app
from tests.routers.auth_helpers import auth_header, use_test_auth

client = TestClient(app)

def row(i, frgn):
  return {'stck_bsop_date': date(2026, 12, 10) - timedelta(days=i), 'frgn_ntby_qty': frgn, 'orgn_ntby_qty': 0, 'prsn_ntby_qty': -frgn,
          'frgn_ntby_tr_pbmn': frgn, 'orgn_ntby_tr_pbmn': 1, 'prsn_ntby_tr_pbmn': -frgn}

ROWS = [row(i, 100) for i in range(7)]   # 7일치뿐

def test_sums_use_available_days():
  s = investors.sums(ROWS)
  assert [x['days'] for x in s] == [5, 10, 20]
  assert (s[0]['frgn_ntby_tr_pbmn'], s[1]['frgn_ntby_tr_pbmn'], s[2]['orgn_ntby_tr_pbmn']) == (500, 700, 7)

def test_endpoint_needs_login_and_returns_iso_dates(monkeypatch):
  use_test_auth(monkeypatch)
  app.dependency_overrides[get_db] = lambda: None
  asked = []
  monkeypatch.setattr(investors, 'load_recent', lambda db, code, days: asked.append(days) or ROWS)
  try:
    assert client.get('/api/chart/180640/investors').status_code == 401
    ok = client.get('/api/chart/180640/investors', headers=auth_header('guest')).json()
    assert ok['rows'][0]['stck_bsop_date'] == '2026-12-10' and len(ok['sums']) == 3
    client.get('/api/chart/180640/investors?days=999', headers=auth_header('guest'))
    assert asked == [20, 60]
    assert client.get('/api/chart/abc/investors', headers=auth_header('guest')).status_code == 400
  finally:
    app.dependency_overrides.clear()
