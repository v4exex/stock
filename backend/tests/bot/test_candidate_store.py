# 기법별 후보 저장: RN 후보 → 줄 변환 · 알림 계산 때 저장 호출 (DB 없음)
from datetime import date, datetime
from decimal import Decimal

from bot.candidate_alert import make_live, make_morning
from bot.candidate_store import rn_rows
from kis.market_hours import KST
from rn.candidate import Candidate
from screening.service import Screened

AT = datetime(2026, 12, 18, 10, 0, tzinfo=KST)
TODAY, YESTERDAY = date(2026, 12, 18), date(2026, 12, 17)

def found(code='005930', name='삼성전자'):
  return {'code': code, 'name': name, 'close': 150000, 'market_cap': 100, 'big_volume_days': 3, 'days_since_touch': 5,
          'candidate': Candidate(200000, 300000, 208000, Decimal('0.04'), False)}

def test_rn_rows_have_note_and_basis():
  rows = rn_rows([found(), found('001570', '금양')], YESTERDAY, 'morning', AT)
  assert [r['stck_shrn_iscd'] for r in rows] == ['005930', '001570'] and rows[0]['strategy'] == 'rn'
  assert rows[0]['note'] == '200,000선 · 매수가 208,000' and rows[0]['as_of'] == YESTERDAY and rows[0]['source'] == 'morning'

def test_alerts_save_full_candidates_even_when_nothing_new_to_send():
  saved = []
  remember = lambda f, as_of, source: saved.append(([x['code'] for x in f], as_of, source))
  make_morning(None, lambda: set(), screen=lambda: Screened(YESTERDAY, [], [found()]), now=lambda: AT, remember=remember)()
  alerted = {'day': TODAY, 'codes': {'005930'}}   # 이미 알린 종목뿐이라 장중 알림은 보낼 것이 없다
  alert = make_live(None, lambda: set(), screen=lambda: Screened(TODAY, [], [found()]), now=lambda: AT, alerted=alerted, remember=remember)()
  assert alert.messages == []
  assert saved == [(['005930'], YESTERDAY, 'morning'), (['005930'], TODAY, 'live')]

def test_save_failure_does_not_stop_the_alert():
  def broken(f, as_of, source):
    raise RuntimeError('DB 꺼짐')
  alert = make_morning(None, lambda: set(), screen=lambda: Screened(YESTERDAY, [], [found()]), now=lambda: AT, remember=broken)()
  assert len(alert.messages) == 2   # 요약 + 종목

def test_now_button_also_saves_latest_candidates():
  import asyncio
  from types import SimpleNamespace
  from bot.app import make_now_handler
  saved, replies = [], []
  async def reply_text(text, reply_markup=None):
    replies.append(text)
  update = SimpleNamespace(effective_message=SimpleNamespace(reply_text=reply_text))
  context = SimpleNamespace(bot_data={})
  handler = make_now_handler(lambda: Screened(TODAY, [], [found()]), None, lambda: set(),
                             remember=lambda f, as_of, source: saved.append(([x['code'] for x in f], as_of, source)))
  asyncio.run(handler(update, context))
  assert saved == [(['005930'], TODAY, 'now')] and len(replies) >= 2
