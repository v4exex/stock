# 로그인 API · 토큰 · 비밀번호 해시. 네트워크 · DB 없음
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from auth.password import hash_password, verify_password
from auth.token import TokenError, issue_token, read_token
from main import app
from tests.routers.auth_helpers import ADMIN_PW, SECRET, auth_header, use_test_auth

client = TestClient(app)

def test_password_hash_round_trip():
  stored = hash_password('맞는비밀번호123')
  assert stored.startswith('scrypt$') and verify_password('맞는비밀번호123', stored)
  assert not verify_password('틀린비밀번호', stored)
  assert not verify_password('아무거나', None) and not verify_password('아무거나', '모양이다름')

def test_token_round_trip_expiry_and_tampering():
  assert read_token(issue_token('guest', SECRET, days=1), SECRET) == 'guest'
  old = issue_token('admin', SECRET, days=1, now=datetime.now(timezone.utc) - timedelta(days=2))
  with pytest.raises(TokenError, match='만료'):
    read_token(old, SECRET)
  with pytest.raises(TokenError, match='올바르지'):
    read_token(issue_token('admin', SECRET, days=1), 'another-secret-key-that-is-32-bytes-long')
  with pytest.raises(TokenError, match='로그인이 필요'):
    read_token(None, SECRET)

def test_short_or_missing_secret_is_refused():
  with pytest.raises(TokenError, match='AUTH_SECRET'):
    issue_token('admin', 'short', days=1)

def test_guest_needs_no_password(monkeypatch):
  use_test_auth(monkeypatch)
  res = client.post('/api/auth/login', json={'username': 'guest'})
  assert res.status_code == 200 and res.json()['role'] == 'guest'
  me = client.get('/api/auth/me', headers={'Authorization': f"Bearer {res.json()['access_token']}"})
  assert me.json() == {'role': 'guest'}

def test_admin_logs_in_with_password(monkeypatch):
  use_test_auth(monkeypatch)
  res = client.post('/api/auth/login', json={'username': 'admin', 'password': ADMIN_PW})
  assert res.status_code == 200 and res.json()['role'] == 'admin'

def test_wrong_password_or_unknown_user_is_401_in_korean(monkeypatch):
  use_test_auth(monkeypatch)
  for body in ({'username': 'admin', 'password': 'wrong'}, {'username': 'admin'}, {'username': 'root', 'password': ADMIN_PW}):
    res = client.post('/api/auth/login', json=body)
    assert res.status_code == 401 and res.json()['detail'] == '아이디 또는 비밀번호가 맞지 않습니다'

def test_missing_secret_is_503(monkeypatch):
  use_test_auth(monkeypatch)
  monkeypatch.setattr('config.settings.AUTH_SECRET', None)
  res = client.post('/api/auth/login', json={'username': 'admin', 'password': ADMIN_PW})
  assert res.status_code == 503 and 'AUTH_SECRET' in res.json()['detail']

def test_me_without_token_is_401(monkeypatch):
  use_test_auth(monkeypatch)
  assert client.get('/api/auth/me').status_code == 401
  assert client.get('/api/auth/me', headers=auth_header('admin')).json() == {'role': 'admin'}
