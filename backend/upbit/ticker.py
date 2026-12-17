# 업비트 공개 시세 (키 없음): 비트코인 원화 현재가와 최근 한 달 일봉 (spec/02-대시보드-지수.md). 한투에 비트코인이 없어서 쓴다
# 필드 이름은 업비트 응답 그대로 넘긴다 (ticker: trade_price · signed_change_price · signed_change_rate · change, 일봉: candle_date_time_kst · trade_price)
from typing import Callable

import httpx

BASE_URL = 'https://api.upbit.com/v1'
MARKET = 'KRW-BTC'
CANDLE_COUNT = 30
TICKER_FIELDS = ('trade_price', 'signed_change_price', 'signed_change_rate', 'change', 'trade_date_kst', 'trade_time_kst')

Get = Callable[[str, dict], object]

def upbit_get(path: str, params: dict) -> object:
  res = httpx.get(f'{BASE_URL}{path}', params=params, timeout=10)
  res.raise_for_status()
  return res.json()

def parse(ticker: list[dict], candles: list[dict]) -> dict:
  # 일봉은 최신이 맨 앞으로 오므로 오래된 날짜순으로 뒤집는다
  return {
    'ticker': {f: ticker[0].get(f) for f in TICKER_FIELDS},
    'candles': [{'candle_date_time_kst': c['candle_date_time_kst'], 'trade_price': c['trade_price']} for c in reversed(candles)],
  }

def fetch_bitcoin(get: Get = upbit_get) -> dict:
  # 대시보드 지수 목록과 같은 머리(key · name · group)를 붙인다. 실패하면 error 글만
  head = {'key': 'BTC', 'name': '비트코인', 'group': '환율·원자재·코인', 'source': 'upbit', 'market': MARKET}
  try:
    return {**head, **parse(get('/ticker', {'markets': MARKET}), get('/candles/days', {'market': MARKET, 'count': CANDLE_COUNT}))}
  except Exception as error:
    return {**head, 'error': f'조회 실패 ({error})'}
