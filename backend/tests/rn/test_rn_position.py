from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction

from rn.fill import Entry
from rn.position import Buy, Exit, expiry_date, gross_return, scenario_pnl, scenario_return, simulate_position, simulate_scenario, target_price

START = date(2024, 1, 1)
UNIT = 10_000   # 1차 금액. 체결가 10,000원이면 1주
ENTRY = Entry(START, 8_000, 15_000, 10_000, 10_000)   # 체결가 10,000원 → 목표 10,700 / 11,350 / 12,000, 2차 가격 8,000원
B15 = Decimal('0.15')

def day(offset: int) -> date:
  return START + timedelta(days=offset)

def row(offset: int, o: int, h: int, l: int, c: int) -> dict:
  return {'stck_bsop_date': day(offset), 'stck_oprc': o, 'stck_hgpr': h, 'stck_lwpr': l, 'stck_clpr': c}

def flat(offset: int) -> dict:
  return row(offset, 10_000, 10_100, 9_900, 10_000)

def sim(rows, **kw):
  return simulate_position(ENTRY, rows, unit=UNIT, **kw)

# ── 1차만 보유 ──

def test_target_price_rounds_up_to_tick():
  assert [target_price(10_000, Decimal(s)) for s in ('0.07', '0.135', '0.20')] == [10_700, 11_350, 12_000]
  assert target_price(10_100, Decimal('0.07')) == 10_810   # 10,807 → 10원 단위 올림

def test_expiry_date_is_calendar_days_after_entry():
  assert expiry_date(date(2024, 1, 1), 90) == date(2024, 3, 31)

def test_each_target_sells_one_third_when_high_reaches_it():
  rows = [row(1, 10_000, 10_800, 9_900, 10_500), row(2, 10_500, 11_400, 10_400, 11_300), row(3, 11_300, 12_100, 11_200, 12_000)]
  trade = sim(rows)
  assert trade.closed
  assert trade.exits == (Exit(day(1), 10_700, Fraction(1, 3), '익절'), Exit(day(2), 11_350, Fraction(1, 3), '익절'),
                         Exit(day(3), 12_000, Fraction(1, 3), '익절'))
  assert round(gross_return(trade), 4) == 0.135

def test_gap_up_open_above_target_sells_at_open():
  trade = sim([row(1, 12_500, 12_600, 12_400, 12_500)])
  assert [e.price for e in trade.exits] == [12_500, 12_500, 12_500]

def test_entry_day_is_not_used():
  trade = sim([row(0, 10_000, 13_000, 9_900, 10_000)])   # 체결일 고가가 목표를 넘어도 익절하지 않는다
  assert trade.exits == () and not trade.closed

def test_expired_position_sells_remaining_at_next_day_open():
  rows = [row(1, 10_000, 10_800, 9_900, 10_500), flat(90), row(91, 9_800, 9_900, 9_700, 9_800)]
  trade = sim(rows, hold_days=90)
  assert trade.exits[0] == Exit(day(1), 10_700, Fraction(1, 3), '익절')
  assert trade.exits[-1] == Exit(day(91), 9_800, Fraction(2, 3), '만기')
  assert trade.closed

def test_no_breakeven_exit_without_trigger():
  rows = [row(1, 10_000, 11_600, 9_900, 11_000), row(2, 10_000, 10_000, 9_500, 9_600), row(3, 9_600, 9_700, 9_500, 9_600)]
  assert not sim(rows).closed

def test_breakeven_exit_next_open_after_close_at_or_below_entry():
  rows = [row(1, 10_000, 11_600, 9_900, 11_000), row(2, 10_500, 10_600, 9_800, 9_900), row(3, 9_700, 9_800, 9_600, 9_700)]
  trade = sim(rows, breakeven_trigger=B15)
  assert [e.reason for e in trade.exits] == ['익절', '익절', '본절']
  assert trade.exits[-1] == Exit(day(3), 9_700, Fraction(1, 3), '본절')

def test_breakeven_not_active_before_trigger_reached():
  rows = [row(1, 10_000, 10_800, 9_900, 9_900), row(2, 9_900, 9_950, 9_800, 9_800)]
  trade = sim(rows, breakeven_trigger=B15)
  assert not trade.closed and [e.reason for e in trade.exits] == ['익절']

