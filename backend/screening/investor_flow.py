# 후보에 직전 수급(외국인 · 기관계 순매수 대금)을 붙이고, 수급 필터로 거른다. 수급은 collect.investor로 받아 둔 DB 값이다 (읽기만 함)
# 체결일 '이전' 거래일 값만 쓴다 (백테스트와 같은 규칙). 확정 일봉 알림은 다음 거래일이 체결일이라 기준일 당일까지, 장중 알림은 오늘 이전까지 본다
from bisect import bisect_left
from collections import defaultdict
from datetime import date, timedelta
from typing import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from database import engine
from models import InvestorDailyTrade
from rn.config import INVESTOR_BOTH_DAYS, INVESTOR_FILTER_DAYS

Flow = tuple[list, list, list]   # (날짜 오름차순, 외국인 대금, 기관계 대금). 대금은 백만 원 단위
Pair = tuple[int, int]           # (외국인 합, 기관계 합)

CONDITIONS: dict[str, Callable[[int, int], bool]] = {
  '합계>0': lambda f, o: f + o > 0,    # 외국인 + 기관계 합이 매수 우위
  '양매수': lambda f, o: f > 0 and o > 0,
}

def load_flows(session: Session, codes: list[str] | None = None, since: date | None = None, before: date | None = None) -> dict[str, Flow]:
  # 종목별 수급. 없는 날은 0으로 본다. codes · since · before로 범위를 줄일 수 있다 (before는 그 날짜 미만)
  rows = defaultdict(lambda: ([], [], []))
  query = select(InvestorDailyTrade).order_by(InvestorDailyTrade.stck_shrn_iscd, InvestorDailyTrade.stck_bsop_date)
  if codes is not None:
    query = query.where(InvestorDailyTrade.stck_shrn_iscd.in_(codes))
  if since:
    query = query.where(InvestorDailyTrade.stck_bsop_date >= since)
  if before:
    query = query.where(InvestorDailyTrade.stck_bsop_date < before)
  for r in session.scalars(query):
    days, frgn, orgn = rows[r.stck_shrn_iscd]
    days.append(r.stck_bsop_date)
    frgn.append(r.frgn_ntby_tr_pbmn)
    orgn.append(r.orgn_ntby_tr_pbmn)
  return dict(rows)

def flow_before(flow: Flow | None, day, window: int) -> Pair | None:
  # day 이전(당일 제외) 거래일 window개의 (외국인 합, 기관계 합). 수급 데이터가 없는 종목은 None
  if not flow:
    return None
  days, frgn, orgn = flow
  end = bisect_left(days, day)
  if not end:
    return None
  start = max(0, end - window)
  return sum(frgn[start:end]), sum(orgn[start:end])

def attach_flow(found: list[dict], flows: dict[str, Flow], before: date) -> list[dict]:
  # 후보마다 'flow5'(직전 필터 기간 (외국인 합, 기관계 합) 또는 None)와 'both10'(양매수 여부 또는 None)을 더한 새 딕셔너리들
  out = []
  for f in found:
    flow = flows.get(f['code'])
    filt, both = flow_before(flow, before, INVESTOR_FILTER_DAYS), flow_before(flow, before, INVESTOR_BOTH_DAYS)
    out.append({**f, 'flow5': filt, 'both10': CONDITIONS['양매수'](*both) if both else None})
  return out

def passes_filter(found: dict) -> bool:
  # 수급 합이 0 이하이면 거른다. 수급 데이터가 없는 종목은 판단할 수 없어 남긴다 (알림에 수급 없음으로 보인다)
  pair = found.get('flow5')
  return pair is None or CONDITIONS['합계>0'](*pair)

def with_investor_flow(found: list[dict], before: date) -> tuple[list[dict], int]:
  # (수급 필터를 통과한 후보들(양매수 표시 포함), 걸러낸 개수). 순서는 그대로 둔다
  if not found:
    return found, 0
  since = before - timedelta(days=60)   # 10거래일을 채우고도 남는 달력일
  with Session(engine) as session:
    flows = load_flows(session, [f['code'] for f in found], since, before)
  attached = attach_flow(found, flows, before)
  kept = [f for f in attached if passes_filter(f)]
  return kept, len(attached) - len(kept)
