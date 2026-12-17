# 라우터 테스트용 로그인 설정: 가짜 비밀 키 · 비밀번호 해시를 settings에 끼우고, 토큰 머리를 만든다
from auth.password import hash_password
from auth.token import issue_token
from config import settings

SECRET = 'test-secret-key-that-is-at-least-32-bytes!'
ADMIN_PW, GUEST_PW = 'admin-pass-1234', 'guest-pass-1234'

def use_test_auth(monkeypatch) -> None:
  monkeypatch.setattr(settings, 'AUTH_SECRET', SECRET)
  monkeypatch.setattr(settings, 'ADMIN_PASSWORD_HASH', hash_password(ADMIN_PW, salt=b'0' * 16))
  monkeypatch.setattr(settings, 'GUEST_PASSWORD_HASH', hash_password(GUEST_PW, salt=b'1' * 16))

def auth_header(role: str = 'admin') -> dict:
  return {'Authorization': f'Bearer {issue_token(role, SECRET, days=1)}'}
