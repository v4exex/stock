# RN 신호를 '직전 수급'으로 나눠 성과를 비교한다 (읽기만 함). 사용: uv run python -m backtest.investor_split
# 기준은 데이터를 보기 전에 정했다 (바꾸지 않는다)
#  - 수급은 체결일 '이전' 거래일 값만 쓴다 (RN 체결은 장중이라 당일은 look-ahead). 기간은 전일(1) · 직전 5거래일 합(5)
#  - 조건 두 가지: 합계>0 = 외국인+기관계 순매수 대금 합이 0보다 큼 / 양매수 = 외국인 > 0 이고 기관계 > 0 (대금은 백만 원 단위)
#  - 독립 비교: 슬롯 · 한도 없이 신호를 따로 본다. 연도별로도 나눈다. 포트폴리오 비교: 3종목 · 하락률순, 전체 신호 대 조건 통과 신호
#  - 가정 A · B, 보유 60일
#  - 기간 분할(--split): 신호(체결)일 기준 2010~2022 대 2023~이후로 나눠, 아래 네 가지 포트폴리오 설정을 각각 돌린다
#    기준(하락률순) / 합계>0 필터 / 양매수 우선(양매수 먼저, 그다음 하락률순) / 필터 + 양매수 우선. 수급 기간은 직전 5거래일 합과 전일 둘 다
#    ※ 앞의 전체 기간 결과를 이미 본 뒤에 나눈 것이라 완전한 표본 밖 검증은 아니다
from collections import defaultdict
import sys
from datetime import date
from typing import Callable

from sqlalchemy.orm import Session

from backtest.check_splits import load_rows
from backtest.portfolio import build_candidates
from database import engine
from kis.universe import load_candidates
from screening.investor_flow import CONDITIONS, flow_before, load_flows
from rn.portfolio import PRIORITIES, Accepted, Candidate, run_portfolio, summarize
from rn.position import scenario_end, simulate_scenario
from rn.stats import stats_lines, trade_stats
from rn.universe_at import apply_universe

UNIT = 1_000_000
HOLD = 60
CAPITAL = 9_000_000
SLOTS = 3
WINDOWS = (1, 5)
FILTER_WINDOW = 5                 # 합계>0 필터의 기간 (채택 기준)
BOTH_WINDOWS = (5, 10, 20)        # 양매수 우선순위로 시험할 기간
SPLIT_DATE = date(2023, 1, 1)

def split_by_flow(candidates: list[Candidate], flows: dict, window: int, cond: Callable[[int, int], bool]) -> tuple[list[Candidate], list[Candidate]]:
  # (조건 통과, 미통과). 수급을 알 수 없는 후보는 어느 쪽에도 넣지 않는다
  yes, no = [], []
  for c in candidates:
    pair = flow_before(flows.get(c.code), c.entry.date, window)
    if pair is not None:
      (yes if cond(*pair) else no).append(c)
  return yes, no

def independent(candidates: list[Candidate], mode: str) -> tuple[Accepted, ...]:
  return tuple(Accepted(c.code, t, scenario_end(t), c.tier)
               for c in candidates for t in [simulate_scenario(c.entry, c.rows, mode, HOLD, unit=UNIT)])

def by_year(accepted: tuple[Accepted, ...]) -> dict[int, tuple[Accepted, ...]]:
  groups = defaultdict(list)
  for a in accepted:
    groups[a.trades[0].entry.date.year].append(a)
  return {y: tuple(v) for y, v in sorted(groups.items())}

def year_line(accepted: tuple[Accepted, ...]) -> str:
  parts = []
  for year, group in by_year(accepted).items():
    s = trade_stats(group)
    if s.closed:
      parts.append(f'{year}:{s.closed}건/{s.win_rate:.0%}/{s.weighted_return:+.1%}')
  return '   연도별(청산/승률/가중) ' + ' · '.join(parts)

