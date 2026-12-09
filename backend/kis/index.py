# KIS 국내주식업종기간별시세(일봉) → index_daily_prices 행. 한 번 호출에 최대 50건이라 기간을 나눠 받는다
from datetime import date, datetime
from decimal import Decimal
from typing import Callable

from kis.client import kis_get
from kis.daily import fetch_range as fetch_range_paged

PATH = '/uapi/domestic-stock/v1/quotations/inquire-daily-indexchartprice'
TR_ID = 'FHKUP03500100'
PAGE_SIZE = 50
INDEX_CODES = ('0001', '1001', '2001')  # 코스피 종합 · 코스닥 종합 · 코스피200

PRICE_COLUMNS = ('bstp_nmix_oprc', 'bstp_nmix_hgpr', 'bstp_nmix_lwpr', 'bstp_nmix_prpr')
INT_COLUMNS = ('acml_vol', 'acml_tr_pbmn')

def to_row(code: str, item: dict) -> dict:
  # API 값을 컬럼 이름 그대로 옮기고 숫자만 변환한다. 업종 코드는 요청한 코드를 bstp_cls_code로 붙인다
  row = {
    'bstp_cls_code': code,
    'stck_bsop_date': datetime.strptime(item['stck_bsop_date'], '%Y%m%d').date(),
    'mod_yn': item.get('mod_yn') or None,
  }
  row.update({c: Decimal(item[c]) for c in PRICE_COLUMNS})
  row.update({c: int(item[c]) for c in INT_COLUMNS})
  return row

def parse_rows(code: str, output2: list[dict]) -> list[dict]:
  # 날짜가 빈 행(응답 끝의 빈 항목)은 버린다
  return [to_row(code, item) for item in output2 if item.get('stck_bsop_date')]

def fetch_page(code: str, start: date, end: date) -> list[dict]:
  body = kis_get(PATH, TR_ID, {
    'FID_COND_MRKT_DIV_CODE': 'U',
    'FID_INPUT_ISCD': code,
    'FID_INPUT_DATE_1': start.strftime('%Y%m%d'),
    'FID_INPUT_DATE_2': end.strftime('%Y%m%d'),
    'FID_PERIOD_DIV_CODE': 'D',
  })
  return parse_rows(code, body['output2'])

def fetch_range(code: str, start: date, end: date, fetch: Callable[[str, date, date], list[dict]] = fetch_page) -> list[dict]:
  # 최신 쪽부터 50건씩 받아 start까지 거슬러 올라간다. 오래된 날짜순
  return fetch_range_paged(code, start, end, fetch=fetch, page_size=PAGE_SIZE)
