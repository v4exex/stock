# 대시보드 상단 지수 (spec/02-대시보드-지수.md): 국내 업종 · 해외 지수 · 환율의 현재값과 최근 한 달 일별 값
# 국내는 국내주식업종기간별시세(FHKUP03500100), 해외 지수 · 환율은 해외주식 종목_지수_환율기간별시세(FHKST03030100)
# 두 API 모두 output1(현재) + output2(일별)를 준다. 필드 이름은 API가 준 그대로 넘긴다 (국내 bstp_nmix_* · 해외 ovrs_nmix_*)
from datetime import date, timedelta
from typing import Callable, NamedTuple

from kis.client import kis_get

DOMESTIC = ('/uapi/domestic-stock/v1/quotations/inquire-daily-indexchartprice', 'FHKUP03500100')
OVERSEAS = ('/uapi/overseas-price/v1/quotations/inquire-daily-chartprice', 'FHKST03030100')
DAYS_BACK = 45   # 달력일. 거래일로 한 달 남짓 (미니 차트용)

class MarketIndex(NamedTuple):
  key: str         # 화면에서 쓰는 이름표 (우리 값)
  name: str
  group: str       # 국내 · 미국 · 환율·변동성 (화면 묶음)
  mrkt_div: str    # FID_COND_MRKT_DIV_CODE: U 국내 업종 · N 해외 지수 · X 환율
  iscd: str        # FID_INPUT_ISCD

INDICES = (
  MarketIndex('KOSPI', '코스피', '국내', 'U', '0001'),
  MarketIndex('KOSDAQ', '코스닥', '국내', 'U', '1001'),
  MarketIndex('NASDAQ', '나스닥', '미국', 'N', 'COMP'),
  MarketIndex('SPX', 'S&P 500', '미국', 'N', 'SPX'),
  MarketIndex('DJI', '다우존스', '미국', 'N', '.DJI'),
  MarketIndex('USDKRW', '달러 환율', '환율·변동성', 'X', 'FX@KRW'),
  MarketIndex('VIX', 'VIX', '환율·변동성', 'N', 'VIX'),
)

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

def fetch_index(index: MarketIndex, today: date, get: Get = kis_get) -> dict:
  # 한 지수. 실패해도 다른 지수는 보여 줄 수 있게 오류를 글로 담는다
  head = {'key': index.key, 'name': index.name, 'group': index.group, 'mrkt_div': index.mrkt_div, 'iscd': index.iscd}
  try:
    return {**head, **parse_body(index, get(*request_of(index, today)))}
  except Exception as error:
    return {**head, 'error': f'조회 실패 ({error})'}

def fetch_all(today: date, get: Get = kis_get) -> list[dict]:
  return [fetch_index(index, today, get) for index in INDICES]
