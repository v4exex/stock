# news · news_providers 저장의 순수 함수 (DB 없이)
from datetime import date

from collect.news import to_news_row
from collect.news_store import missing_providers, name_key, to_news_values, unique_rows

KIS_ROW = {'cntt_usiq_srno': '20261215000123', 'iscd1': '005930', 'news_ofer_entp_code': '8', 'data_dt': date(2026, 12, 15),
           'data_tm': '091200', 'hts_pbnt_titl_cntt': '[특징주] 삼성전자 강세', 'news_lrdv_code': 'H1', 'dorg': '아시아 경제'}

def test_name_key_ignores_spaces():
  assert name_key('아시아 경제') == name_key('아시아경제') == '아시아경제'

def test_kis_row_to_news_row():
  assert to_news_row(KIS_ROW) == {
    'source': 'kis', 'source_id': '20261215000123', 'stck_shrn_iscd': '005930', 'data_dt': date(2026, 12, 15),
    'data_tm': '091200', 'title': '[특징주] 삼성전자 강세', 'provider_name': '아시아 경제', 'kis_code': '8',
  }

def test_missing_providers_skips_known_and_space_variants():
  rows = [{'provider_name': '아시아경제', 'kis_code': None}, {'provider_name': '뉴스핌', 'kis_code': '9'},
          {'provider_name': '뉴스 핌', 'kis_code': None}, {'provider_name': None}]
  assert missing_providers(rows, {'아시아경제': 1}) == {'뉴스핌': {'name': '뉴스핌', 'kis_code': '9'}}

def test_to_news_values_maps_provider_and_fills_missing_columns():
  values = to_news_values(to_news_row(KIS_ROW), {'아시아경제': 7})
  assert values['provider_id'] == 7 and values['byline'] is None and values['url'] is None
  assert 'provider_name' not in values and 'kis_code' not in values

def test_unique_rows_keeps_last_of_same_item():
  a = {'source': 'kis', 'source_id': '1', 'stck_shrn_iscd': '005930', 'title': '앞'}
  b = {**a, 'title': '뒤'}
  c = {**a, 'stck_shrn_iscd': '000660'}
  assert unique_rows([a, b, c]) == [b, c]
