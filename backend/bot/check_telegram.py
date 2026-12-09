# 텔레그램 봇 토큰이 맞는지 확인한다. 토큰은 출력하지 않는다. 사용: uv run python -m bot.bot/check_telegram
# 봇에게 아무 말이나 먼저 보낸 뒤 실행하면 본인 chat_id도 보여 준다 (.env의 TELEGRAM_CHAT_ID에 넣는다)
import httpx

from config import settings

API = 'https://api.telegram.org/bot{token}/{method}'

def call(method: str) -> dict:
  # 오류 메시지에 주소(= 토큰)가 섞이지 않게 상태만 돌려준다
  try:
    res = httpx.get(API.format(token=settings.TELEGRAM_BOT_TOKEN, method=method), timeout=10)
  except httpx.HTTPError as e:
    return {'ok': False, 'description': f'네트워크 오류 ({type(e).__name__})'}
  return res.json() if res.headers.get('content-type', '').startswith('application/json') else {'ok': False, 'description': f'응답 {res.status_code}'}

def chat_ids(updates: list[dict]) -> set[int]:
  return {u['message']['chat']['id'] for u in updates if 'message' in u}

if __name__ == '__main__':
  if not settings.TELEGRAM_BOT_TOKEN:
    raise SystemExit('.env에 TELEGRAM_BOT_TOKEN이 없습니다')
  me = call('getMe')
  if not me['ok']:
    raise SystemExit(f'토큰이 올바르지 않습니다: {me.get("description")}')
  print(f'토큰 정상: 봇 @{me["result"]["username"]} ({me["result"]["first_name"]}), 토큰 길이 {len(settings.TELEGRAM_BOT_TOKEN)}자')
  ids = chat_ids(call('getUpdates').get('result', []))
  print(f'봇에게 말을 건 chat_id: {sorted(ids)}' if ids else '봇에게 먼저 아무 말이나 보낸 뒤 다시 실행하면 chat_id가 보입니다')
  if settings.TELEGRAM_CHAT_ID:
    print('.env의 TELEGRAM_CHAT_ID와 일치' if settings.TELEGRAM_CHAT_ID in ids else '.env의 TELEGRAM_CHAT_ID가 위 목록에 없습니다')
