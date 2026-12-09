# KIS 국내주식기간별시세(일봉, 원주가) → daily_prices 행. 한 번 호출에 최대 100건이라 기간을 나눠 받는다
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Callable

from kis_client import kis_get

PATH = '/uapi/domestic-stock/v1/quotations/inquire-daily-itemchartprice'
TR_ID = 'FHKST03010100'
PAGE_SIZE = 100

INT_COLUMNS = ('stck_oprc', 'stck_hgpr', 'stck_lwpr', 'stck_clpr', 'acml_vol', 'acml_tr_pbmn')
TEXT_COLUMNS = ('flng_cls_code', 'mod_yn', 'prdy_vrss_sign', 'revl_issu_reas')

def _yyyymmdd(d: date) -> str:
  return d.strftime('%Y%m%d')

def to_row(code: str, item: dict) -> dict:
  # API 값을 컬럼 이름 그대로 옮기고 숫자만 변환한다. 빈 문자열은 None
  row = {
    'stck_shrn_iscd': code,
    'stck_bsop_date': datetime.strptime(item['stck_bsop_date'], '%Y%m%d').date(),
    'prdy_vrss': int(item['prdy_vrss']) if item.get('prdy_vrss') else None,
    'prtt_rate': Decimal(item['prtt_rate']) if item.get('prtt_rate') else None,
  }
  row.update({c: int(item[c]) for c in INT_COLUMNS})
  row.update({c: item.get(c) or None for c in TEXT_COLUMNS})
  return row

def parse_rows(code: str, output2: list[dict]) -> list[dict]:
  # 날짜가 빈 행(응답 끝의 빈 항목)은 버린다
  return [to_row(code, item) for item in output2 if item.get('stck_bsop_date')]

def fetch_page(code: str, start: date, end: date) -> list[dict]:
  body = kis_get(PATH, TR_ID, {
    'FID_COND_MRKT_DIV_CODE': 'J',
    'FID_INPUT_ISCD': code,
    'FID_INPUT_DATE_1': _yyyymmdd(start),
    'FID_INPUT_DATE_2': _yyyymmdd(end),
    'FID_PERIOD_DIV_CODE': 'D',
    'FID_ORG_ADJ_PRC': '1',
  })
  return parse_rows(code, body['output2'])

def fetch_range(
  code: str,
  start: date,
  end: date,
  fetch: Callable[[str, date, date], list[dict]] = fetch_page,
  page_size: int = PAGE_SIZE,
) -> list[dict]:
  # 최신 쪽부터 page_size건씩 받아 start까지 거슬러 올라간다. 오래된 날짜순으로 돌려준다 (업종 지수는 한 번에 50건이라 page_size를 바꿔 쓴다)
  rows: list[dict] = []
  page_end = end
  while page_end >= start:
    page = fetch(code, start, page_end)
    if not page:
      break
    rows.extend(page)
    oldest = min(r['stck_bsop_date'] for r in page)
    if len(page) < page_size or oldest <= start:
      break
    page_end = oldest - timedelta(days=1)
  return sorted((r for r in rows if r['stck_bsop_date'] >= start), key=lambda r: r['stck_bsop_date'])
