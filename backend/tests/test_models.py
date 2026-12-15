# DB에 연결하지 않고 테이블 구조만 확인한다
from models import DailyPrice, IndexDailyPrice

# KIS inquire_daily_itemchartprice output2 컬럼 (원주가). 종목코드는 output1의 stck_shrn_iscd
KIS_OUTPUT2 = {
  'stck_bsop_date', 'stck_clpr', 'stck_oprc', 'stck_hgpr', 'stck_lwpr', 'acml_vol', 'acml_tr_pbmn',
  'flng_cls_code', 'prtt_rate', 'mod_yn', 'prdy_vrss_sign', 'prdy_vrss', 'revl_issu_reas',
}

def test_columns_are_kis_names_only():
  assert {c.name for c in DailyPrice.__table__.columns} == KIS_OUTPUT2 | {'stck_shrn_iscd'}

def test_primary_key_is_code_and_date():
  assert [c.name for c in DailyPrice.__table__.primary_key.columns] == ['stck_shrn_iscd', 'stck_bsop_date']

def test_every_column_and_table_has_korean_comment():
  table = DailyPrice.__table__
  assert table.comment
  assert all(c.comment for c in table.columns)

# KIS inquire_daily_indexchartprice output2 컬럼. 업종 코드는 output1의 bstp_cls_code
KIS_INDEX_OUTPUT2 = {
  'stck_bsop_date', 'bstp_nmix_prpr', 'bstp_nmix_oprc', 'bstp_nmix_hgpr', 'bstp_nmix_lwpr', 'acml_vol', 'acml_tr_pbmn', 'mod_yn',
}

def test_index_columns_are_kis_names_only():
  assert {c.name for c in IndexDailyPrice.__table__.columns} == KIS_INDEX_OUTPUT2 | {'bstp_cls_code'}

def test_index_primary_key_is_code_and_date():
  assert [c.name for c in IndexDailyPrice.__table__.primary_key.columns] == ['bstp_cls_code', 'stck_bsop_date']

def test_index_every_column_and_table_has_korean_comment():
  table = IndexDailyPrice.__table__
  assert table.comment
  assert all(c.comment for c in table.columns)

def test_disclosure_primary_key_and_korean_comments():
  from models import Disclosure
  table = Disclosure.__table__
  assert [c.name for c in table.primary_key.columns] == ['cntt_usiq_srno', 'iscd1']
  assert table.comment and all(c.comment for c in table.columns)

def test_rn_entry_table_structure():
  from models import RnEntry
  table = RnEntry.__table__
  assert [c.name for c in table.primary_key.columns] == ['ord_dt', 'odno']
  assert {c.name for c in table.columns} == {'ord_dt', 'odno', 'pdno', 'account_type', 'as_of', 'rn_lower', 'rn_upper', 'zone_price', 'hold_days', 'ord_qty', 'ord_unpr', 'tot_ccld_qty', 'tot_ccld_amt', 'filled_dt'}
  assert table.comment and all(c.comment for c in table.columns)

def test_rn_second_order_table_structure():
  from models import RnSecondOrder
  table = RnSecondOrder.__table__
  assert [c.name for c in table.primary_key.columns] == ['ord_dt', 'odno', 'drop_pct']
  assert {c.name for c in table.columns} == {'ord_dt', 'odno', 'drop_pct', 'ord_rsvn_qty', 'ord_rsvn_unpr', 'rsvn_end_dt', 'rsvn_ord_rcit_dt', 'rsvn_ord_seq', 'tot_ccld_qty', 'tot_ccld_amt', 'cncl_ord_dt'}
  assert {fk.target_fullname for fk in table.foreign_keys} == {'rn_entries.ord_dt', 'rn_entries.odno'}
  assert table.comment and all(c.comment for c in table.columns)

def test_rn_second_order_unknown_result_is_storable():
  # 접수 응답을 못 받은 예약(순번 없음)도 남길 수 있어야 다시 보내지 않는다
  from models import RnSecondOrder
  assert {c.name for c in RnSecondOrder.__table__.columns if c.nullable} == {'rsvn_ord_seq', 'tot_ccld_qty', 'tot_ccld_amt', 'cncl_ord_dt'}
