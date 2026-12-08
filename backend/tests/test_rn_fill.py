from datetime import date

from rn_fill import Entry, entries_from_signals, entry_from_signal, first_buy_fill
from rn_state import Signal

ZONE = 31_200

def test_not_filled_when_low_stays_above_zone():
  assert first_buy_fill(33_000, 31_300, ZONE) is None

def test_fills_at_zone_when_low_touches_zone_exactly():
  assert first_buy_fill(33_000, 31_200, ZONE) == ZONE

def test_fills_at_zone_when_price_comes_down_through_it():
  assert first_buy_fill(36_900, 30_900, ZONE) == ZONE

def test_gap_down_fills_at_open():
  assert first_buy_fill(30_500, 30_000, ZONE) == 30_500

def test_open_exactly_at_zone_fills_at_zone():
  assert first_buy_fill(ZONE, 30_000, ZONE) == ZONE

def row(d, o, l):
  return {'stck_bsop_date': d, 'stck_oprc': o, 'stck_lwpr': l}

def test_entry_from_signal_keeps_signal_fields_and_fill_price():
  signal = Signal(date(2024, 8, 5), 30_000, 50_000, ZONE)
  entry = entry_from_signal(signal, row(date(2024, 8, 5), 36_900, 30_900))
  assert entry == Entry(date(2024, 8, 5), 30_000, 50_000, ZONE, ZONE)

def test_entry_from_signal_none_when_not_filled():
  signal = Signal(date(2024, 8, 5), 30_000, 50_000, ZONE)
  assert entry_from_signal(signal, row(date(2024, 8, 5), 36_900, 31_500)) is None

def test_entries_from_signals_matches_rows_by_date():
  signals = [Signal(date(2024, 8, 5), 30_000, 50_000, ZONE), Signal(date(2024, 8, 7), 30_000, 50_000, ZONE)]
  rows = [row(date(2024, 8, 5), 36_900, 30_900), row(date(2024, 8, 6), 33_000, 32_000), row(date(2024, 8, 7), 30_000, 29_000)]
  entries = entries_from_signals(signals, rows)
  assert [(e.date, e.price) for e in entries] == [(date(2024, 8, 5), ZONE), (date(2024, 8, 7), 30_000)]
