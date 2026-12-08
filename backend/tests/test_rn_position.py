from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction

from rn_fill import Entry
from rn_position import Exit, expiry_date, gross_return, simulate_position, target_price

START = date(2024, 1, 1)
ENTRY = Entry(START, 9_000, 15_000, 10_000, 10_000)   # 체결가 10,000원 → 목표 10,700 / 11,350 / 12,000

def row(offset: int, o: int, h: int, l: int, c: int) -> dict:
  return {'stck_bsop_date': START + timedelta(days=offset), 'stck_oprc': o, 'stck_hgpr': h, 'stck_lwpr': l, 'stck_clpr': c}

def day_flat(offset: int) -> dict:
  return row(offset, 10_000, 10_100, 9_900, 10_000)

def test_target_price_rounds_up_to_tick():
  assert [target_price(10_000, Decimal(s)) for s in ('0.07', '0.135', '0.20')] == [10_700, 11_350, 12_000]
  assert target_price(10_100, Decimal('0.07')) == 10_810   # 10,807 → 10원 단위 올림

def test_expiry_date_is_calendar_days_after_entry():
  assert expiry_date(date(2024, 1, 1), 90) == date(2024, 3, 31)

def test_each_target_sells_one_third_when_high_reaches_it():
  rows = [row(1, 10_000, 10_800, 9_900, 10_500), row(2, 10_500, 11_400, 10_400, 11_300), row(3, 11_300, 12_100, 11_200, 12_000)]
  trade = simulate_position(ENTRY, rows)
  assert trade.closed
  assert trade.exits == (
    Exit(START + timedelta(days=1), 10_700, Fraction(1, 3), '익절'),
    Exit(START + timedelta(days=2), 11_350, Fraction(1, 3), '익절'),
    Exit(START + timedelta(days=3), 12_000, Fraction(1, 3), '익절'),
  )
  assert round(gross_return(trade), 4) == 0.135

def test_gap_up_open_above_target_sells_at_open():
  trade = simulate_position(ENTRY, [row(1, 12_500, 12_600, 12_400, 12_500)])
  assert [e.price for e in trade.exits] == [12_500, 12_500, 12_500]

def test_entry_day_is_not_used():
  rows = [{**row(0, 10_000, 13_000, 9_900, 10_000)}]   # 체결일 고가가 목표를 넘어도 익절하지 않는다
  trade = simulate_position(ENTRY, rows)
  assert trade.exits == () and not trade.closed

def test_expired_position_sells_remaining_at_next_day_open():
  rows = [row(1, 10_000, 10_800, 9_900, 10_500), day_flat(90), row(91, 9_800, 9_900, 9_700, 9_800)]
  trade = simulate_position(ENTRY, rows, hold_days=90)
  assert trade.exits[0] == Exit(START + timedelta(days=1), 10_700, Fraction(1, 3), '익절')
  assert trade.exits[-1] == Exit(START + timedelta(days=91), 9_800, Fraction(2, 3), '만기')
  assert trade.closed

def test_no_breakeven_exit_by_default():
  rows = [row(1, 10_000, 11_600, 9_900, 11_000), row(2, 10_000, 10_000, 9_500, 9_600), row(3, 9_600, 9_700, 9_500, 9_600)]
  trade = simulate_position(ENTRY, rows)
  assert not trade.closed

def test_breakeven_exit_next_open_after_close_at_or_below_entry():
  rows = [row(1, 10_000, 11_600, 9_900, 11_000), row(2, 10_500, 10_600, 9_800, 9_900), row(3, 9_700, 9_800, 9_600, 9_700)]
  trade = simulate_position(ENTRY, rows, breakeven_trigger=Decimal('0.15'))
  assert [e.reason for e in trade.exits] == ['익절', '익절', '본절']
  assert trade.exits[-1] == Exit(START + timedelta(days=3), 9_700, Fraction(1, 3), '본절')

def test_breakeven_not_active_before_trigger_reached():
  rows = [row(1, 10_000, 10_800, 9_900, 9_900), row(2, 9_900, 9_950, 9_800, 9_800)]
  trade = simulate_position(ENTRY, rows, breakeven_trigger=Decimal('0.15'))
  assert not trade.closed and [e.reason for e in trade.exits] == ['익절']

def test_open_trade_has_no_return():
  trade = simulate_position(ENTRY, [day_flat(1)])
  assert not trade.closed and gross_return(trade) is None

def test_gross_return_of_expiry_loss():
  rows = [day_flat(91)]
  rows[0] = row(91, 9_000, 9_100, 8_900, 9_000)
  trade = simulate_position(ENTRY, rows, hold_days=90)
  assert round(gross_return(trade), 4) == -0.10
