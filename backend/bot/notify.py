# 글 한 개를 본인 텔레그램으로 보낸다 (서버 cron 스크립트용: server/notify.sh). 사용: python -m bot.notify "보낼 글"
# 봇 앱과 따로 돈다. sendMessage만 부르고 getUpdates는 부르지 않아 서버에서 도는 봇과 충돌하지 않는다
# 실패 · 경고(⚠️ · ❌로 시작하는 글)는 웹 알림(alerts)에도 남긴다. 성공 글은 텔레그램만 (bot/alert_log.py)
import sys
from typing import Callable

import httpx

from bot.alert_log import record_alert
from bot.job_log import is_failure
from config import settings

API = 'https://api.telegram.org/bot{token}/sendMessage'
Post = Callable[..., httpx.Response]

def send_text(text: str, token: str, chat_id: int, post: Post = httpx.post) -> str | None:
  # 보냈으면 None, 못 보냈으면 사유. 사유에는 주소(= 토큰)를 섞지 않는다
  try:
    res = post(API.format(token=token), json={'chat_id': chat_id, 'text': text}, timeout=10)
  except httpx.HTTPError as error:
    return f'네트워크 오류 ({type(error).__name__})'
  return None if res.status_code == 200 else f'텔레그램 응답 {res.status_code}'

if __name__ == '__main__':
  text = ' '.join(sys.argv[1:]).strip()
  if not text:
    raise SystemExit('보낼 글이 없습니다. 사용: python -m bot.notify "보낼 글"')
  if not (settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_CHAT_ID):
    raise SystemExit('.env에 TELEGRAM_BOT_TOKEN과 TELEGRAM_CHAT_ID가 필요합니다')
  reason = send_text(text, settings.TELEGRAM_BOT_TOKEN, settings.TELEGRAM_CHAT_ID)
  if is_failure(text):
    record_alert('failure', text)
  if reason:
    raise SystemExit(f'텔레그램 알림 실패: {reason}')
