# 한국투자증권 REST 호출 (실전, 조회용). 토큰은 파일에 저장해 재사용한다 (자주 새로 받으면 발급이 제한된다)
import json
import time
from datetime import datetime
from pathlib import Path

import httpx

from config import settings

KIS_BASE_URL = 'https://openapi.koreainvestment.com:9443'
TOKEN_PATH = Path(__file__).parent / '.kis_token.json'
TOKEN_MARGIN_SECONDS = 600  # 만료 10분 전부터는 새로 받는다

def _read_cached_token(now: float) -> str | None:
  if not TOKEN_PATH.exists():
    return None
  cached = json.loads(TOKEN_PATH.read_text(encoding='utf-8'))
  return cached['access_token'] if cached['expires_at'] - TOKEN_MARGIN_SECONDS > now else None

def _issue_token() -> dict:
  res = httpx.post(
    f'{KIS_BASE_URL}/oauth2/tokenP',
    json={'grant_type': 'client_credentials', 'appkey': settings.KIS_APP_KEY, 'appsecret': settings.KIS_APP_SECRET},
    timeout=10,
  )
  res.raise_for_status()
  return res.json()

def get_token() -> str:
  token = _read_cached_token(time.time())
  if token:
    return token
  body = _issue_token()
  expires_at = datetime.strptime(body['access_token_token_expired'], '%Y-%m-%d %H:%M:%S').timestamp()
  TOKEN_PATH.write_text(json.dumps({'access_token': body['access_token'], 'expires_at': expires_at}), encoding='utf-8')
  return body['access_token']

def _headers(tr_id: str) -> dict:
  return {
    'authorization': f'Bearer {get_token()}',
    'appkey': settings.KIS_APP_KEY,
    'appsecret': settings.KIS_APP_SECRET,
    'tr_id': tr_id,
    'custtype': 'P',
  }

def _checked(res: httpx.Response) -> dict:
  # 응답 본문 전체를 돌려준다 (rt_cd '0'이 성공). 실패하면 KIS 메시지를 오류로 던진다
  res.raise_for_status()
  body = res.json()
  if body.get('rt_cd') != '0':
    raise RuntimeError(f"KIS 오류 {body.get('msg_cd')}: {body.get('msg1')}")
  return body

def kis_get(path: str, tr_id: str, params: dict) -> dict:
  return _checked(httpx.get(f'{KIS_BASE_URL}{path}', params=params, headers=_headers(tr_id), timeout=10))

def kis_post(path: str, tr_id: str, body: dict) -> dict:
  # 주문 같은 POST. 본문 키는 KIS 규칙대로 대문자다. 실패하면 KIS 메시지를 오류로 던진다 (재시도하지 않는다: 같은 주문이 두 번 나갈 수 있다)
  return _checked(httpx.post(f'{KIS_BASE_URL}{path}', json=body, headers=_headers(tr_id), timeout=10))
