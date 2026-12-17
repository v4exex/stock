# 대시보드 상단 지수 (spec/02-대시보드-지수.md): 국내 업종 · 해외 지수 · 환율의 현재값과 최근 한 달 일별 값
# 국내는 국내주식업종기간별시세(FHKUP03500100), 해외 지수 · 환율은 해외주식 종목_지수_환율기간별시세(FHKST03030100)
# 두 API 모두 output1(현재) + output2(일별)를 준다. 필드 이름은 API가 준 그대로 넘긴다 (국내 bstp_nmix_* · 해외 ovrs_nmix_*)
import time
from datetime import date, timedelta
from typing import Callable, NamedTuple

from kis.client import kis_get

DOMESTIC = ('/uapi/domestic-stock/v1/quotations/inquire-daily-indexchartprice', 'FHKUP03500100')
OVERSEAS = ('/uapi/overseas-price/v1/quotations/inquire-daily-chartprice', 'FHKST03030100')
DAYS_BACK = 45   # 달력일. 거래일로 한 달 남짓 (미니 차트용)

# 한투 초당 호출 제한: 같은 앱 키를 서버 봇과 함께 쓰므로 연달아 부르면 가끔 한 건이 거절된다 (collect/universe.py와 같은 방식)
CALL_INTERVAL = 0.12   # 호출 사이 쉬는 초
RETRIES = 3
RETRY_WAIT = 0.5       # 실패하면 0.5초 · 1초 쉬고 다시

def polite(get: Callable, sleep: Callable[[float], None] = time.sleep) -> Callable:
  # 호출마다 잠깐 쉬고, 실패하면 간격을 늘려 다시 시도한다. 마지막 시도도 실패하면 오류를 던진다
  def call(path: str, tr_id: str, params: dict) -> dict:
    for attempt in range(RETRIES):
      sleep(CALL_INTERVAL)
      try:
        return get(path, tr_id, params)
      except Exception:
        if attempt == RETRIES - 1:
          raise
        sleep(RETRY_WAIT * (attempt + 1))
  return call

class MarketIndex(NamedTuple):
  key: str         # 화면에서 쓰는 이름표 (우리 값)
  name: str
  group: str       # 국내 · 미국 · 환율·원자재·코인 (화면 묶음)
  mrkt_div: str    # FID_COND_MRKT_DIV_CODE: U 국내 업종 · N 해외 지수 · X 환율
  iscd: str        # FID_INPUT_ISCD

INDICES = (
  MarketIndex('KOSPI', '코스피', '국내', 'U', '0001'),
  MarketIndex('KOSDAQ', '코스닥', '국내', 'U', '1001'),
  MarketIndex('NASDAQ', '나스닥', '미국', 'N', 'COMP'),
  MarketIndex('NDX', '나스닥 100', '미국', 'N', 'NDX'),
  MarketIndex('SPX', 'S&P 500', '미국', 'N', 'SPX'),
  MarketIndex('DJI', '다우존스', '미국', 'N', '.DJI'),
  MarketIndex('USDKRW', '달러 환율', '환율·원자재·코인', 'X', 'FX@KRW'),
  MarketIndex('GOLD', '금 (달러/온스)', '환율·원자재·코인', 'N', 'NYGOLD'),   # COMEX 뉴욕 금. 한투 해외지수 마스터(frgn_code.mst)의 상품 항목
  MarketIndex('VIX', 'VIX', '환율·원자재·코인', 'N', 'VIX'),
)

# 코스피 · 코스닥 투자자별 순매수 (시장별 투자자매매동향(일별) FHPTJ04040000). 오늘 행이 맨 앞에 온다. 대금은 백만 원 단위
INVESTOR = ('/uapi/domestic-stock/v1/quotations/inquire-investor-daily-by-market', 'FHPTJ04040000')
INVESTOR_MARKET = {'0001': 'KSP', '1001': 'KSQ'}
INVESTOR_FIELDS = ('stck_bsop_date', 'prsn_ntby_tr_pbmn', 'frgn_ntby_tr_pbmn', 'orgn_ntby_tr_pbmn')

