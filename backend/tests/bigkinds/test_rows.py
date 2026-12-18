# 빅카인즈 엑셀 한 줄 → news 행
from datetime import date

from bigkinds.rows import time_of, to_news_rows

ITEM = {'뉴스 식별자': '02100851.20261218105207001', '일자': '20261218', '언론사': '아주경제', '기고자': '신동근',
        '제목': '[특징주] 한샘, 자사주 매입에 23% 급등', 'URL': 'https://www.ajunews.com/view/1', '기관': '한샘'}

def test_time_from_news_id():
  assert time_of('02100851.20261218105207001') == '105207'
  assert time_of('broken') is None

def test_one_row_per_code():
  rows = to_news_rows(ITEM, ['009240', '000001'])
  assert [r['stck_shrn_iscd'] for r in rows] == ['009240', '000001']
  r = rows[0]
  assert r['source'] == 'bigkinds' and r['source_id'] == '02100851.20261218105207001'
  assert r['data_dt'] == date(2026, 12, 18) and r['data_tm'] == '105207'
  assert r['provider_name'] == '아주경제' and r['kis_code'] is None and r['byline'] == '신동근'

def test_no_codes_or_broken_rows_give_nothing():
  assert to_news_rows(ITEM, []) == []
  assert to_news_rows({**ITEM, '일자': ''}, ['009240']) == []
  assert to_news_rows({**ITEM, '기고자': ''}, ['009240'])[0]['byline'] is None