def portfolio_line(label: str, candidates: list[Candidate], mode: str) -> str:
  result = run_portfolio(candidates, CAPITAL, SLOTS, 'drop', mode, HOLD)
  s = summarize(result, CAPITAL)
  t = trade_stats(result.accepted)
  return f'   {label}: 거래 {t.closed}건 · 승률 {t.win_rate:.1%} · 원금 대비 {s.return_on_capital:+.1%}'

def report(candidates: list[Candidate], flows: dict, mode: str, window: int, name: str) -> list[str]:
  yes, no = split_by_flow(candidates, flows, window, CONDITIONS[name])
  period = '전일' if window == 1 else f'직전 {window}거래일 합'
  lines = [f'\n── 가정 {mode} · {period} · {name} ──']
  for label, group in ((f'{name} 통과', yes), (f'{name} 미통과', no)):
    acc = independent(group, mode)
    lines += stats_lines(label, trade_stats(acc)) + [year_line(acc)]
  lines += [portfolio_line('포트폴리오 전체 신호', candidates, mode), portfolio_line(f'포트폴리오 {name}만', yes, mode)]
  return lines

def both_buy_keys(candidates: list[Candidate], flows: dict, window: int) -> set[tuple]:
  # 양매수인 후보의 (종목, 체결일)
  yes, _ = split_by_flow(candidates, flows, window, CONDITIONS['양매수'])
  return {(c.code, c.entry.date) for c in yes}

def both_first(both: set[tuple]) -> Callable[[Candidate], object]:
  # 양매수 먼저, 그다음 하락률순
  return lambda c: (0 if (c.code, c.entry.date) in both else 1, PRIORITIES['drop'](c))

def setting_line(label: str, candidates: list[Candidate], mode: str, priority) -> str:
  result = run_portfolio(candidates, CAPITAL, SLOTS, priority, mode, HOLD)
  t, s = trade_stats(result.accepted), summarize(result, CAPITAL)
  if not t.closed:
    return f'   {label}: 거래 없음'
  return f'   {label}: 거래 {t.closed}건 · 승률 {t.win_rate:.1%} · 평균 {t.mean_return:+.2%} · 원금 대비 {s.return_on_capital:+.1%}'

def period_lines(candidates: list[Candidate], flows: dict, mode: str, window: int) -> list[str]:
  # 한 기간에서 네 가지 설정. 필터는 FILTER_WINDOW 고정, 양매수 우선순위만 window로 바꾼다
  both = both_buy_keys(candidates, flows, window)
  plus, _ = split_by_flow(candidates, flows, FILTER_WINDOW, CONDITIONS['합계>0'])
  prio = both_first(both)
  return [setting_line('기준(하락률순)', candidates, mode, 'drop'),
          setting_line(f'합계>0({FILTER_WINDOW}일) 필터', plus, mode, 'drop'),
          setting_line(f'양매수({window}일) 우선', candidates, mode, prio),
          setting_line('필터 + 양매수 우선', plus, mode, prio)]

def split_report(candidates: list[Candidate], flows: dict) -> None:
  periods = (('전체', lambda c: True), ('2010~2022', lambda c: c.entry.date < SPLIT_DATE), ('2023~', lambda c: c.entry.date >= SPLIT_DATE))
  for mode in 'AB':
    for window in BOTH_WINDOWS:
      for name, keep in periods:
        part = [c for c in candidates if keep(c)]
        print(f'\n── 가정 {mode} · 양매수 {window}거래일 · {name} (신호 {len(part)}건) ──')
        print('\n'.join(period_lines(part, flows, mode, window)), flush=True)

if __name__ == '__main__':
  with Session(engine) as session:
    all_candidates = build_candidates(load_rows(session))
    flows = load_flows(session)
  candidates = apply_universe(all_candidates, {s['code']: s['market_cap'] for s in load_candidates()})
  print(f'신호 {len(candidates)}건 중 수급 종목 있는 신호 {sum(c.code in flows for c in candidates)}건')
  if '--split' in sys.argv:
    split_report(candidates, flows)
    sys.exit()
  for mode in 'AB':
    for window in WINDOWS:
      for name in CONDITIONS:
        print('\n'.join(report(candidates, flows, mode, window, name)), flush=True)
