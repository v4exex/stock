# 로그인 API (spec/04-로그인.md). 계정은 admin · guest 두 개, 비밀번호 해시는 backend/.env
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from auth.password import verify_password
from auth.token import TokenError, issue_token
from config import settings
from deps import current_role

router = APIRouter(prefix='/api/auth', tags=['auth'])

class LoginIn(BaseModel):
  username: str
  password: str

def stored_hash(username: str) -> str | None:
  return {'admin': settings.ADMIN_PASSWORD_HASH, 'guest': settings.GUEST_PASSWORD_HASH}.get(username)

@router.post('/login')
def login(body: LoginIn) -> dict:
  # 어느 쪽이 틀렸는지(아이디 · 비밀번호) 알려 주지 않는다
  if not verify_password(body.password, stored_hash(body.username)):
    raise HTTPException(status_code=401, detail='아이디 또는 비밀번호가 맞지 않습니다')
  try:
    token = issue_token(body.username, settings.AUTH_SECRET, settings.AUTH_TOKEN_DAYS)
  except TokenError as error:
    raise HTTPException(status_code=503, detail=str(error))
  return {'access_token': token, 'token_type': 'bearer', 'role': body.username}

@router.get('/me')
def me(role: str = Depends(current_role)) -> dict:
  return {'role': role}
