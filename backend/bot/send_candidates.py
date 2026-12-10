# 후보 알림을 내 텔레그램으로 보낸다. 사용: uv run python -m bot.bot/send_candidates --demo
# --demo: 가짜 데이터(삼성전자 150,000원)로 알림 모양을 확인한다. 버튼은 아직 눌러도 동작하지 않는다 (처리하는 봇이 없다)
import asyncio
import sys
from datetime import date
from decimal import Decimal

from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup

from config import settings
from kis.market_hours import now_kst
from rn.candidate import Candidate
from screening.bad_news import BadNews
from bot.messages import Message, build_messages

DEMO_NOTICE = '🧪 테스트 알림입니다. 아래 내용은 가짜 데이터이며, 버튼은 아직 동작하지 않습니다.'

def demo_found() -> dict:
  # 삼성전자 150,000원: 150,000선(상단 200,000)의 예약가 156,000보다 낮아 "이미 매수가 아래"로 나온다
  candidate = Candidate(lower=150_000, upper=200_000, zone_price=156_000, distance=Decimal(150_000 - 156_000) / 150_000, below=True)
  return {'code': '005930', 'name': '삼성전자', 'close': 150_000, 'market_cap': 10_844_846,
          'big_volume_days': 243, 'days_since_touch': 12, 'candidate': candidate,
          'bad_news': [BadNews(date(2026, 12, 8), '유상증자', '삼성전자(주) 유상증자결정(가짜 데이터)')]}

def to_markup(message: Message) -> InlineKeyboardMarkup | None:
  if not message.buttons:
    return None
  return InlineKeyboardMarkup([[InlineKeyboardButton(b.text, callback_data=b.data) for b in row] for row in message.buttons])

async def send_messages(messages: list[Message], token: str, chat_id: int) -> None:
  async with Bot(token) as bot:
    for message in messages:
      await bot.send_message(chat_id=chat_id, text=message.text, reply_markup=to_markup(message))

def demo_messages() -> list[Message]:
  return [Message(DEMO_NOTICE, [])] + build_messages([demo_found()], now_kst().date(), capital=settings.TOTAL_CAPITAL)

if __name__ == '__main__':
  if '--demo' not in sys.argv:
    raise SystemExit('지금은 --demo만 지원합니다: uv run python -m bot.send_candidates --demo')
  if not (settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_CHAT_ID):
    raise SystemExit('.env에 TELEGRAM_BOT_TOKEN과 TELEGRAM_CHAT_ID가 필요합니다')
  messages = demo_messages()
  asyncio.run(send_messages(messages, settings.TELEGRAM_BOT_TOKEN, settings.TELEGRAM_CHAT_ID))
  print(f'테스트 알림 {len(messages)}건을 보냈습니다')
