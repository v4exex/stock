# 라우터가 함께 쓰는 의존성. 로그인 확인: Authorization: Bearer <토큰> 에서 역할(admin · guest)을 꺼낸다
from typing import Iterator

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from auth.token import TokenError, read_token
from config import settings
from database import engine

def get_db() -> Iterator[Session]:
  # 요청 하나에 DB 세션 하나. 끝나면 닫는다
  with Session(engine) as db:
    yield db

def bearer_token(authorization: str | None) -> str | None:
  if not authorization or not authorization.lower().startswith('bearer '):
    return None
  return authorization[7:].strip() or None

def current_role(authorization: str | None = Header(default=None)) -> str:
  # 로그인한 사람의 역할. 없거나 틀리면 401 (프론트는 로그인 화면으로 보낸다)
  try:
    return read_token(bearer_token(authorization), settings.AUTH_SECRET)
  except TokenError as error:
    raise HTTPException(status_code=401, detail=str(error))

def admin_only(role: str = Depends(current_role)) -> str:
  if role != 'admin' and not settings.GUEST_FULL_ACCESS:
    raise HTTPException(status_code=403, detail='admin만 볼 수 있습니다')
  return role
