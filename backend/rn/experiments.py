# 백테스트 조건 비교 (rn기법.md 9절의 선택 실험). 순수 함수
# 같은 신호를 무작위 선택(시드 여러 번)으로 돌려, 조건마다 수익률 · MDD의 분포를 낸다
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from statistics import median
from typing import NamedTuple

from rn.config import BUY_COST_RATE, HOLD_DAYS_DEFAULT, MAX_POSITIONS, SELL_COST_RATE, TAKE_PROFIT_STEPS
from rn.equity import Series, equity_curve, max_drawdown
from rn.portfolio import Candidate, PortfolioResult, percentile, run_portfolio, summarize
from rn.position import scenario_pnl

BUY, SELL = float(BUY_COST_RATE), float(SELL_COST_RATE)

class Config(NamedTuple):
  mode: str = 'B'
  max_positions: int = MAX_POSITIONS
  hold_days: int = HOLD_DAYS_DEFAULT
  steps: tuple[Decimal, ...] = TAKE_PROFIT_STEPS
  capital: int = 9_000_000

class SeedRun(NamedTuple):
  ret: float
  mdd: float
  trades: int
  yearly: dict[int, float]   # 청산한 해별 손익 ÷ 원금

class Evaluation(NamedTuple):
  runs: int
  ret: tuple[float, float, float]    # 수익률 5% · 중앙값 · 95%
  mdd: tuple[float, float]           # MDD 중앙값 · 최악 5%
  trades: float                      # 거래 수 중앙값
  yearly: dict[int, float]           # 해별 수익률 중앙값

def result_drawdown(result: PortfolioResult, series: dict[str, Series], days: list[date], capital: int):
  # 평가손익 기준 최대 낙폭 (수수료 · 세금 반영)
  positions = [(a.trades, series[a.code]) for a in result.accepted]
  return max_drawdown(days, equity_curve(positions, days, capital, BUY, SELL))

def yearly_returns(result: PortfolioResult, capital: int) -> dict[int, float]:
  # 청산한 해별 손익(비용 반영) ÷ 원금. 청산되지 않은 거래는 뺀다
  by_year: Counter = Counter()
  for a in result.accepted:
    pnl = scenario_pnl(a.trades, BUY, SELL)
    if pnl is not None:
      by_year[a.end.year] += pnl
  return {y: v / capital for y, v in sorted(by_year.items())}

def run_seed(candidates: list[Candidate], series: dict[str, Series], days: list[date], cfg: Config, seed: int) -> SeedRun:
  result = run_portfolio(candidates, cfg.capital, cfg.max_positions, 'random', cfg.mode, cfg.hold_days, cfg.steps, seed)
  return SeedRun(summarize(result, cfg.capital).return_on_capital, result_drawdown(result, series, days, cfg.capital).depth,
                 len(result.accepted), yearly_returns(result, cfg.capital))

def _yearly_median(runs: list[SeedRun]) -> dict[int, float]:
  by_year = defaultdict(list)
  for r in runs:
    for y, v in r.yearly.items():
      by_year[y].append(v)
  # 거래가 없던 시드는 그 해 0으로 본다
  return {y: median(v + [0.0] * (len(runs) - len(v))) for y, v in sorted(by_year.items())}

def evaluate(candidates: list[Candidate], series: dict[str, Series], days: list[date], cfg: Config, seeds: range) -> Evaluation:
  runs = [run_seed(candidates, series, days, cfg, s) for s in seeds]
  rets, depths = sorted(r.ret for r in runs), sorted(r.mdd for r in runs)
  return Evaluation(len(runs), (percentile(rets, 5), percentile(rets, 50), percentile(rets, 95)),
                    (percentile(depths, 50), percentile(depths, 5)), median(r.trades for r in runs), _yearly_median(runs))

def split_by_date(candidates: list[Candidate], cut: date) -> tuple[list[Candidate], list[Candidate]]:
  # 신호 체결일이 cut 전 / 이후로 나눈다 (앞뒤 구간에서 같은 경향인지 보려고)
  return [c for c in candidates if c.entry.date < cut], [c for c in candidates if c.entry.date >= cut]

def evaluation_line(label: str, e: Evaluation) -> str:
  return (f'{label}: 수익률 {e.ret[1]:+.0%} (5~95% {e.ret[0]:+.0%}~{e.ret[2]:+.0%}) · '
          f'MDD {e.mdd[0]:.0%} (최악5% {e.mdd[1]:.0%}) · 거래 {e.trades:.0f}건')

def yearly_line(label: str, e: Evaluation) -> str:
  return f'{label}: ' + ' · '.join(f'{y} {v:+.0%}' for y, v in e.yearly.items())
