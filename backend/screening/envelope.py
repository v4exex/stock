# Envelope 하단 근접 표시 (rn/config.py ENVELOPE_*). 순수 함수: 일봉 → 하단 가격 · 예약 매수가가 하단 근처인지
# 하단 = 최근 ENVELOPE_DAYS 거래일 종가 평균 × (1 - ENVELOPE_PCT). 장중 알림은 오늘 현재가가 마지막 종가로 들어온다
from decimal import Decimal

from rn.config import ENVELOPE_DAYS, ENVELOPE_NEAR, ENVELOPE_PCT

def envelope_lower(rows: list[dict], days: int = ENVELOPE_DAYS, pct: Decimal = ENVELOPE_PCT) -> int | None:
  # 일봉이 days개보다 적으면(상장 직후 · 분할 직후) 계산하지 않는다
  if len(rows) < days:
    return None
  average = Decimal(sum(r['stck_clpr'] for r in rows[-days:])) / days
  return int(average * (1 - pct))

def envelope_gap(zone_price: int, lower: int) -> Decimal:
  # 예약 매수가가 하단보다 얼마나 위(+) · 아래(-)인가 (하단 기준 비율)
  return Decimal(zone_price - lower) / lower

def envelope_fields(rows: list[dict], zone_price: int, near: Decimal = ENVELOPE_NEAR) -> dict:
  # 후보 딕셔너리에 붙일 값: env_lower(하단, 없으면 None) · env_near(근접 여부)
  lower = envelope_lower(rows)
  return {'env_lower': lower, 'env_near': lower is not None and abs(envelope_gap(zone_price, lower)) <= near}
