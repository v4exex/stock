# 매일 수집을 순서대로 부른다 (장 마감 후에 실행). 사용: uv run python -m collect.run_all
# 일봉 → 업종 지수 → 투자자 수급 → 내 계좌 체결 → 뉴스 → 공시. 각 단계는 따로 실행되는 별개 명령이라 한 단계가 실패해도 다음 단계는 계속 돌린다
# 뉴스는 이어 받으면 종목당 호출이 몇 번뿐이라 가볍고, 공시는 종목마다 제공처 두 곳을 받아 가장 오래 걸리므로 맨 뒤에 둔다
import subprocess
import sys
from typing import Callable, NamedTuple

class Step(NamedTuple):
  name: str
  module: str     # uv run python -m 뒤에 오는 모듈

STEPS = (Step('일봉', 'collect.incremental'), Step('업종 지수', 'collect.index'),
         Step('투자자 수급', 'collect.investor'), Step('체결', 'collect.executions'), Step('뉴스', 'collect.news'), Step('공시', 'collect.disclosure'))

def run_module(module: str) -> int:
  # 같은 파이썬으로 모듈을 실행하고 종료 코드를 돌려준다
  return subprocess.run([sys.executable, '-m', module]).returncode

def run_steps(steps: tuple[Step, ...], run: Callable[[str], int] = run_module) -> list[Step]:
  # 모든 단계를 순서대로 돌리고 실패한(종료 코드가 0이 아닌) 단계를 돌려준다
  failed = []
  for step in steps:
    print(f'── {step.name} ({step.module})', flush=True)
    if run(step.module) != 0:
      failed.append(step)
  return failed

if __name__ == '__main__':
  failed = run_steps(STEPS)
  print('끝. 실패: ' + (', '.join(s.name for s in failed) if failed else '없음'))
  sys.exit(1 if failed else 0)
