# DB 없이: 수급을 후보에 붙이고 거르는 순수 함수만 확인한다
from datetime import date

from screening.investor_flow import attach_flow, passes_filter

def flow(frgn: list[int], orgn: list[int]):
  days = [date(2024, 1, d) for d in range(2, 2 + len(frgn))]
  return (days, frgn, orgn)

def test_attach_uses_days_before_given_date_and_marks_both_buy():
  flows = {'A': flow([5, 5, 5], [1, 1, 1])}
  got = attach_flow([{'code': 'A'}], flows, date(2024, 1, 5))
  assert got[0]['flow5'] == (15, 3) and got[0]['both10'] is True

def test_attach_excludes_the_given_day():
  flows = {'A': flow([5, 5, -100], [1, 1, 1])}
  got = attach_flow([{'code': 'A'}], flows, date(2024, 1, 4))
  assert got[0]['flow5'] == (10, 2)

def test_attach_without_data_is_none_and_keeps_original():
  found = [{'code': 'Z'}]
  got = attach_flow(found, {}, date(2024, 1, 5))
  assert got[0]['flow5'] is None and got[0]['both10'] is None and 'flow5' not in found[0]

def test_not_both_when_one_side_sells():
  got = attach_flow([{'code': 'A'}], {'A': flow([50], [-10])}, date(2024, 1, 5))
  assert got[0]['both10'] is False and passes_filter(got[0])

def test_filter_drops_non_positive_sum_and_keeps_unknown():
  assert not passes_filter({'flow5': (-5, 5)})
  assert not passes_filter({'flow5': (-10, 3)})
  assert passes_filter({'flow5': (3, -2)})
  assert passes_filter({'flow5': None}) and passes_filter({})
