# 보유일 60일 vs 90일 비교의 원인 분석 (읽기만 함). 사용: uv run python -m backtest.backtest/analyze_hold
# (a) 슬롯 제한 없이 모든 신호를 독립적으로 보면 거래 한 건의 질이 어떤가
# (b) 3종목 포트폴리오에서는 거래 수 · 슬롯 활용률이 어떤가 (회전율 효과)
from sqlalchemy.orm import Session

from backtest.portfolio import build_candidates, series_and_days
from backtest.check_splits import load_rows
from database import engine
from kis.universe import load_candidates
from rn.portfolio import Accepted, run_portfolio, summarize
from rn.position import scenario_end, simulate_scenario
from rn.stats import second_split_lines, slot_utilization, stats_lines, trade_stats
from rn.universe_at import apply_universe

CAPITAL = 9_000_000
UNIT = CAPITAL // 9

def independent(candidates, mode: str, hold_days: int) -> tuple[Accepted, ...]:
  # 슬롯 · 한도 없이 모든 신호를 따로 시뮬레이션 (거래의 질만 본다)
  out = []
  for c in candidates:
    trades = simulate_scenario(c.entry, c.rows, mode, hold_days, unit=UNIT)
    out.append(Accepted(c.code, trades, scenario_end(trades), c.tier))
  return tuple(out)

if __name__ == '__main__':
  with Session(engine) as session:
    all_candidates = build_candidates(load_rows(session))
  _, days = series_and_days(all_candidates)
  candidates = apply_universe(all_candidates, {s['code']: s['market_cap'] for s in load_candidates()})
  for mode in 'AB':
    for hold in (90, 60):
      print(f'\n══ 가정 {mode} · 보유 {hold}일 ══')
      ind = independent(candidates, mode, hold)
      print('\n'.join(stats_lines('(a) 독립 신호 전체', trade_stats(ind)) + second_split_lines(ind)))
      result = run_portfolio(candidates, CAPITAL, 3, 'drop', mode, hold)
      s = summarize(result, CAPITAL)
      util = slot_utilization(result.accepted, days[0], days[-1], 3)
      print('\n'.join(stats_lines('(b) 3종목 포트폴리오(하락률순)', trade_stats(result.accepted)) + second_split_lines(result.accepted)))
      print(f'   슬롯 활용률 {util:.0%} · 원금 대비 {s.return_on_capital:+.1%}', flush=True)
