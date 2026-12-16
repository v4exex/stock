# 마감 뒤 하루 한 번 도는 반복 작업: 다음 실행 시각 계산, 켤 때 따라잡기, 오류가 나도 계속
import asyncio
from datetime import datetime, time

from bot.fill_watch import RUN_AT, fill_check_loop, in_order, next_run
from kis.market_hours import KST

def at(day: int, hour: int, minute: int = 0) -> datetime:
  return datetime(2026, 12, day, hour, minute, tzinfo=KST)   # 2026-12-15는 화요일

def test_next_run_is_today_before_the_time_and_tomorrow_after():
  assert next_run(at(15, 10)) == at(15, 15, 45)
  assert next_run(at(15, 16)) == at(16, 15, 45)

def test_next_run_skips_weekend():
  assert next_run(at(18, 16)) == at(21, 15, 45)   # 금요일 마감 뒤 → 월요일
  assert next_run(at(19, 10)) == at(21, 15, 45)   # 토요일

def run_loop(clock, check, second=None):
  sent = []
  async def send(text):
    sent.append(text)
  async def sleep(seconds):
    raise asyncio.CancelledError   # 첫 대기에서 멈춘다
  try:
    asyncio.run(fill_check_loop(send, check, now=lambda: clock, sleep=sleep, second_check=second))
  except asyncio.CancelledError:
    pass
  return sent

def test_catch_up_on_start_excludes_today_before_close_and_includes_after():
  calls = []
  check = lambda include_today: calls.append(include_today)
  run_loop(at(15, 10), check)
  run_loop(at(15, 16), check)
  assert calls == [False, True]

def test_second_orders_run_after_fill_check_on_start():
  assert run_loop(at(15, 17), lambda today: '체결', lambda today: '2차 예약') == ['체결', '2차 예약']

def test_in_order_joins_texts_and_is_none_when_nothing_to_say():
  assert in_order(lambda t: '취소', lambda t: None, lambda t: '예약')(True) == '취소\n\n예약'
  assert in_order(lambda t: None)(True) is None

def test_sends_text_and_survives_check_error():
  assert run_loop(at(15, 10), lambda include_today: '체결 알림') == ['체결 알림']
  def broken(include_today):
    raise RuntimeError('조회 오류')
  assert run_loop(at(15, 10), broken) == []
