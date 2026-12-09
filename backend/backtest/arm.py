# ARM_MAX_DAYS(대기 유효기간, 6절) 비교 (읽기만 함). 사용: uv run python -m backtest.arm [시드 수]
# 1) 경과일(상단 마지막 터치 → 체결) 구간별 독립 신호 성적  2) ARM_MAX_DAYS별 포트폴리오 결과 (보유 60일 · 5종목)
import sys

from sqlalchemy.orm import Session

from backtest.portfolio import build_candidates, series_and_days
from backtest.check_splits import load_rows
from database import engine
from kis.universe import load_candidates
from rn.experiments import Config, evaluate, evaluation_line
from rn.portfolio import Accepted
from rn.position import scenario_end, simulate_scenario
from rn.stats import stats_lines, trade_stats
from rn.universe_at import apply_universe

CAPITAL = 9_000_000
UNIT = CAPITAL // 15                       # 5종목: 원금 ÷ (5 × 3)
BUCKETS = ((0, 30, '30일 이내'), (31, 60, '31~60일'), (61, 120, '61~120일'), (121, 250, '121~250일'), (251, 10_000, '251일 초과'))
LIMITS = (60, 120, 250, None)
HOLD = 60

def elapsed_days(c) -> int:
  return (c.entry.date - c.entry.armed_since).days

def bucket_accepted(candidates, mode: str, low: int, high: int) -> tuple[Accepted, ...]:
  # 경과일이 low~high인 신호를 슬롯 제한 없이 따로 시뮬레이션
  out = []
  for c in candidates:
    if c.entry.armed_since is not None and low <= elapsed_days(c) <= high:
      trades = simulate_scenario(c.entry, c.rows, mode, HOLD, unit=UNIT)
      out.append(Accepted(c.code, trades, scenario_end(trades), c.tier))
  return tuple(out)

if __name__ == '__main__':
  seeds = range(int(sys.argv[1]) if len(sys.argv) > 1 else 15)
  with Session(engine) as session:
    data = load_rows(session)
  caps = {s['code']: s['market_cap'] for s in load_candidates()}
  base_all = build_candidates(data)
  series, days = series_and_days(base_all)
  base = apply_universe(base_all, caps)
  print(f'제한 없음 신호(유니버스 필터 후) {len(base)}건\n── 경과일 구간별 독립 신호 성적 (가정 A, 보유 {HOLD}일) ──')
  for low, high, label in BUCKETS:
    print('\n'.join(stats_lines(label, trade_stats(bucket_accepted(base, 'A', low, high)))), flush=True)
  print(f'\n── ARM_MAX_DAYS별 포트폴리오 (보유 {HOLD}일 · 5종목, 무작위 {len(seeds)}회) ──')
  for limit in LIMITS:
    cands = base if limit is None else apply_universe(build_candidates(data, limit), caps)
    for mode in 'AC':
      cfg = Config(mode=mode, max_positions=5, hold_days=HOLD)
      print(evaluation_line(f'{"제한 없음" if limit is None else f"{limit}일"} · 가정 {mode} (신호 {len(cands)}건)', evaluate(cands, series, days, cfg, seeds)), flush=True)