def test_open_trade_has_no_return():
  trade = sim([flat(1)])
  assert not trade.closed and gross_return(trade) is None

def test_gross_return_of_expiry_loss():
  trade = sim([row(91, 9_000, 9_100, 8_900, 9_000)], hold_days=90)
  assert round(gross_return(trade), 4) == -0.10

# ── 2차 매수와 평단 갱신 ──

def test_second_buy_when_low_reaches_second_price():
  trade = sim([row(1, 9_000, 9_100, 7_900, 8_200)], second_buy=True)
  assert trade.buys == (Buy(START, 10_000, 10_000), Buy(day(1), 8_000, 20_000))

def test_second_buy_gap_down_fills_at_open():
  trade = sim([row(1, 7_500, 7_600, 7_400, 7_500)], second_buy=True)
  assert trade.buys[1] == Buy(day(1), 7_500, 20_000)

def test_no_second_buy_after_allowed_period():
  trade = sim([row(46, 9_000, 9_100, 7_900, 8_200)], second_buy=True, hold_days=90)   # 90일의 절반(45일)을 넘김
  assert len(trade.buys) == 1

def test_second_buy_only_once():
  trade = sim([row(1, 9_000, 9_100, 7_900, 8_200), row(2, 8_200, 8_300, 7_500, 7_600)], second_buy=True)
  assert len(trade.buys) == 2

def test_take_profit_uses_new_average_after_second_buy():
  # 평단 = 30,000원 ÷ 3.5주 = 8,571.4원 → 목표 9,180 / 9,730 / 10,290. 수량 3.5주를 3등분
  rows = [row(1, 9_000, 9_100, 7_900, 8_200), row(2, 8_200, 9_200, 8_100, 9_000)]
  trade = sim(rows, second_buy=True)
  assert trade.exits == (Exit(day(2), 9_180, Fraction(7, 6), '익절'),)

def test_no_profit_taking_on_second_buy_day():
  trade = sim([row(1, 9_000, 12_500, 7_900, 8_200)], second_buy=True)
  assert trade.exits == ()

def test_return_is_measured_on_invested_amount():
  rows = [row(1, 9_000, 9_100, 7_900, 8_200), row(91, 9_500, 9_600, 9_400, 9_500)]
  trade = sim(rows, second_buy=True, hold_days=90)
  # 3.5주를 9,500원에 팔아 33,250원 / 투입 30,000원
  assert round(gross_return(trade), 4) == round(33_250 / 30_000 - 1, 4)

def test_no_second_buy_after_breakeven_trigger_reached():
  rows = [row(1, 10_000, 11_600, 9_900, 11_000), row(2, 9_000, 9_100, 7_900, 8_000), row(3, 8_000, 8_100, 7_900, 8_000)]
  trade = sim(rows, breakeven_trigger=B15, second_buy=True)
  assert len(trade.buys) == 1 and trade.exits[-1].reason == '본절'

# ── 시나리오 A · B · C ──

def run(mode, rows, hold_days=90):
  return simulate_scenario(ENTRY, rows, mode, hold_days=hold_days, unit=UNIT)

def test_scenario_a_holds_through_pullback_and_buys_second():
  rows = [row(1, 10_000, 11_600, 9_900, 11_000), row(2, 10_500, 10_600, 9_800, 9_900), row(3, 9_000, 9_100, 7_900, 8_200)]
  # 본절이 없는 A는 +15%를 찍고 내려와도 정리하지 않고 2차 자리에서 산다. 단 A도 본절 발동 상태는 없다
  trades = run('A', rows)
  assert len(trades) == 1 and len(trades[0].buys) == 2

def test_scenario_b_stops_at_breakeven_and_ends():
  rows = [row(1, 10_000, 11_600, 9_900, 11_000), row(2, 10_500, 10_600, 9_800, 9_900), row(3, 9_700, 9_800, 7_900, 9_700),
          row(4, 9_000, 9_100, 7_900, 8_000)]
  trades = run('B', rows)
  assert len(trades) == 1 and trades[0].exits[-1].reason == '본절'

