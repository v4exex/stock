# 한도 조회 재시도: 일시 오류는 다시 시도하고, 계속 실패하면 오류를 올린다
import pytest

from bot.open_positions import with_retry

class Flaky:
  def __init__(self, fail_times):
    self.fail_times, self.calls = fail_times, 0
  def __call__(self):
    self.calls += 1
    if self.calls <= self.fail_times:
      raise RuntimeError('500')
    return 'ok'

def test_retry_recovers_from_a_transient_error():
  fn, waits = Flaky(1), []
  assert with_retry(fn, tries=3, wait=1.0, sleep=waits.append) == 'ok' and fn.calls == 2 and waits == [1.0]

def test_retry_gives_up_after_all_tries_and_raises():
  fn, waits = Flaky(5), []
  with pytest.raises(RuntimeError):
    with_retry(fn, tries=3, wait=1.0, sleep=waits.append)
  assert fn.calls == 3 and waits == [1.0, 1.0]
