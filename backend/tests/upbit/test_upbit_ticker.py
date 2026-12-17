# 업비트 비트코인 시세(upbit.ticker): 응답 정리 · 실패 시 error. 네트워크 없음
from upbit.ticker import fetch_bitcoin

TICKER = [{'market': 'KRW-BTC', 'trade_price': 61410000.0, 'signed_change_price': 910000.0, 'signed_change_rate': 0.0150413223,
           'change': 'RISE', 'trade_date_kst': '20261217', 'trade_time_kst': '160505', 'opening_price': 1}]
CANDLES = [{'candle_date_time_kst': '2026-12-17T09:00:00', 'trade_price': 61410000.0, 'high_price': 1},
           {'candle_date_time_kst': '2026-12-16T09:00:00', 'trade_price': 60500000.0}]

def test_keeps_upbit_names_and_orders_candles_oldest_first():
  calls = []
  def get(path, params):
    calls.append((path, params))
    return TICKER if path == '/ticker' else CANDLES
  item = fetch_bitcoin(get)
  assert (item['key'], item['source'], item['group']) == ('BTC', 'upbit', '환율·원자재·코인')
  assert item['ticker'] == {'trade_price': 61410000.0, 'signed_change_price': 910000.0, 'signed_change_rate': 0.0150413223,
                            'change': 'RISE', 'trade_date_kst': '20261217', 'trade_time_kst': '160505'}
  assert [c['candle_date_time_kst'][:10] for c in item['candles']] == ['2026-12-16', '2026-12-17']
  assert calls == [('/ticker', {'markets': 'KRW-BTC'}), ('/candles/days', {'market': 'KRW-BTC', 'count': 30})]

def test_failure_becomes_error_text():
  def get(path, params):
    raise RuntimeError('연결 끊김')
  item = fetch_bitcoin(get)
  assert item['error'].startswith('조회 실패') and 'ticker' not in item
