# 1차 후보 자동 알림: 하루의 알림은 같은 주문 키, 오래된 일봉 경고, 휴장 · 조회 중 건너뛰기, 실패 알림, 실행 시각 (텔레그램 · 네트워크 없음)
import asyncio
from datetime import date, datetime, timedelta
from decimal import Decimal

from bot.candidate_alert import (FAILED_TEXT, FULL_TEXT, candidate_alert_loop, describe_alert, make_live, make_morning, morning_messages, new_alerted, repeat_at,
                                 send_alert, stale_notes)
from bot.messages import parse_callback
from kis.market_hours import KST
from rn.candidate import Candidate
from screening.service import Screened

TODAY, YESTERDAY = date(2026, 12, 16), date(2026, 12, 15)   # 수요일, 화요일

def at(day: int, hour: int, minute: int = 0) -> datetime:
  return datetime(2026, 12, day, hour, minute, tzinfo=KST)

def found() -> dict:
  return {'code': '005930', 'name': '삼성전자', 'close': 150000, 'market_cap': 10844846, 'big_volume_days': 243,
          'days_since_touch': 12, 'candidate': Candidate(150000, 200000, 156000, Decimal('-0.04'), True)}

def morning(count_held=lambda: set()):
  return make_morning(None, count_held, screen=lambda: Screened(YESTERDAY, [], [found()]), now=lambda: at(16, 8, 40))

def live():
  return make_live(None, lambda: set(), screen=lambda: Screened(TODAY, [], [found()]))

def run_alert(compute, bot_data=None):
  sent, bot_data = [], {} if bot_data is None else bot_data
  async def send(message):
    sent.append(message)
  asyncio.run(send_alert(bot_data, send, compute))
  return sent, bot_data

def test_morning_and_live_alerts_share_the_same_order_key():
  # 08:40 알림으로 주문한 종목을 10시 알림에서 또 주문하지 못한다
  keys = [parse_callback(run_alert(c)[0][1].buttons[0][0].data) for c in (morning(), live())]
  assert keys == [('order', '005930', TODAY)] * 2

def test_morning_shows_real_data_date_and_button_finds_the_alert():
  sent, bot_data = run_alert(morning())
  assert '2026-12-15 마감 기준' in sent[0].text and '⚠️' not in sent[0].text
  assert ('005930', TODAY) in bot_data['sent'] and bot_data['busy'] is False

def test_morning_drops_order_button_when_full():
  sent, _ = run_alert(morning(lambda: {'1', '2', '3'}))
  assert FULL_TEXT in sent[0].text and [b.text for b in sent[1].buttons[0]] == ['✏️ 가격 바꾸기']

def test_stale_notes_only_when_older_than_previous_weekday():
  assert stale_notes(YESTERDAY, TODAY) == []
  assert stale_notes(date(2026, 12, 18), date(2026, 12, 21)) == []   # 금요일 일봉으로 월요일 아침
  assert '2026-12-09' in stale_notes(date(2026, 12, 9), TODAY)[0]
  assert '2026-12-09' in morning_messages(Screened(date(2026, 12, 9), [], []), TODAY)[0].text

def test_live_is_silent_on_holiday_and_skips_while_busy():
  assert run_alert(make_live(None, lambda: set(), screen=lambda: None))[0] == []
  sent, bot_data = run_alert(live(), {'busy': True})
  assert sent == [] and bot_data['busy'] is True   # 남의 잠금은 풀지 않는다

def test_failure_is_reported_and_lock_released():
  def broken():
    raise RuntimeError('조회 오류')
  sent, bot_data = run_alert(broken)
  assert [m.text for m in sent] == [FAILED_TEXT] and bot_data['busy'] is False

def test_repeat_at_does_not_run_twice_when_sleep_wakes_early():
  clock, ran = [at(18, 8)], []   # 금요일
  async def sleep(seconds):
    if len(ran) == 2:
      raise asyncio.CancelledError
    clock[0] += timedelta(seconds=seconds - 0.01)   # 0.01초 일찍 깬다
  async def job():
    ran.append(clock[0].date())
  try:
    asyncio.run(repeat_at(job, at(18, 8, 40).time(), lambda: clock[0], sleep))
  except asyncio.CancelledError:
    pass
  assert ran == [date(2026, 12, 18), date(2026, 12, 21)]   # 주말은 건너뛴다

def test_loop_waits_for_four_times_a_day():
  waits = []
  async def sleep(seconds):
    waits.append(seconds / 60)
    if len(waits) == 4:
      raise asyncio.CancelledError
    await asyncio.Event().wait()
  async def run():
    await candidate_alert_loop({}, None, None, None, now=lambda: at(16, 8), sleep=sleep)
  try:
    asyncio.run(run())
  except asyncio.CancelledError:
    pass
  assert waits == [40, 120, 240, 360]   # 08:40 · 10 · 12 · 14시


def test_describe_alert_for_job_log():
  from bot.candidate_alert import NO_DATA_TEXT, Alert, describe_alert
  from bot.messages import Message
  ok = Alert(None, [Message('☀️ 12-17 아침 후보 (12-16 마감 기준)\n후보 3개 (수급 필터로 1개 제외)', [])])
  stale = Alert(None, [Message('☀️ 아침 후보\n후보 2개\n⚠️ 일봉이 12-12까지만 있습니다', [])])
  assert describe_alert(ok) == (True, '후보 3개 (수급 필터로 1개 제외)')
  assert describe_alert(stale) == (False, '⚠️ 일봉이 12-12까지만 있습니다')
  assert describe_alert(None) == (True, NO_DATA_TEXT)

def other() -> dict:
  return {**found(), 'code': '000660', 'name': 'SK하이닉스'}

def test_live_sends_only_new_candidates_after_morning():
  alerted = new_alerted()
  now = lambda: at(16, 10)
  morning_alert = make_morning(None, lambda: set(), screen=lambda: Screened(YESTERDAY, [], [found()]), now=lambda: at(16, 8, 40), alerted=alerted)
  same = make_live(None, lambda: set(), screen=lambda: Screened(TODAY, [], [found()]), now=now, alerted=alerted)
  more = make_live(None, lambda: set(), screen=lambda: Screened(TODAY, [], [found(), other()]), now=now, alerted=alerted)
  assert len(run_alert(morning_alert)[0]) == 2   # 요약 + 삼성전자
  sent, bot_data = run_alert(same)
  assert sent == [] and describe_alert(same()) == (True, '새 후보 없음')
  assert ('005930', TODAY) in bot_data['sent']   # 버튼용 기억은 전체 결과로 남는다
  sent, _ = run_alert(more)
  assert len(sent) == 2 and 'SK하이닉스' in sent[1].text and '새 후보만' in sent[0].text
  assert run_alert(more)[0] == []   # 12시: SK하이닉스도 이미 알렸다

def test_alerted_resets_next_day():
  alerted = new_alerted()
  live_on = lambda day: make_live(None, lambda: set(), screen=lambda: Screened(TODAY, [], [found()]), now=lambda: at(day, 10), alerted=alerted)
  assert len(run_alert(live_on(16))[0]) == 2
  assert run_alert(live_on(16))[0] == []
  assert len(run_alert(live_on(17))[0]) == 2
