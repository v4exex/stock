# 로그인 토큰 (PyJWT, HS256). 담는 것: 역할(admin · guest)과 만료 시각뿐
from datetime import datetime, timedelta, timezone

import jwt

ALGORITHM = 'HS256'
ROLES = ('admin', 'guest')
MIN_SECRET_LENGTH = 32   # HS256 키는 32바이트 이상 (PyJWT 권장)

class TokenError(Exception):
  # 토큰이 없거나 틀리거나 만료됨. 사용자에게 보일 한국어 사유를 담는다
  pass

def check_secret(secret: str | None) -> str:
  if not secret or len(secret.encode('utf-8')) < MIN_SECRET_LENGTH:
    raise TokenError('서버에 로그인 설정이 없습니다 (backend/.env의 AUTH_SECRET을 32자 이상으로)')
  return secret

def issue_token(role: str, secret: str | None, days: int, now: datetime | None = None) -> str:
  if role not in ROLES:
    raise ValueError(f'모르는 역할입니다: {role}')
  now = now or datetime.now(timezone.utc)
  return jwt.encode({'role': role, 'exp': now + timedelta(days=days)}, check_secret(secret), algorithm=ALGORITHM)

def read_token(token: str | None, secret: str | None) -> str:
  # 토큰에서 역할을 꺼낸다. 문제가 있으면 TokenError
  if not token:
    raise TokenError('로그인이 필요합니다')
  try:
    payload = jwt.decode(token, check_secret(secret), algorithms=[ALGORITHM])
  except jwt.ExpiredSignatureError:
    raise TokenError('로그인이 만료되었습니다. 다시 로그인해 주세요')
  except jwt.InvalidTokenError:
    raise TokenError('로그인 정보가 올바르지 않습니다. 다시 로그인해 주세요')
  role = payload.get('role')
  if role not in ROLES:
    raise TokenError('로그인 정보가 올바르지 않습니다. 다시 로그인해 주세요')
  return role
