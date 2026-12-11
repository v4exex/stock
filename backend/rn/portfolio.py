# 포트폴리오 시뮬레이션 (rn기법.md 9절, 백테스트용). 순수 함수
# 신호 하나(1 · 2차 합쳐 원금의 3/9를 예약)가 끝날 때까지 슬롯 하나를 차지한다. 슬롯이 N개라 현금 부족은 생기지 않고, 어떤 신호를 받느냐만 남는다
# 근사: 주수는 분수로 계산한다(1차로 1주도 못 사는 종목만 건너뛴다). 손익 요약은 기본으로 수수료 · 세금(rn_config의 임시 비용률)을 뺀다
from collections import Counter
from datetime import date
from decimal import Decimal
from random import Random
from typing import Callable, NamedTuple

from rn.config import BUY_COST_RATE, HOLD_DAYS_DEFAULT, MAX_POSITIONS, SELL_COST_RATE, SECOND_BUY_MULTIPLIER, TAKE_PROFIT_STEPS
from rn.fill import Entry
from rn.position import Trade, scenario_end, scenario_pnl, simulate_scenario

class Candidate(NamedTuple):
  code: str
  entry: Entry
  day_row: dict        # 체결일 일봉 (우선순위 계산용)
  rows: list[dict]     # 그 종목의 쓸 수 있는 전체 일봉 (날짜순)
  tier: str | None = None   # 유니버스 필터를 거친 경우 'large' · 'mid'

class Accepted(NamedTuple):
  code: str
  trades: tuple[Trade, ...]
  end: date | None     # 마지막 청산일. None이면 데이터 끝까지 열려 있다
  tier: str | None = None   # 후보의 tier (대형 · 중소형 구분 집계용)

class PortfolioResult(NamedTuple):
  accepted: tuple[Accepted, ...]
  rejected: Counter    # 사유별 건수: '보유 중' · '한도' · '1주 미만'

def unit_for(capital: int, max_positions: int) -> int:
  # 1차 금액 = 원금 ÷ (종목 수 × (1 + 2차 배수)). 정수 나눗셈 (rn_order_plan과 같은 이유)
  return capital // (max_positions * (1 + SECOND_BUY_MULTIPLIER))

def _change_ratio(row: dict) -> float:
  # 체결일의 전일 대비 등락률 (기준가 대비). 더 많이 떨어진 쪽이 작다
  base = row['stck_clpr'] - (row['prdy_vrss'] or 0)
  return (row['prdy_vrss'] or 0) / base if base else 0.0

def _elapsed_days(c: Candidate) -> int:
  # 상단 마지막 터치 → 체결일 경과일 (모르면 가장 뒤로 보낸다)
  since = c.entry.armed_since
  return (c.entry.date - since).days if since is not None else 10 ** 9

# 같은 날 신호가 한도보다 많을 때 정렬 키 (작은 쪽이 먼저). 과거 시가총액이 없어 시총순은 하지 않는다
PRIORITIES: dict[str, Callable[[Candidate], object]] = {
  'value': lambda c: -c.day_row['acml_tr_pbmn'],   # 거래대금이 큰 순
  'drop': lambda c: _change_ratio(c.day_row),      # 많이 떨어진 순
  'code': lambda c: c.code,                        # 기준선: 종목코드순 (임의 순서와 같다)
  'elapsed': _elapsed_days,                        # 상단 마지막 터치 후 경과일이 짧은 순
}

def _active(accepted: list[Accepted], day: date) -> list[Accepted]:
  # 끝나는 날(시가 청산 · 장중 익절)에는 아직 슬롯을 쓴다고 본다 (보수적)
  return [a for a in accepted if a.end is None or a.end >= day]

def _reject_reason(cand: Candidate, active: list[Accepted], max_positions: int, unit: int) -> str | None:
  if any(a.code == cand.code for a in active):
    return '보유 중'
  if len(active) >= max_positions:
    return '한도'
  if unit < cand.entry.price:
    return '1주 미만'
  return None

def sort_key(priority: str | Callable[[Candidate], object], seed: int) -> Callable[[Candidate], tuple]:
  # 날짜순, 같은 날은 우선순위순. 'random'은 시드로 같은 날 순서를 섞는다 (같은 시드면 같은 결과). 함수를 주면 그 값이 작은 쪽이 먼저
  if callable(priority):
    return lambda c: (c.entry.date, priority(c))
  if priority == 'random':
    rng = Random(seed)
    return lambda c: (c.entry.date, rng.random())
  return lambda c: (c.entry.date, PRIORITIES[priority](c))

def run_portfolio(candidates: list[Candidate], capital: int, max_positions: int = MAX_POSITIONS, priority: str | Callable[[Candidate], object] = 'value',
                  mode: str = 'B', hold_days: int = HOLD_DAYS_DEFAULT, steps: tuple[Decimal, ...] = TAKE_PROFIT_STEPS,
                  seed: int = 0) -> PortfolioResult:
  # 날짜순(같은 날은 우선순위순)으로 신호를 보며 슬롯이 비어 있으면 받는다
  unit = unit_for(capital, max_positions)
  ordered = sorted(candidates, key=sort_key(priority, seed))
  accepted: list[Accepted] = []
  rejected: Counter = Counter()
  for cand in ordered:
    reason = _reject_reason(cand, _active(accepted, cand.entry.date), max_positions, unit)
    if reason:
      rejected[reason] += 1
      continue
    trades = simulate_scenario(cand.entry, cand.rows, mode, hold_days, steps, unit)
    accepted.append(Accepted(cand.code, trades, scenario_end(trades), cand.tier))
  return PortfolioResult(tuple(accepted), rejected)

class Summary(NamedTuple):
  count: int
  closed: int
  open: int
  wins: int
  pnl: float            # 청산된 거래의 손익 합 (원)
  return_on_capital: float

def random_baseline(candidates: list[Candidate], capital: int, max_positions: int, mode: str, seeds: range, **kw) -> list[float]:
  # 같은 날 신호를 무작위로 골랐을 때의 원금 대비 수익률을 시드마다 구한다. 우선순위 기준의 효과를 가리는 기준선
  return sorted(summarize(run_portfolio(candidates, capital, max_positions, 'random', mode, seed=s, **kw), capital).return_on_capital
                for s in seeds)

def percentile(sorted_values: list[float], pct: float) -> float:
  # 정렬된 값에서 가까운 순위의 값 (보간 없음)
  return sorted_values[min(len(sorted_values) - 1, int(pct / 100 * len(sorted_values)))]

def rank_pct(sorted_values: list[float], value: float) -> float:
  # value가 분포에서 아래로 몇 %에 해당하는가 (0~100)
  return 100 * sum(1 for v in sorted_values if v < value) / len(sorted_values)

def summarize(result: PortfolioResult, capital: int, buy_cost: float = float(BUY_COST_RATE), sell_cost: float = float(SELL_COST_RATE)) -> Summary:
  # 기본은 수수료 · 세금을 뺀 손익. 비용 전 손익은 buy_cost=0, sell_cost=0으로 본다
  pnls = [scenario_pnl(a.trades, buy_cost, sell_cost) for a in result.accepted]
  closed = [p for p in pnls if p is not None]
  total = sum(closed)
  return Summary(len(pnls), len(closed), len(pnls) - len(closed), sum(1 for p in closed if p > 0), total, total / capital)
