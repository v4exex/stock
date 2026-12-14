# TRADING_MODE에 따라 주문 · 계좌 호출이 실전으로 갈지 모의투자로 갈지 고른다 (시세 조회는 항상 실전 키)
from functools import partial
from typing import Callable, NamedTuple

from config import settings
from kis.client import kis_get, kis_post

class Session(NamedTuple):
  label: str                       # '실전' 또는 '모의투자'
  account_no: str | None
  get: Callable[[str, str, dict], dict]
  post: Callable[[str, str, dict], dict]

def trading_session(mode: str | None = None) -> Session:
  # mode가 'mock'이면 모의투자, 그 밖(off · live)은 실전 계좌. 조회만 할 때 off여도 실전 계좌를 본다
  if (mode or settings.TRADING_MODE) == 'mock':
    return Session('모의투자', settings.KIS_MOCK_ACCOUNT_NO, partial(kis_get, mock=True), partial(kis_post, mock=True))
  return Session('실전', settings.KIS_ACCOUNT_NO, kis_get, kis_post)
