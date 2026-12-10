# 악재 공시 제외 · 정리 백테스트 (2020-01-15 이후 신호만). DB를 읽기만 하고 결과는 저장하지 않는다
# 사용: uv run python -m backtest.capital.news_run [원금] [--window 10] [--first 2] [--slots 5] [--cap 1.0] [--seeds 6] [--hold 60]
# (a) 자본 · 슬롯 제한 없이 신호를 따로 본 거래의 질: 제외한 신호가 실제로 나빴나  (b) 자본 배분 시뮬레이션: 수익 · MDD
import sys

from sqlalchemy.orm import Session

from backtest.capital.news import START, bad_day_of, load_titles, split_by_bad_news
from backtest.capital.run import DEFAULT_OWN, option, parse_cap, run_all
from backtest.capital.sim import Plan, trade_book, unit_of
from backtest.check_splits import load_rows
from backtest.portfolio import build_candidates, series_and_days
from database import engine
from kis.universe import load_candidates
from rn.portfolio import Accepted
from rn.position import scenario_end
from rn.stats import stats_lines, trade_stats
from rn.universe_at import apply_universe
from screening.bad_news import BAD_NEWS, bad_dates

CONFIGS = (('유상증자', ('유상증자',)), ('유상증자+유동성위기', ('유상증자', '유동성위기')), ('전체(+횡령배임)', tuple(BAD_NEWS)))

def independent(candidates, trade_of) -> tuple[Accepted, ...]:
  # 슬롯 · 한도 없이 신호마다 2차까지 따로 시뮬레이션
  out = []
  for c in candidates:
    trade = trade_of(c, True).trade
    out.append(Accepted(c.code, (trade,), scenario_end((trade,)), c.tier))
  return tuple(out)

def independent_lines(label: str, candidates, trade_of) -> list[str]:
  return stats_lines(label, trade_stats(independent(candidates, trade_of))) if candidates else [f'{label}: 신호 없음']

def report(name: str, dates, candidates, plan: Plan, days, series, seeds: int, window: int) -> list[str]:
  kept, dropped = split_by_bad_news(candidates, dates, window)
  plain, exiting = trade_book(plan), trade_book(plan, bad_day_of(dates, plan.hold_days))
  lines = [f'\n══ {name}: 신호 {len(candidates)}건 중 제외 {len(dropped)}건 (직전 {window}일) ══',
           '(a) 신호 한 건씩 독립 성적']
  lines += independent_lines('   제외한 신호 (정리 없음)', dropped, plain)
  lines += independent_lines('   남긴 신호 (정리 없음)', kept, plain)
  lines += independent_lines('   남긴 신호 (악재 정리)', kept, exiting)
  lines.append('(b) 자본 배분 시뮬레이션')
  lines += ['   [제외만] ' + l for l in run_all(plan, kept, days, series, seeds, plain)]
  lines += ['   [제외+정리] ' + l for l in run_all(plan, kept, days, series, seeds, exiting)]
  return lines

if __name__ == '__main__':
  numbers = [a for a in sys.argv[1:] if a.isdigit()]
  own = int(numbers[0]) if numbers else DEFAULT_OWN
  slots, first, cap = int(option('--slots', '5')), float(option('--first', '2')), parse_cap(option('--cap', '1.0'))
  window, seeds = int(option('--window', '10')), int(option('--seeds', '6'))
  plan = Plan(own, unit_of(own, first), slots, cap, hold_days=int(option('--hold', '60')))
  with Session(engine) as session:
    candidates, titles = build_candidates(load_rows(session)), load_titles(session)
  series, days = series_and_days(candidates)
  candidates = [c for c in apply_universe(candidates, {s['code']: s['market_cap'] for s in load_candidates()}) if c.entry.date >= START]
  days = [d for d in days if d >= START]
  print(f'원금 {own:,}원 · 슬롯 {slots} · 1차 {plan.unit:,}원 · 한도 {cap} · 보유 {plan.hold_days}일 · 신호 {len(candidates)}건 · {days[0]} ~ {days[-1]}')
  print('\n══ 기준: 제외 없음 ══')
  print('\n'.join(independent_lines('(a) 독립 신호 전체', candidates, trade_book(plan))))
  print('\n'.join('(b) ' + l for l in run_all(plan, candidates, days, series, seeds)), flush=True)
  for name, kinds in CONFIGS:
    print('\n'.join(report(name, bad_dates(titles, kinds), candidates, plan, days, series, seeds, window)), flush=True)
