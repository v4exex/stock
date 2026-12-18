# 실제 수집 없이: 단계 순서와 실패 처리만 확인한다
from collect.run_all import STEPS, Step, run_steps

def test_steps_run_daily_index_investor_executions_news_then_disclosure():
  assert [s.module for s in STEPS] == ['collect.incremental', 'collect.index', 'collect.investor', 'collect.executions', 'collect.news', 'collect.disclosure']

def test_failed_step_does_not_stop_the_next_ones():
  called = []
  def fake(module: str) -> int:
    called.append(module)
    return 1 if module == 'collect.index' else 0
  failed = run_steps(STEPS, fake)
  assert called == [s.module for s in STEPS] and failed == [Step('업종 지수', 'collect.index')]

def test_all_success_returns_empty():
  assert run_steps(STEPS, lambda module: 0) == []
