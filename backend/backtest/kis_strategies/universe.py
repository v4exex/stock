# 유니버스 필터를 종목당 한 번에 계산한다 (비교 백테스트). 순수 함수
# rn/universe_at.apply_universe와 같은 기준(rn기법.md 5절: 시총 근사 · 종가 · 1,500억 거래대금 횟수)이다. 그쪽은 후보마다 일봉 전체를 훑어
# 신호가 매일 나는 단순 전략(후보 수십만 건)에는 너무 느리다. 같은 결과인지는 tests/backtest/test_kis_universe.py가 확인한다
from bisect import bisect_right
from datetime import timedelta

from kis.universe import BIG_MARKET_CAP, MIN_MARKET_CAP, MIN_PRICE
from rn.config import VOLUME_LOOKBACK_DAYS, VOLUME_MIN_COUNT, VOLUME_THRESHOLD

def passes_universe(cap_now: float, rows: list[dict]) -> list[bool]:
  # rows의 각 날짜(as_of)에 그 종목이 유니버스를 통과하는가. cap_now(억 원)는 마지막 종가 시점의 시총
  if not rows:
    return []
  dates = [r['stck_bsop_date'] for r in rows]
  big = [0]   # big[i] = 앞 i개 일봉 중 거래대금이 기준 이상인 날 수
  for r in rows:
    big.append(big[-1] + (r['acml_tr_pbmn'] >= VOLUME_THRESHOLD))
  last = rows[-1]['stck_clpr']
  out = []
  for i, r in enumerate(rows):
    cap = cap_now * r['stck_clpr'] / last
    if r['stck_clpr'] <= MIN_PRICE or cap < MIN_MARKET_CAP:
      out.append(False)
    elif cap >= BIG_MARKET_CAP:
      out.append(True)
    else:
      first = bisect_right(dates, dates[i] - timedelta(days=VOLUME_LOOKBACK_DAYS))
      out.append(big[i + 1] - big[first] >= VOLUME_MIN_COUNT)
  return out
