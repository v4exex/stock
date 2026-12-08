# DB 일봉으로 포트폴리오 백테스트를 돌려 요약을 출력한다 (읽기만 함). 결과는 DB에 저장하지 않는다
# 사용: uv run python backtest_portfolio.py [원금]   (원금 기본 9,000,000원)
import sys

from sqlalchemy.orm import Session

from check_splits import load_rows
from count_signals import signals_of
from database import engine
from rn_fill import entries_from_signals
from rn_portfolio import PRIORITIES, Candidate, percentile, random_baseline, rank_pct, run_portfolio, summarize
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
