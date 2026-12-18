# 라우터 테스트용 로그인 설정: 가짜 비밀 키 · admin 비밀번호 해시를 settings에 끼우고, 토큰 머리를 만든다
from auth.password import hash_password
from auth.token import issue_token
from config import settings

SECRET = 'test-secret-key-that-is-at-least-32-bytes!'
ADMIN_PW = 'admin-pass-1234'

def use_test_auth(monkeypatch) -> None:
  monkeypatch.setattr(settings, 'AUTH_SECRET', SECRET)
  monkeypatch.setattr(settings, 'GUEST_FULL_ACCESS', False)   # 기본은 열려 있으므로 admin 전용 검사는 닫은 채로 시험한다
  monkeypatch.setattr(settings, 'ADMIN_PASSWORD_HASH', hash_password(ADMIN_PW, salt=b'0' * 16))

def auth_header(role: str = 'admin') -> dict:
  return {'Authorization': f'Bearer {issue_token(role, SECRET, days=1)}'}