def test_scenario_c_rebuys_at_second_price_after_breakeven():
  rows = [row(1, 10_000, 11_600, 9_900, 11_000), row(2, 10_500, 10_600, 9_800, 9_900), row(3, 9_800, 9_900, 9_700, 9_800),
          row(5, 8_500, 8_600, 7_900, 8_300), row(6, 8_300, 8_600, 8_200, 8_500)]
  first, second = run('C', rows)
  assert first.exits[-1] == Exit(day(3), 9_800, Fraction(1, 3), '본절')
  assert second.entry.price == 8_000 and second.entry.date == day(5)
  assert second.buys == (Buy(day(5), 8_000, 30_000),)
  # 재매수 평단 8,000원 기준 첫 목표 8,560원. 3.75주의 1/3
  assert second.exits == (Exit(day(6), 8_560, Fraction(5, 4), '익절'),)

def test_scenario_c_no_rebuy_after_allowed_period():
  rows = [row(1, 10_000, 11_600, 9_900, 11_000), row(2, 10_500, 10_600, 9_800, 9_900), row(3, 9_800, 9_900, 9_700, 9_800),
          row(46, 8_500, 8_600, 7_900, 8_300)]
  assert len(run('C', rows)) == 1

def test_scenario_c_no_rebuy_when_not_closed_by_breakeven():
  rows = [row(1, 10_000, 12_100, 9_900, 12_000), row(2, 12_000, 12_100, 7_900, 8_000)]
  assert len(run('C', rows)) == 1   # 3목표 모두 익절로 끝남

def test_scenario_return_combines_trades():
  rows = [row(1, 10_000, 11_600, 9_900, 11_000), row(2, 10_500, 10_600, 9_800, 9_900), row(3, 9_800, 9_900, 9_700, 9_800),
          row(5, 8_500, 8_600, 7_900, 8_300), row(96, 9_000, 9_100, 8_900, 9_000)]
  trades = run('C', rows)
  # 1차: 1주 중 1/3씩 10,700 · 11,350, 남은 1/3을 9,800에 → 10,700/3 + 11,350/3 + 9,800/3 = 10,616.67 / 투입 10,000
  # 재매수: 3.75주를 만기(96일) 시가 9,000에 → 33,750 / 투입 30,000
  expected = (10_700 / 3 + 11_350 / 3 + 9_800 / 3 + 33_750) / (10_000 + 30_000) - 1
  assert round(scenario_return(trades), 6) == round(expected, 6)

def test_scenario_return_none_when_any_trade_open():
  rows = [row(1, 10_000, 11_600, 9_900, 11_000), row(2, 10_500, 10_600, 9_800, 9_900), row(3, 9_800, 9_900, 9_700, 9_800),
          row(5, 8_500, 8_600, 7_900, 8_300)]
  assert scenario_return(run('C', rows)) is None

# ── 수수료 · 세금 ──

def test_costs_reduce_return():
  trade = sim([row(1, 10_000, 12_100, 9_900, 12_000)])   # 세 목표 모두 익절: 총 +13.5%
  gross = scenario_return((trade,))
  net = scenario_return((trade,), buy_cost=0.0005, sell_cost=0.0025)
  assert round(net, 6) == round(1.135 * (1 - 0.0025) / 1.0005 - 1, 6)
  assert net < gross

def test_pnl_with_costs_in_won():
  trade = sim([row(1, 10_000, 12_100, 9_900, 12_000)])
  assert round(scenario_pnl((trade,))) == 1_350
  assert round(scenario_pnl((trade,), 0.0005, 0.0025), 2) == round(11_350 * 0.9975 - 10_000 * 1.0005, 2)

# ── 악재 공시로 정리 ──

def test_bad_news_sells_all_at_next_trading_day_open():
  rows = [flat(1), flat(2), row(3, 9_000, 9_100, 8_900, 9_000), flat(4)]
  trade = sim(rows, bad_news_day=day(2))
  assert trade.closed and trade.exits == (Exit(day(3), 9_000, Fraction(1), '악재'),)

def test_bad_news_on_entry_day_sells_next_day_open():
  trade = sim([row(1, 9_500, 9_600, 9_400, 9_500), flat(2)], bad_news_day=START)
  assert trade.exits == (Exit(day(1), 9_500, Fraction(1), '악재'),)

def test_bad_news_after_expiry_changes_nothing():
  rows = [flat(i) for i in range(1, 100)]
  assert sim(rows, bad_news_day=day(200)) == sim(rows)
