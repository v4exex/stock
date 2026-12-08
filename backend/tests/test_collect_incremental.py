# DB · 네트워크 없이: 받을 종목과 범위 계산만 확인한다
from datetime import date

from collect_incremental import plan, run_incremental

def test_plan_refetches_from_last_stored_day():
  last = {'A': date(2026, 12, 4), 'B': date(2026, 12, 8)}
  assert plan(last, date(2026, 12, 8)) == {'A': date(2026, 12, 4), 'B': date(2026, 12, 8)}  # 같은 날도 다시 받아 확정 값으로 덮는다

def test_plan_skips_stock_whose_last_day_is_after_cutoff():
  last = {'A': date(2026, 12, 4), 'B': date(2026, 12, 8)}  # B는 장중 반쪽 봉
  assert plan(last, date(2026, 12, 7)) == {'A': date(2026, 12, 4)}

def test_run_incremental_passes_start_and_cutoff_and_collects_failures():
  calls = []
  def collect_one(code, start, end):
    calls.append((code, start, end))
    if code == 'B':
      raise RuntimeError('x')
    return 1
  failed = run_incremental({'A': date(2026, 12, 4), 'B': date(2026, 12, 7)}, date(2026, 12, 8), collect_one)
  assert calls == [('A', date(2026, 12, 4), date(2026, 12, 8)), ('B', date(2026, 12, 7), date(2026, 12, 8))]
  assert failed == ['B']
