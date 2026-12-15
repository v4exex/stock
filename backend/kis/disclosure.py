# KIS 종합 시황/공시(제목) → disclosures 행. 종목마다 최신 공시부터 40건씩 과거로 거슬러 받는다
# 뉴스 제공 업체 코드를 공시 코드로 고정해 기사를 뺀다. 공시는 둘로 나뉜다: F(거래소 공시, 코스피) · G(코스닥 공시). 종목마다 둘 다 조회한다. 커서는 마지막 행의 날짜 · 시각이라 페이지 끝 1건이 겹친다(저장할 때 일련번호로 덮는다)
from datetime import date, datetime
from typing import Callable

from kis.client import kis_get

PATH = '/uapi/domestic-stock/v1/quotations/news-title'
TR_ID = 'FHKST01011800'
PAGE_SIZE = 40
DISCLOSURE_CODES = ('F', 'G')

COLUMNS = ('cntt_usiq_srno', 'news_ofer_entp_code', 'data_tm', 'hts_pbnt_titl_cntt', 'news_lrdv_code', 'dorg')

def to_row(code: str, item: dict) -> dict:
  # API 값을 컬럼 이름 그대로 옮긴다. 종목코드는 조회한 코드를 iscd1로 둔다
  row = {c: item.get(c) or None for c in COLUMNS}
  row.update({'iscd1': code, 'data_dt': datetime.strptime(item['data_dt'], '%Y%m%d').date()})
  return row

def is_valid_date(text: str) -> bool:
  # API가 가끔 깨진 날짜를 준다 (두산에너빌리티 뉴스에서 '60;20230'을 확인했다)
  try:
    datetime.strptime(text, '%Y%m%d')
    return True
  except ValueError:
    return False

def parse_rows(code: str, output: list[dict]) -> list[dict]:
  # 일련번호 · 제목이 비거나 날짜가 비었거나 깨졌으면 버린다 (코스닥 공시에 제목이 빈 건이 있고, 제목이 없으면 악재 판정을 못 한다)
  return [to_row(code, item) for item in output
          if item.get('cntt_usiq_srno') and item.get('hts_pbnt_titl_cntt') and is_valid_date(item.get('data_dt') or '')]

def fetch_page(code: str, day: date | None = None, time: str = '', entp: str = 'F') -> list[dict]:
  # day 이하(그날은 time 이전)의 공시를 최신순으로 최대 40건. day가 None이면 가장 최근부터
  body = kis_get(PATH, TR_ID, {
    'FID_NEWS_OFER_ENTP_CODE': entp,
    'FID_COND_MRKT_CLS_CODE': '',
    'FID_INPUT_ISCD': code,
    'FID_TITL_CNTT': '',
    'FID_INPUT_DATE_1': day.strftime('%Y%m%d') if day else '',
    'FID_INPUT_HOUR_1': time,
    'FID_RANK_SORT_CLS_CODE': '',
    'FID_INPUT_SRNO': '',
  })
  return parse_rows(code, body.get('output') or [])

def page_fetcher(entp: str) -> Callable[[str, date | None, str], list[dict]]:
  # 제공처 코드를 고정한 (code, day, time) 조회 함수. fetch_range · 재시도 래퍼가 이 모양을 받는다
  return lambda code, day=None, time='': fetch_page(code, day, time, entp)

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
