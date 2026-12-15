# 장 마감 시각과 "확정된 일봉" 판단. 장중 반쪽 봉이 확정 봉처럼 쓰이는 것을 막는다. 순수 함수 (시간대 패키지 없이 KST 고정)
from datetime import date, datetime, time, timedelta, timezone

KST = timezone(timedelta(hours=9))
MARKET_CLOSE = time(15, 30)  # 정규장 마감. 이 시각 전에는 오늘 일봉이 확정되지 않았다

def now_kst() -> datetime:
  return datetime.now(KST)

def last_closed_date(now: datetime) -> date:
  # 마지막으로 확정된 거래일의 상한(달력일). 마감 후면 오늘, 마감 전이면 어제. 휴일에는 일봉이 없어 상한으로만 쓴다
  local = now.astimezone(KST)
  return local.date() if local.time() >= MARKET_CLOSE else local.date() - timedelta(days=1)

def confirmed_rows(rows: list[dict], cutoff: date) -> list[dict]:
  return [r for r in rows if r['stck_bsop_date'] <= cutoff]

MARKET_OPEN = time(9, 0)

def is_market_open(now: datetime) -> bool:
  # 정규장(평일 09:00~15:30)인가. 공휴일은 알 수 없어 평일이면 연다 (공휴일에는 조회해도 주문이 없을 뿐이다)
  local = now.astimezone(KST)
  return local.weekday() < 5 and MARKET_OPEN <= local.time() < MARKET_CLOSE
