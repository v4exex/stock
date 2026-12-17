# cron 알림 보내기(bot.notify.send_text): 네트워크 없이 가짜 post로 확인한다
import httpx

from bot.notify import send_text

TOKEN = '123:SECRET'

def fake_post(status=200, error=None, calls=None):
  def post(url, json, timeout):
    if calls is not None:
      calls.append((url, json))
    if error:
      raise error
    return httpx.Response(status)
  return post

def test_sends_text_to_chat():
  calls = []
  assert send_text('✅ 수집 끝', TOKEN, 111, post=fake_post(calls=calls)) is None
  assert calls == [(f'https://api.telegram.org/bot{TOKEN}/sendMessage', {'chat_id': 111, 'text': '✅ 수집 끝'})]

def test_failure_reason_never_contains_token():
  for post, word in ((fake_post(status=401), '401'), (fake_post(error=httpx.ConnectError(f'bot{TOKEN} 연결 실패')), '네트워크')):
    reason = send_text('글', TOKEN, 111, post=post)
    assert word in reason and TOKEN not in reason and 'SECRET' not in reason
