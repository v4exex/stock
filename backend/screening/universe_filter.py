# 유니버스 최종 필터 (rn기법.md 5절). 마스터 파일 후보(시총 · 기준가 통과)에 DB 일봉의 종가 · 거래대금 조건을 적용한다. 순수 함수
# 1순위 대형주(시총 10조 이상): 종가 > 1,000원이면 거래대금 조건 면제
# 2순위 중소형주(3,000억 ~ 10조 미만): 종가 > 1,000원 + 최근 365일 안에 일 거래대금 1,500억 이상인 날이 1회 이상
from datetime import date, timedelta

from kis.universe import BIG_MARKET_CAP, MIN_MARKET_CAP, MIN_PRICE
from rn.config import VOLUME_LOOKBACK_DAYS, VOLUME_MIN_COUNT, VOLUME_THRESHOLD

Row = dict

def big_volume_days(
  rows: list[Row], as_of: date,
  lookback=VOLUME_LOOKBACK_DAYS, threshold=VOLUME_THRESHOLD,
) -> int:
  # as_of 포함 최근 lookback일(달력일) 안에서 거래대금이 threshold 이상인 날 수
  start = as_of - timedelta(days=lookback)
  return sum(1 for r in rows if start < r['stck_bsop_date'] <= as_of and r['acml_tr_pbmn'] >= threshold)

def last_close(rows: list[Row], as_of: date) -> int | None:
  past = [r for r in rows if r['stck_bsop_date'] <= as_of]
  return max(past, key=lambda r: r['stck_bsop_date'])['stck_clpr'] if past else None

def tier(stock: dict, rows: list[Row], as_of: date, min_count=VOLUME_MIN_COUNT) -> str | None:
  # 'large'(대형) · 'mid'(중소형) · None(제외). stock['market_cap']은 억 원
  close = last_close(rows, as_of)
  if close is None or close <= MIN_PRICE or stock['market_cap'] < MIN_MARKET_CAP:
    return None
  if stock['market_cap'] >= BIG_MARKET_CAP:
    return 'large'
  return 'mid' if big_volume_days(rows, as_of) >= min_count else None

def select_universe(
  stocks: list[dict], rows_by_code: dict[str, list[Row]], as_of: date, min_count=VOLUME_MIN_COUNT,
) -> list[dict]:
  # 통과한 종목에 'tier'와 'big_volume_days'(7절 화면용)를 붙여 시총 큰 순으로 돌려준다
  picked = []
  for s in stocks:
    rows = rows_by_code.get(s['code'], [])
    t = tier(s, rows, as_of, min_count)
    if t:
      picked.append({**s, 'tier': t, 'big_volume_days': big_volume_days(rows, as_of)})
  return sorted(picked, key=lambda s: -s['market_cap'])
