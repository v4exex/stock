# 작업 실행 기록(bot.job_log): 성공 · 실패 판단, 요약, 감싸기. DB 없이 저장 함수를 바꿔 끼운다
from datetime import datetime, timedelta

import pytest

from bot.job_log import is_failure, recorded, run_row, summary_of
from kis.market_hours import KST

T0 = datetime(2026, 12, 17, 15, 45, tzinfo=KST)

def clock():
  ticks = iter([T0, T0 + timedelta(seconds=3)])
  return lambda: next(ticks)

def test_failure_marks_and_summary():
  assert is_failure('⚠️ [실전] 1차 체결을 확인하지 못했습니다') and is_failure('  ❌ 수집 실패')
  assert not is_failure('✅ [실전] 1차 체결') and not is_failure(None) and not is_failure('')
  assert summary_of('✅ [실전] 1차 체결\n한진칼 3주') == '✅ [실전] 1차 체결' and summary_of(None) is None

def test_recorded_saves_one_row_with_result():
  rows = []
  check = recorded('fill_check', lambda include_today: '✅ [실전] 1차 체결\n한진칼', save=rows.append, now=clock())
  assert check(True).startswith('✅')
  assert rows == [{'job': 'fill_check', 'started_at': T0, 'finished_at': T0 + timedelta(seconds=3), 'ok': True, 'summary': '✅ [실전] 1차 체결'}]

def test_warning_text_is_a_failure_and_nothing_to_say_is_success():
  rows = []
  recorded('second_orders', lambda: '⚠️ 2차 예약을 확인하지 못했습니다', save=rows.append, now=clock())()
  recorded('second_orders', lambda: None, save=rows.append, now=clock())()
  assert [(r['ok'], r['summary']) for r in rows] == [(False, '⚠️ 2차 예약을 확인하지 못했습니다'), (True, None)]

def test_exception_is_recorded_then_raised():
  rows = []
  def broken():
    raise RuntimeError('한투 끊김')
  with pytest.raises(RuntimeError):
    recorded('fill_check', broken, save=rows.append, now=clock())()
  assert rows[0]['ok'] is False and rows[0]['summary'] == '오류: 한투 끊김'

def test_only_when_skips_quiet_runs():
  # 1분마다 도는 작업은 알릴 글이 있을 때만 남긴다
  rows = []
  quiet = recorded('auto_cancel', lambda: None, save=rows.append, now=clock(), only_when=bool)
  quiet()
  assert rows == []

def test_save_failure_does_not_break_the_job():
  def bad_save(row):
    raise RuntimeError('DB 끊김')
  assert recorded('fill_check', lambda: '✅ 끝', save=bad_save, now=clock())() == '✅ 끝'

def test_unknown_job_name_is_rejected():
  with pytest.raises(ValueError):
    run_row('없는작업', T0, T0, True, None)

def test_describe_turns_any_result_into_a_row():
  rows = []
  recorded('morning_candidates', lambda: {'found': 3}, save=rows.append, now=clock(),
           describe=lambda result: (True, f"후보 {result['found']}개"))()
  assert (rows[0]['ok'], rows[0]['summary']) == (True, '후보 3개')
