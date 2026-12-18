# /api/jobs: 하루치 작업 기록, admin만. DB는 쓰지 않는다 (load_runs · get_db를 바꿔 끼운다)
from datetime import date, datetime

from fastapi.testclient import TestClient

import routers.jobs as jobs
from config import settings
from deps import get_db
from kis.market_hours import KST
from main import app
from tests.routers.auth_helpers import auth_header, use_test_auth

client = TestClient(app)
RUN = {'job': 'backup', 'started_at': '2026-12-17T05:00:03+09:00', 'finished_at': '2026-12-17T05:00:40+09:00', 'ok': True, 'summary': 'daily_20261217.dump (210M)'}

def fake_db(monkeypatch, seen: list):
  app.dependency_overrides[get_db] = lambda: None
  monkeypatch.setattr(jobs, 'load_runs', lambda db, day: seen.append(day) or [RUN])

def test_day_bounds_are_korean_midnight():
  start, end = jobs.day_bounds(date(2026, 12, 17))
  assert start == datetime(2026, 12, 17, 0, 0, tzinfo=KST) and (end - start).days == 1

def test_admin_gets_runs_of_the_day(monkeypatch):
  use_test_auth(monkeypatch)
  seen = []
  fake_db(monkeypatch, seen)
  try:
    res = client.get('/api/jobs?date=2026-12-17', headers=auth_header('admin'))
  finally:
    app.dependency_overrides.clear()
  body = res.json()
  assert res.status_code == 200 and body['date'] == '2026-12-17' and body['runs'] == [RUN]
  assert body['jobs']['backup'] == 'DB 백업' and seen == [date(2026, 12, 17)]

def test_guest_and_anonymous_are_refused(monkeypatch):
  use_test_auth(monkeypatch)
  fake_db(monkeypatch, [])
  try:
    assert client.get('/api/jobs', headers=auth_header('guest')).status_code == 403
    assert client.get('/api/jobs').status_code == 401
  finally:
    app.dependency_overrides.clear()

def test_guest_is_allowed_when_guest_full_access(monkeypatch):
  use_test_auth(monkeypatch)
  monkeypatch.setattr(settings, 'GUEST_FULL_ACCESS', True)
  fake_db(monkeypatch, [])
  try:
    assert client.get('/api/jobs', headers=auth_header('guest')).status_code == 200
    assert client.get('/api/jobs').status_code == 401
  finally:
    app.dependency_overrides.clear()

def test_bad_date_is_400_in_korean(monkeypatch):
  use_test_auth(monkeypatch)
  fake_db(monkeypatch, [])
  try:
    res = client.get('/api/jobs?date=12-17', headers=auth_header('admin'))
  finally:
    app.dependency_overrides.clear()
  assert res.status_code == 400 and 'YYYY-MM-DD' in res.json()['detail']
