# DB 일봉으로 포트폴리오 백테스트를 돌려 요약을 출력한다 (읽기만 함). 결과는 DB에 저장하지 않는다
# 사용: uv run python backtest_portfolio.py [원금]   (원금 기본 9,000,000원)
import sys

from sqlalchemy.orm import Session

from check_splits import load_rows
from count_signals import signals_of
from database import engine
from rn_fill import entries_from_signals
from rn_config import BUY_COST_RATE, SELL_COST_RATE
from rn_equity import Series, close_series, equity_curve, max_drawdown
from rn_portfolio import PRIORITIES, Candidate, percentile, random_baseline, rank_pct, run_portfolio, summarize
from rn_stats import stats_lines, trade_stats
from screener import _usable_rows

DEFAULT_CAPITAL = 9_000_000

def build_candidates(data: dict[str, list[dict]]) -> list[Candidate]:
  # 종목마다 쓸 수 있는 일봉으로 신호 → 체결 기록을 만들고, 체결일 일봉과 함께 묶는다
  candidates = []
  for code, rows in data.items():
    usable, _ = _usable_rows(rows)
    by_date = {r['stck_bsop_date']: r for r in usable}
    candidates += [Candidate(code, e, by_date[e.date], usable) for e in entries_from_signals(signals_of(rows), usable)]
  return candidates

def summary_line(label: str, result, capital: int) -> str:
  s = summarize(result, capital)
  win_rate = s.wins / s.closed if s.closed else 0
  return (f'{label}: 거래 {s.count}건(청산 {s.closed} · 미청산 {s.open}) 승률 {win_rate:.1%} '
          f'손익 {s.pnl:+,.0f}원 (원금 대비 {s.return_on_capital:+.1%}) 제외 {dict(result.rejected)}')

def baseline_lines(candidates: list[Candidate], capital: int, mode: str, seeds: range = range(200)) -> list[str]:
  # 무작위 선택 분포(원금 대비 수익률)와 거래대금순 · 하락률순이 그 분포의 어디에 있는지
  dist = random_baseline(candidates, capital, 3, mode, seeds)
  lines = [f'가정 {mode} 무작위 {len(seeds)}회: 5% {percentile(dist, 5):+.1%} · 중앙값 {percentile(dist, 50):+.1%} · 95% {percentile(dist, 95):+.1%}']
  for priority in ('value', 'drop'):
    ret = summarize(run_portfolio(candidates, capital, 3, priority, mode), capital).return_on_capital
    lines.append(f'   {priority}: {ret:+.1%} → 무작위보다 나은 비율 {rank_pct(dist, ret):.0f}%')
  return lines

def series_and_days(candidates: list[Candidate]) -> tuple[dict[str, Series], list]:
  # 종목별 종가 시계열과 전체 거래일 목록(평가금액 곡선의 날짜축)
  series = {c.code: close_series(c.rows) for c in candidates}
  return series, sorted({d for s in series.values() for d in s.dates})

def drawdown_of(result, series, days, capital: int):
  # 평가손익 기준 최대 낙폭 (수수료 · 세금 반영)
  positions = [(a.trades, series[a.code]) for a in result.accepted]
  curve = equity_curve(positions, days, capital, float(BUY_COST_RATE), float(SELL_COST_RATE))
  return max_drawdown(days, curve)

def report_lines(candidates, series, days, capital: int, mode: str, priority: str = 'drop', seeds: range = range(30)) -> list[str]:
  # 한 가정의 정식 집계 + MDD, 그리고 무작위로 골랐을 때의 MDD 분포
  result = run_portfolio(candidates, capital, 3, priority, mode)
  dd = drawdown_of(result, series, days, capital)
  lines = stats_lines(f'가정 {mode} · {priority}순', trade_stats(result.accepted))
  lines.append(f'   MDD {dd.depth:.1%} (고점 {dd.peak_date} → 저점 {dd.trough_date})')
  depths = sorted(drawdown_of(run_portfolio(candidates, capital, 3, 'random', mode, seed=s), series, days, capital).depth for s in seeds)
  lines.append(f'   무작위 {len(seeds)}회 MDD: 최악 5% {percentile(depths, 5):.1%} · 중앙값 {percentile(depths, 50):.1%} · 가장 얕은 95% {percentile(depths, 95):.1%}')
  return lines

if __name__ == '__main__':
  capital = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CAPITAL
  with Session(engine) as session:
    candidates = build_candidates(load_rows(session))
  print(f'신호 {len(candidates)}건, 원금 {capital:,}원 (수수료 · 세금 반영: 왕복 약 0.3%)')
  for mode in 'ABC':
    for priority in PRIORITIES:
      print(summary_line(f'가정 {mode} · 우선순위 {priority}', run_portfolio(candidates, capital, 3, priority, mode), capital))
  for mode in 'ABC':
    print('\n'.join(baseline_lines(candidates, capital, mode)))
  series, days = series_and_days(candidates)
  print('\n── 정식 집계 (하락률순 선택, 비용 반영) ──')
  for mode in 'ABC':
    print('\n'.join(report_lines(candidates, series, days, capital, mode)))
