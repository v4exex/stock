# 비교 전략의 신호 → 후보(Candidate)와 거래 책 (비교 백테스트). 순수 함수
# 후보 모양을 RN과 똑같이 맞춰 backtest/capital/sim의 자본 시뮬레이션(슬롯 · 투입 한도 · 비용 · 곡선)을 그대로 쓴다
from typing import Callable, NamedTuple

from backtest.capital.sim import Plan, TradeInfo, cost_timeline
from backtest.kis_strategies.strategies import Bars, Spec
from backtest.kis_strategies.trade import simulate
from backtest.kis_strategies.universe import passes_universe
from rn.fill import Entry
from rn.portfolio import Candidate

class Prepared(NamedTuple):
  candidates: list[Candidate]
  exit_flags: dict[str, list[bool]]      # 종목 → 일봉마다 청산 조건
  start_index: dict[tuple, int]          # (종목, 매수일) → 일봉 위치

def bars_of(rows: list[dict]) -> Bars:
  return Bars([r['stck_oprc'] for r in rows], [r['stck_hgpr'] for r in rows], [r['stck_lwpr'] for r in rows], [r['stck_clpr'] for r in rows])

def entry_at(rows: list[dict], i: int) -> Entry:
  # i번째 일봉 시가에 체결한 기록 (선 · 지정가 자리는 쓰지 않아 체결가로 채운다)
  price = rows[i]['stck_oprc']
  return Entry(rows[i]['stck_bsop_date'], price, price, price, price)

def entry_positions(entry: list[bool], allowed: list[bool], n: int) -> list[int]:
  # 매수일(신호 다음 거래일) 위치. 신호일에 유니버스를 통과해야 하고 다음 일봉이 있어야 한다
  return [i + 1 for i in range(n - 1) if entry[i] and allowed[i]]

def prepare(spec: Spec, usable: dict[str, list[dict]], caps: dict[str, float]) -> Prepared:
  candidates, flags, starts = [], {}, {}
  for code, rows in usable.items():
    if code not in caps or not rows:
      continue
    signals = spec.signals(bars_of(rows))
    flags[code] = signals.exit
    for i in entry_positions(signals.entry, passes_universe(caps[code], rows), len(rows)):
      if rows[i]['stck_oprc'] > 0:
        candidates.append(Candidate(code, entry_at(rows, i), rows[i], rows))
        starts[(code, rows[i]['stck_bsop_date'])] = i
  return Prepared(candidates, flags, starts)

def trade_book(spec: Spec, plan: Plan, prepared: Prepared) -> Callable[[Candidate, bool], TradeInfo]:
  # 신호마다 단일 매수 거래를 시뮬레이션해 기억한다. second 인자는 자본 시뮬레이션과 모양을 맞추려는 것이라 쓰지 않는다
  cache: dict[tuple, TradeInfo] = {}
  def trade_of(cand: Candidate, second: bool) -> TradeInfo:
    key = (cand.code, cand.entry.date)
    if key not in cache:
      start = prepared.start_index[key]
      trade = simulate(cand.entry, cand.rows, start, prepared.exit_flags[cand.code], plan.unit, spec.stop, spec.take, plan.hold_days)
      cache[key] = TradeInfo(trade, cost_timeline(trade))
    return cache[key]
  return trade_of
