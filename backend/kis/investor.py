# KIS 종목별 투자자매매동향(일별) → investor_daily_trades 행. 날짜를 하나 주면 그 날짜까지 최근 30거래일이 온다
# 외국인 · 기관계 · 개인의 순매수 수량 · 대금 6개만 쓴다. 컬럼 이름 · 값은 API 그대로, 숫자만 변환한다
from datetime import date, datetime
from typing import Callable

from kis.client import kis_get
from kis.daily import fetch_range as fetch_range_paged

PATH = '/uapi/domestic-stock/v1/quotations/investor-trade-by-stock-daily'
TR_ID = 'FHPTJ04160001'
PAGE_SIZE = 30

INT_COLUMNS = ('frgn_ntby_qty', 'orgn_ntby_qty', 'prsn_ntby_qty', 'frgn_ntby_tr_pbmn', 'orgn_ntby_tr_pbmn', 'prsn_ntby_tr_pbmn')

def to_row(code: str, item: dict) -> dict:
  row = {'stck_shrn_iscd': code, 'stck_bsop_date': datetime.strptime(item['stck_bsop_date'], '%Y%m%d').date()}
  row.update({c: int(item[c]) if item.get(c) else 0 for c in INT_COLUMNS})
  return row

def parse_rows(code: str, output2: list[dict]) -> list[dict]:
  # 날짜가 빈 행은 버린다. 값이 모두 0인 행은 여기서 버리지 않는다: 페이지가 30건 미만이면 끝으로 보는 페이징이 흐트러진다
  return [to_row(code, item) for item in output2 if item.get('stck_bsop_date')]

def has_trades(row: dict) -> bool:
  # 여섯 값이 하나라도 0이 아니면 실제 수급이 있는 날이다 (상장 전 · 거래정지 · 미제공은 모두 0으로 온다)
  return any(row[c] != 0 for c in INT_COLUMNS)

def fetch_page(code: str, start: date, end: date) -> list[dict]:
  # API는 end까지 최근 30거래일을 준다. start는 쓰지 않는다 (fetch_range가 start 아래 행을 잘라 낸다)
  body = kis_get(PATH, TR_ID, {
    'FID_COND_MRKT_DIV_CODE': 'J',
    'FID_INPUT_ISCD': code,
    'FID_INPUT_DATE_1': end.strftime('%Y%m%d'),
    'FID_ORG_ADJ_PRC': '',
    'FID_ETC_CLS_CODE': '',
  })
  return parse_rows(code, body['output2'])

def fetch_range(code: str, start: date, end: date, fetch: Callable[[str, date, date], list[dict]] = fetch_page) -> list[dict]:
  # 최신 쪽부터 30건씩 받아 start까지 거슬러 올라간다. 오래된 날짜순. 값이 모두 0인 날은 걸러 돌려준다
  rows = fetch_range_paged(code, start, end, fetch=fetch, page_size=PAGE_SIZE)
  return [r for r in rows if has_trades(r)]
