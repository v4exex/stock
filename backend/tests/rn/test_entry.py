# DB 없이: 기록 한 줄 만들기와 중복 주문 키만 확인한다
from datetime import date
from decimal import Decimal

import pytest

from kis.order_guard import check_order
from rn.candidate import Candidate
from rn.entry import account_type, entry_row, placed_keys

CANDIDATE = Candidate(lower=10_000, upper=20_000, zone_price=10_400, distance=Decimal('0.03'), below=False)
ROW_ARGS = dict(order={'odno': '0000123'}, ord_dt=date(2026, 12, 15), code='009410', as_of=date(2026, 12, 14), candidate=CANDIDATE,
                hold_days=60, qty=100, price=10_300, trading_mode='mock')

def test_account_type_maps_mode_and_rejects_off():
  assert account_type('live') == 'live' and account_type('mock') == 'paper'
  with pytest.raises(ValueError, match='off'):
    account_type('off')

def test_entry_row_has_only_rn_entries_columns_and_keeps_original_zone_price():
  from models import RnEntry
  row = entry_row(**ROW_ARGS)
  assert set(row) == {c.name for c in RnEntry.__table__.columns}
  assert row['zone_price'] == 10_400 and row['ord_unpr'] == 10_300   # 가격을 바꿔도 알림의 예약가가 남는다
  assert (row['odno'], row['pdno'], row['account_type'], row['rn_lower'], row['rn_upper']) == ('0000123', '009410', 'paper', 10_000, 20_000)

def test_placed_keys_block_same_code_and_day_in_guard():
  placed = placed_keys([('009410', date(2026, 12, 14))])
  args = dict(mode='mock', capital=10_000_000, amount=1_000_000, today=date(2026, 12, 15), placed=placed)
  assert '이미' in check_order(key=('009410', date(2026, 12, 14), 'first'), **args)
  assert check_order(key=('009410', date(2026, 12, 15), 'first'), **args) is None   # 다른 기준일은 막지 않는다
  assert check_order(key=('005930', date(2026, 12, 14), 'first'), **args) is None   # 다른 종목도 마찬가지
