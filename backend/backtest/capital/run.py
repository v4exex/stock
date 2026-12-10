# 자본 배분 백테스트 (rn기법.md 15-2절). DB 일봉을 읽기만 하고 결과는 저장하지 않는다
# 사용: uv run python -m backtest.capital.run [원금] [--first 2] [--slots 5] [--cap 1.0] [--seeds 6] [--hold 60]
#   --first  1차 금액을 원금의 몇/15로 할지 (기본 2) · --cap 투입 한도 배수 (기본 1.0, 'none'이면 제한 없음)
# 신호는 신호일 전날 기준 유니버스(시총 · 거래대금, 5절)를 통과한 것만 쓴다. 마스터 파일을 내려받는다
import sys
from datetime import date

from sqlalchemy.orm import Session

from backtest.portfolio import build_candidates, series_and_days
from backtest.check_splits import load_rows
from database import engine
from kis.universe import load_candidates
from backtest.capital.sim import Plan, Result, evaluate, trade_book, unit_of
from rn.equity import Drawdown
from rn.portfolio import percentile
from rn.universe_at import apply_universe

DEFAULT_OWN = 30_000_000

def option(name: str, default: str) -> str:
  args = sys.argv
  return args[args.index(name) + 1] if name in args else default

def parse_cap(text: str) -> float | None:
  return None if text == 'none' else float(text)

def years_between(days: list[date]) -> float:
  return (days[-1] - days[0]).days / 365.25

def median_run(results: list[Result]) -> Result:
  # 연 수익이 중앙인 실행 (시드별 결과 중 대표)
  ordered = sorted(results, key=lambda r: r.annual_return)
  return ordered[len(ordered) // 2]

def summary_line(label: str, r: Result) -> str:
  return (f'{label}: 연 {r.annual_return:+.1%} · MDD {r.drawdown.depth:.1%} · 거래 {r.trades}건 · 평균 투입 {r.invested:.2f}배 '
          f'· 한도로 건너뜀 {r.skipped_cap} · 2차 생략 {r.skipped_second} · 최대 융자 {r.max_loan:.2f}배 · 반대매매 {r.liquidations}종목')

def drawdown_line(dd: Drawdown) -> str:
  return f'MDD {dd.depth:.1%} (고점 {dd.peak_date} → 저점 {dd.trough_date})'

def run_all(plan: Plan, candidates, days, series, seeds: int, trade_of=None) -> list[str]:
  trade_of = trade_of or trade_book(plan)
  years = years_between(days)
  def one(priority: str, seed: int = 0) -> Result:
    return evaluate(plan, candidates, days, years, series, trade_of, priority, seed)
  elapsed = one('elapsed')
  randoms = [one('random', s) for s in range(seeds)]
  rets = sorted(r.annual_return for r in randoms)
  return [summary_line('경과일순', elapsed), summary_line(f'무작위 {seeds}회 중앙', median_run(randoms)),
          f'   무작위 연 수익 최저 {rets[0]:+.1%} · 중앙 {percentile(rets, 50):+.1%} · 최고 {rets[-1]:+.1%}',
          '   경과일순 ' + drawdown_line(elapsed.drawdown)]

if __name__ == '__main__':
  numbers = [a for a in sys.argv[1:] if a.isdigit()]
  own = int(numbers[0]) if numbers else DEFAULT_OWN
  slots, first, cap = int(option('--slots', '5')), float(option('--first', '2')), parse_cap(option('--cap', '1.0'))
  plan = Plan(own, unit_of(own, first), slots, cap, hold_days=int(option('--hold', '60')))
  with Session(engine) as session:
    candidates = build_candidates(load_rows(session))
  series, days = series_and_days(candidates)
  candidates = apply_universe(candidates, {s['code']: s['market_cap'] for s in load_candidates()})
  print(f'원금 {own:,}원 · 슬롯 {slots} · 1차 {plan.unit:,}원(원금 {first}/15) · 한도 {cap} · 신호 {len(candidates)}건 · {days[0]} ~ {days[-1]}')
  print('\n'.join(run_all(plan, candidates, days, series, int(option('--seeds', '6')))))
