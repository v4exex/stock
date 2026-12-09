# KIS 종합 시황/공시(제목) → disclosures 행. 종목마다 최신 공시부터 40건씩 과거로 거슬러 받는다
# 뉴스 제공 업체 코드를 F(거래소 공시)로 고정해 기사를 뺀다. 커서는 마지막 행의 날짜 · 시각이라 페이지 끝 1건이 겹친다(저장할 때 일련번호로 덮는다)
from datetime import date, datetime
from typing import Callable

from kis.client import kis_get

PATH = '/uapi/domestic-stock/v1/quotations/news-title'
TR_ID = 'FHKST01011800'
PAGE_SIZE = 40
DISCLOSURE_CODE = 'F'

COLUMNS = ('cntt_usiq_srno', 'news_ofer_entp_code', 'data_tm', 'hts_pbnt_titl_cntt', 'news_lrdv_code', 'dorg')

def to_row(code: str, item: dict) -> dict:
  # API 값을 컬럼 이름 그대로 옮긴다. 종목코드는 조회한 코드를 iscd1로 둔다
  row = {c: item.get(c) or None for c in COLUMNS}
  row.update({'iscd1': code, 'data_dt': datetime.strptime(item['data_dt'], '%Y%m%d').date()})
  return row

def parse_rows(code: str, output: list[dict]) -> list[dict]:
  return [to_row(code, item) for item in output if item.get('cntt_usiq_srno') and item.get('data_dt')]

def fetch_page(code: str, day: date | None = None, time: str = '') -> list[dict]:
  # day 이하(그날은 time 이전)의 공시를 최신순으로 최대 40건. day가 None이면 가장 최근부터
  body = kis_get(PATH, TR_ID, {
    'FID_NEWS_OFER_ENTP_CODE': DISCLOSURE_CODE,
    'FID_COND_MRKT_CLS_CODE': '',
    'FID_INPUT_ISCD': code,
    'FID_TITL_CNTT': '',
    'FID_INPUT_DATE_1': day.strftime('%Y%m%d') if day else '',
    'FID_INPUT_HOUR_1': time,
    'FID_RANK_SORT_CLS_CODE': '',
    'FID_INPUT_SRNO': '',
  })
  return parse_rows(code, body.get('output') or [])

def _cursor(page: list[dict]) -> tuple[date, str]:
  last = page[-1]
  return last['data_dt'], last['data_tm'] or ''

def fetch_range(code: str, start: date, fetch: Callable[[str, date | None, str], list[dict]] = fetch_page) -> list[dict]:
  # start 이후의 공시를 모두 받는다 (최신순). 페이지가 40건보다 적거나, start보다 오래됐거나, 새 공시가 없으면 멈춘다
  seen: dict[str, dict] = {}
  day, time = None, ''
  while True:
    page = fetch(code, day, time)
    fresh = [r for r in page if r['cntt_usiq_srno'] not in seen]
    seen.update((r['cntt_usiq_srno'], r) for r in fresh)
    if len(page) < PAGE_SIZE or not fresh or page[-1]['data_dt'] < start:
      break
    day, time = _cursor(page)
  return [r for r in seen.values() if r['data_dt'] >= start]
