# 한투 전략 예제 9종과 RN을 같은 조건에서 비교하는 백테스트 (rn기법.md 15-4절). DB 일봉을 읽기만 하고 결과는 저장하지 않는다
# 사용: PYTHONIOENCODING=utf-8 uv run python -m backtest.kis_strategies.run [원금] [--start 2020-01-15] [--first 2] [--slots 5] [--cap 1.0] [--seeds 6] [--hold 60]
# 같은 데이터 · 유니버스 · 비용 · 슬롯 · 투입 한도 · 만기 60일을 쓴다. 비교 전략은 단일 매수(--first/15 금액), RN은 1 · 2차 분할매수다
# 같은 날 신호가 슬롯보다 많으면 무작위로 고른다(시드별 중앙 · 최저 ~ 최고). RN은 경과일순도 함께 보여 준다
import sys
from datetime import date

from sqlalchemy.orm import Session

from backtest.capital.run import DEFAULT_OWN, median_run, option, parse_cap, years_between
from backtest.capital.sim import Plan, Result, evaluate, trade_book as rn_trade_book, unit_of
from backtest.check_splits import load_rows
from backtest.kis_strategies.candidates import prepare, trade_book
from backtest.kis_strategies.strategies import SPECS
from backtest.portfolio import build_candidates
from database import engine
from kis.universe import load_candidates
from rn.equity import close_series
from rn.universe_at import apply_universe
from screening.screener import _usable_rows

def row_text(label: str, signals: int, results: list[Result], first: Result | None = None) -> str:
  rets = sorted(r.annual_return for r in results)
  mid = median_run(results)
  text = (f'{label:<16} 신호 {signals:>7,} · 연 {mid.annual_return:+6.1%} (최저 {rets[0]:+.1%} ~ 최고 {rets[-1]:+.1%}) '
          f'· MDD {mid.drawdown.depth:6.1%} · 거래 {mid.trades:>5} · 평균 투입 {mid.invested:.2f}배')
  return text + (f'\n{"":<16} 경과일순 연 {first.annual_return:+.1%} · MDD {first.drawdown.depth:.1%} · 거래 {first.trades}' if first else '')

def after(candidates, start: date | None):
  return candidates if start is None else [c for c in candidates if c.entry.date >= start]

def main() -> None:
  numbers = [a for a in sys.argv[1:] if a.isdigit()]
  own = int(numbers[0]) if numbers else DEFAULT_OWN
  slots, first, cap = int(option('--slots', '5')), float(option('--first', '2')), parse_cap(option('--cap', '1.0'))
  seeds, start = int(option('--seeds', '6')), option('--start', '')
  start = date.fromisoformat(start) if start else None
  plan = Plan(own, unit_of(own, first), slots, cap, hold_days=int(option('--hold', '60')))
  with Session(engine) as session:
    data = load_rows(session)
  usable = {code: _usable_rows(rows)[0] for code, rows in data.items()}
  caps = {s['code']: s['market_cap'] for s in load_candidates()}
  series = {code: close_series(rows) for code, rows in usable.items() if rows}
  days = sorted({d for s in series.values() for d in s.dates if start is None or d >= start})
  years = years_between(days)
  print(f'원금 {own:,}원 · 슬롯 {slots} · 종목당 {plan.unit:,}원(원금 {first}/15) · 한도 {cap} · 만기 {plan.hold_days}일 · {days[0]} ~ {days[-1]}')

  def run(candidates, trade_of, priority: str, seed: int = 0) -> Result:
    return evaluate(plan, candidates, days, years, series, trade_of, priority, seed)

  rn = after(apply_universe(build_candidates(data), caps), start)
  rn_book = rn_trade_book(plan)
  print(row_text('RN (분할매수)', len(rn), [run(rn, rn_book, 'random', s) for s in range(seeds)], run(rn, rn_book, 'elapsed')), flush=True)
  for spec in SPECS:
    prepared = prepare(spec, usable, caps)
    cands = after(prepared.candidates, start)
    book = trade_book(spec, plan, prepared)
    print(row_text(spec.name, len(cands), [run(cands, book, 'random', s) for s in range(seeds)]), flush=True)

if __name__ == '__main__':
  main()
