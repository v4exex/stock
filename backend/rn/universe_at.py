# 신호일 시점의 유니버스 필터 (rn기법.md 5절, 백테스트용). 순수 함수
# 과거 시가총액은 저장된 데이터가 없어 근사한다: 주식수가 지금과 같았다고 보고 시총 ∝ 종가 (유상증자 · 감자가 있으면 오차가 생긴다)
from datetime import date, timedelta

from rn.portfolio import Candidate
from screening.universe_filter import last_close, tier

def market_cap_at(cap_now: float, rows: list[dict], day: date) -> float | None:
  # cap_now(억 원)는 rows의 마지막 종가 시점의 시총이다. day 이하의 가장 가까운 종가가 없으면 None
  if not rows:
    return None
  then = last_close(rows, day)
  return None if not then else cap_now * then / rows[-1]['stck_clpr']

def tier_at(cap_now: float, rows: list[dict], day: date) -> str | None:
  # day 기준 'large' · 'mid' · None(제외). day 당일 일봉까지 본다
  cap = market_cap_at(cap_now, rows, day)
  return None if cap is None else tier({'market_cap': cap}, rows, day)

def apply_universe(candidates: list[Candidate], caps: dict[str, float]) -> list[Candidate]:
  # 신호일 전날 기준으로 유니버스 조건을 통과한 후보만 남기고 tier를 붙인다 (주문은 전날 종가 기준 알림으로 나가기 때문)
  # caps에 없는 종목은 시총을 알 수 없어 뺀다
  kept = []
  for cand in candidates:
    if cand.code not in caps:
      continue
    t = tier_at(caps[cand.code], cand.rows, cand.entry.date - timedelta(days=1))
    if t:
      kept.append(cand._replace(tier=t))
  return kept
