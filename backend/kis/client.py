# 한국투자증권 REST 호출. 기본은 실전, mock=True면 모의투자(주소 · 앱키 · 토큰 파일이 따로다). 토큰은 파일에 저장해 재사용한다 (자주 새로 받으면 발급이 제한된다)
import json
import time
from datetime import datetime
from pathlib import Path
from typing import NamedTuple

import httpx

from config import settings

KIS_BASE_URL = 'https://openapi.koreainvestment.com:9443'
KIS_MOCK_BASE_URL = 'https://openapivts.koreainvestment.com:29443'
TOKEN_PATH = Path(__file__).parent / '.kis_token.json'
MOCK_TOKEN_PATH = Path(__file__).parent / '.kis_mock_token.json'
TOKEN_MARGIN_SECONDS = 600  # 만료 10분 전부터는 새로 받는다

class Profile(NamedTuple):
  base_url: str
  app_key: str
  app_secret: str
  token_path: Path

def profile(mock: bool = False) -> Profile:
  if not mock:
    return Profile(KIS_BASE_URL, settings.KIS_APP_KEY, settings.KIS_APP_SECRET, TOKEN_PATH)
  if not (settings.KIS_MOCK_APP_KEY and settings.KIS_MOCK_APP_SECRET):
    raise ValueError('모의투자에는 .env의 KIS_MOCK_APP_KEY · KIS_MOCK_APP_SECRET이 필요합니다')
  return Profile(KIS_MOCK_BASE_URL, settings.KIS_MOCK_APP_KEY, settings.KIS_MOCK_APP_SECRET, MOCK_TOKEN_PATH)

def mock_tr_id(tr_id: str) -> str:
  # 모의투자 TR ID는 실전 TR ID의 첫 글자 T를 V로 바꾼 것이다 (TTTC0012U → VTTC0012U). 시세 조회(FHK…)는 모의도 같다
  return 'V' + tr_id[1:] if tr_id.startswith('T') else tr_id

def _read_cached_token(path: Path, now: float) -> str | None:
  if not path.exists():
    return None
  cached = json.loads(path.read_text(encoding='utf-8'))
  return cached['access_token'] if cached['expires_at'] - TOKEN_MARGIN_SECONDS > now else None

def _issue_token(p: Profile) -> dict:
  res = httpx.post(
    f'{p.base_url}/oauth2/tokenP',
    json={'grant_type': 'client_credentials', 'appkey': p.app_key, 'appsecret': p.app_secret},
    timeout=10,
  )
  res.raise_for_status()
  return res.json()

def get_token(p: Profile) -> str:
  token = _read_cached_token(p.token_path, time.time())
  if token:
    return token
  body = _issue_token(p)
  expires_at = datetime.strptime(body['access_token_token_expired'], '%Y-%m-%d %H:%M:%S').timestamp()
  p.token_path.write_text(json.dumps({'access_token': body['access_token'], 'expires_at': expires_at}), encoding='utf-8')
  return body['access_token']

def _headers(p: Profile, tr_id: str) -> dict:
  return {
    'authorization': f'Bearer {get_token(p)}',
    'appkey': p.app_key,
    'appsecret': p.app_secret,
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

def _tr_id(tr_id: str, mock: bool) -> str:
  return mock_tr_id(tr_id) if mock else tr_id

def kis_get(path: str, tr_id: str, params: dict, mock: bool = False) -> dict:
  p = profile(mock)
  return _checked(httpx.get(f'{p.base_url}{path}', params=params, headers=_headers(p, _tr_id(tr_id, mock)), timeout=10))

def kis_post(path: str, tr_id: str, body: dict, mock: bool = False) -> dict:
  # 주문 같은 POST. 본문 키는 KIS 규칙대로 대문자다. 실패하면 KIS 메시지를 오류로 던진다 (재시도하지 않는다: 같은 주문이 두 번 나갈 수 있다)
  p = profile(mock)
  return _checked(httpx.post(f'{p.base_url}{path}', json=body, headers=_headers(p, _tr_id(tr_id, mock)), timeout=10))
