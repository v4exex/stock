# 웹 알림 남기기: 종류 · 이동 주소 · 실패 글 · 텔레그램과 함께 남기기 (DB · 텔레그램 없음)
import asyncio
from datetime import datetime

from bot.alert_log import alert_row, link_for, record_alert, with_alert, with_message_alert
from bot.messages import Message
from kis.market_hours import KST

AT = datetime(2026, 12, 18, 15, 45, tzinfo=KST)

def test_links():
  assert link_for('trade', '✅ [실전] 1차 체결\n삼성전자 (005930) 10주') == '/chart/005930'
  assert link_for('expiry', '⏰ 보유 만기\n· 삼성전자 (005930)\n· SK하이닉스 (000660)') is None   # 종목이 여럿
  assert link_for('candidates', '☀️ 아침 후보 3개') == '/'
  assert link_for('failure', '❌ 삼성전자 (005930) 주문 실패') == '/jobs'

def test_failure_text_is_failure_kind():
  assert alert_row('trade', '⚠️ 체결을 확인하지 못했습니다', AT)['kind'] == 'failure'
  assert alert_row('trade', '🧹 2차 예약 취소 — 005930', AT) == {'created_at': AT, 'kind': 'trade', 'text': '🧹 2차 예약 취소 — 005930', 'link': None}

def test_record_never_raises():
  def broken(row):
    raise RuntimeError('DB 꺼짐')
  record_alert('trade', '글', save=broken, now=lambda: AT)   # 예외 없이 지나간다

def test_with_alert_sends_then_saves():
  saved, sent = [], []
  async def send(text):
    sent.append(text)
  asyncio.run(with_alert(send, 'expiry', save=saved.append)('⏰ 보유 만기\n· 삼성전자 (005930)'))
  assert sent == ['⏰ 보유 만기\n· 삼성전자 (005930)'] and saved[0]['kind'] == 'expiry' and saved[0]['link'] == '/chart/005930'

def test_candidate_messages_save_only_summary():
  saved = []
  async def send(message):
    pass
  sending = with_message_alert(send, 'candidates', save=saved.append)
  asyncio.run(sending(Message('☀️ 아침 후보 1개', [])))
  asyncio.run(sending(Message('삼성전자 …', [[('주문', 'x')]])))
  assert [s['text'] for s in saved] == ['☀️ 아침 후보 1개']