# output1에서 넘길 필드 (국내 · 해외 이름이 다르다)
DOMESTIC_FIELDS = ('bstp_nmix_prpr', 'bstp_nmix_prdy_vrss', 'bstp_nmix_prdy_ctrt', 'prdy_vrss_sign')
OVERSEAS_FIELDS = ('ovrs_nmix_prpr', 'ovrs_nmix_prdy_vrss', 'prdy_ctrt', 'prdy_vrss_sign')

Get = Callable[[str, str, dict], dict]

def is_domestic(index: MarketIndex) -> bool:
  return index.mrkt_div == 'U'

def request_of(index: MarketIndex, today: date) -> tuple[str, str, dict]:
  path, tr_id = DOMESTIC if is_domestic(index) else OVERSEAS
  return path, tr_id, {
    'FID_COND_MRKT_DIV_CODE': index.mrkt_div,
    'FID_INPUT_ISCD': index.iscd,
    'FID_INPUT_DATE_1': (today - timedelta(days=DAYS_BACK)).strftime('%Y%m%d'),
    'FID_INPUT_DATE_2': today.strftime('%Y%m%d'),
    'FID_PERIOD_DIV_CODE': 'D',
  }

def parse_body(index: MarketIndex, body: dict) -> dict:
  # output1은 고른 필드만, output2는 (날짜, 종가)만 오래된 날짜순. 날짜가 빈 행은 버린다
  fields = DOMESTIC_FIELDS if is_domestic(index) else OVERSEAS_FIELDS
  price = fields[0]
  output1 = body.get('output1') or {}
  daily = [r for r in body.get('output2') or [] if r.get('stck_bsop_date')]
  return {
    'output1': {f: output1.get(f) for f in fields},
    'output2': [{'stck_bsop_date': r['stck_bsop_date'], price: r[price]} for r in reversed(daily)],
  }

def investor_request(index: MarketIndex, today: date) -> tuple[str, str, dict]:
  day = today.strftime('%Y%m%d')
  return *INVESTOR, {
    'FID_COND_MRKT_DIV_CODE': 'U', 'FID_INPUT_ISCD': index.iscd, 'FID_INPUT_DATE_1': day,
    'FID_INPUT_ISCD_1': INVESTOR_MARKET[index.iscd], 'FID_INPUT_DATE_2': day, 'FID_INPUT_ISCD_2': index.iscd,
  }

def parse_investor(body: dict) -> dict | None:
  # 가장 최근 거래일 한 행에서 개인 · 외국인 · 기관계 순매수 대금만. 없으면 None
  rows = [r for r in body.get('output') or [] if r.get('stck_bsop_date')]
  return {f: rows[0].get(f) for f in INVESTOR_FIELDS} if rows else None

def investor_of(index: MarketIndex, today: date, get: Get) -> dict:
  # 국내 지수에만 붙인다. 수급만 실패하면 지수는 그대로 보이고 investor_error만 담는다
  if index.iscd not in INVESTOR_MARKET:
    return {}
  try:
    return {'investor': parse_investor(get(*investor_request(index, today)))}
  except Exception as error:
    return {'investor_error': f'수급 조회 실패 ({error})'}

def fetch_index(index: MarketIndex, today: date, get: Get = kis_get) -> dict:
  # 한 지수. 실패해도 다른 지수는 보여 줄 수 있게 오류를 글로 담는다
  head = {'key': index.key, 'name': index.name, 'group': index.group, 'mrkt_div': index.mrkt_div, 'iscd': index.iscd}
  try:
    return {**head, **parse_body(index, get(*request_of(index, today))), **investor_of(index, today, get)}
  except Exception as error:
    return {**head, 'error': f'조회 실패 ({error})'}

def fetch_all(today: date, get: Get = kis_get, sleep: Callable[[float], None] = time.sleep) -> list[dict]:
  # 모든 지수. 한투 호출은 polite로 감싸 초당 제한에 걸려도 다시 시도한다
  call = polite(get, sleep)
  return [fetch_index(index, today, call) for index in INDICES]
