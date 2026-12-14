# 주문을 내기 전 안전 검사 (rn기법.md 12절). 검사만 하고 주문은 내지 않는다. 순수 함수
# 통과하면 None, 막으면 사용자에게 보여 줄 한국어 사유를 돌려준다. 실전 키로 PC에서 주문이 나가는 일이라 모두 통과해야만 주문한다
from datetime import date

from rn.order_plan import second_buy_amount

MAX_ALERT_AGE_DAYS = 4   # 알림 기준일이 이보다 오래되면 주문하지 않는다 (주말 · 연휴를 건너 월요일 아침에 금요일 알림을 누르는 것까지는 허용)

PlacedKey = tuple[str, date, str]   # (종목코드, 알림 기준일, 'first' 또는 'second')

def order_limit(capital: int) -> int:
  # 1회 주문 금액 상한 = 한 번에 나갈 수 있는 가장 큰 정상 주문(2차 금액). 가격을 잘못 바꿨을 때를 막는다
  return second_buy_amount(capital)

def check_order(*, mode: str, capital: int | None, amount: int, key: PlacedKey, today: date, placed: set[PlacedKey]) -> str | None:
  code, as_of, kind = key
  if mode not in ('live', 'mock'):
    return "주문이 꺼져 있습니다 (.env의 TRADING_MODE가 live 또는 mock이 아닙니다)"
  if not capital:
    return '원금(TOTAL_CAPITAL)이 설정되지 않아 주문하지 않습니다'
  if amount <= 0:
    return '주문 금액이 0원 이하입니다'
  if amount > order_limit(capital):
    return f'주문 금액 {amount:,}원이 1회 상한 {order_limit(capital):,}원을 넘어 주문하지 않습니다'
  age = (today - as_of).days
  if age < 0 or age > MAX_ALERT_AGE_DAYS:
    return f'알림 기준일 {as_of}이(가) 오늘({today})과 너무 달라 주문하지 않습니다. 새 알림을 받아 주세요'
  if key in placed:
    return f'{code}은(는) {as_of} 알림으로 이미 {"1차" if kind == "first" else "2차"} 주문을 냈습니다'
  return None
