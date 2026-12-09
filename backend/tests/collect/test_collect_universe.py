# 네트워크 · DB 없이: 마스터 파일 해석, 후보 선택, 재시도와 이어받기 흐름만 확인한다
import pytest

from collect import universe as collect_universe
from collect.universe import run, with_throttle_and_retry
from kis.universe import TAIL, parse_line, select_candidates

def _line(market: str, code: str, name: str, group: str, base: int, cap: int) -> bytes:
  tail_len, base_from_end = TAIL[market]
  tail = bytearray(b'N' * tail_len)
  tail[0:3] = f' {group}'.encode()
  tail[-base_from_end:-base_from_end + 9] = f'{base:09d}'.encode()
  tail[-15:-6] = f'{cap:09d}'.encode()
  return f'{code:<9}KR7{code}003'.encode() + name.encode('cp949').ljust(40) + bytes(tail)

def _stock(code='005930', group='ST', base=70000, cap=5000):
  return {'code': code, 'name': '', 'group': group, 'base_price': base, 'market_cap': cap, 'market': 'kospi'}

@pytest.mark.parametrize('market', ['kospi', 'kosdaq'])
def test_parse_line_reads_group_price_and_market_cap(market):
  s = parse_line(_line(market, '000660', '에스케이하이닉스', 'ST', 1234000, 8721900), market)
  assert (s['code'], s['group'], s['base_price'], s['market_cap']) == ('000660', 'ST', 1234000, 8721900)
  assert s['name'] == '에스케이하이닉스'

def test_select_candidates_filters_and_sorts_by_market_cap():
  stocks = [
    _stock('000010', cap=5000), _stock('000020', cap=9000),
    _stock('000030', cap=2999),            # 시총 미달
    _stock('000040', base=1000),           # 1,000원 이하
    _stock('000050', group='EF'),          # ETF
    _stock('000015', cap=9999),            # 우선주 (끝자리 5)
    _stock('000060', cap=8000),            # 제외 목록
  ]
  picked = select_candidates(stocks, exclude={'000060'})
  assert [s['code'] for s in picked] == ['000020', '000010']

def test_retry_then_success_and_final_failure():
  calls = []
  def flaky(code, start, end):
    calls.append(1)
    if len(calls) < 3:
      raise RuntimeError('일시 오류')
    return ['ok']
  assert with_throttle_and_retry(flaky, sleep=lambda s: None)('A', None, None) == ['ok']

  def broken(code, start, end):
    raise RuntimeError('계속 실패')
  with pytest.raises(RuntimeError):
    with_throttle_and_retry(broken, sleep=lambda s: None)('A', None, None)

def test_run_continues_after_failure_and_reports_failed_codes():
  def collect_one(code):
    if code == 'B':
      raise RuntimeError('x')
    return 10
  assert run(['A', 'B', 'C'], collect_one) == ['B']
