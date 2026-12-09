from datetime import date

from backtest.count_signals import by_year, signals_of, summary_lines
from rn.state import Signal

def sig(d: date) -> Signal:
  return Signal(d, 1000, 1500, 1040)

def test_by_year_counts_signals_per_year():
  data = {'A': [sig(date(2020, 1, 2)), sig(date(2021, 3, 4))], 'B': [sig(date(2021, 5, 6))]}
  assert by_year(data) == {2020: 1, 2021: 2}

def test_summary_counts_stocks_with_signals():
  data = {'A': [sig(date(2020, 1, 2))], 'B': []}
  lines = summary_lines(data)
  assert '신호가 있는 종목 1개, 신호 총 1건' in lines[0]

def test_signals_of_empty_rows_is_empty():
  assert signals_of([]) == []
