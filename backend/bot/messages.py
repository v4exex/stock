# 텔레그램 후보 알림 메시지 만들기 (rn기법.md 7절 · 12절). 텔레그램 라이브러리 없이 글자와 버튼 정보만 만드는 순수 함수
# 버튼 콜백 데이터는 '동작:종목코드:기준일' (64바이트 제한 안). 같은 종목 · 같은 날 중복 주문을 막는 키로도 쓴다
from datetime import date
from typing import NamedTuple

from rn.config import INVESTOR_FILTER_DAYS
from rn.order_plan import first_buy_amount, plan_order

DISCLAIMER = '이 기법의 조건에 맞는 종목이며, 상승을 보장하지 않습니다'
ACTIONS = ('order', 'price', 'confirm', 'reset')  # confirm · reset은 가격 바꾸기 확인 단계의 버튼. 건너뛰기는 없다: 안 누르면 아무 일도 없고, 신호가 난 선은 반등 전까지 매일 다시 알리므로 눌러도 효과가 없다

class Button(NamedTuple):
  text: str
  data: str

class Message(NamedTuple):
  text: str
  buttons: list[list[Button]]  # 줄마다 버튼 목록

def callback_data(action: str, code: str, as_of: date) -> str:
  return f'{action}:{code}:{as_of.isoformat()}'

def parse_callback(data: str) -> tuple[str, str, date]:
  # 모르는 동작이나 형식이면 ValueError
  action, code, day = data.split(':')
  if action not in ACTIONS:
    raise ValueError(f'알 수 없는 동작: {action}')
  return action, code, date.fromisoformat(day)

def format_market_cap(market_cap: int) -> str:
  # 마스터 파일 시총은 억 원 단위
  return f'{market_cap / 10000:.1f}조' if market_cap >= 10000 else f'{market_cap:,}억'

def _distance_text(candidate) -> str:
  pct = abs(candidate.distance)
  if candidate.below:
    return f'이미 매수가 아래 (예약가보다 {pct:.1%} 낮음)'
  return f'예약가까지 {pct:.1%} 하락 필요'

MAX_BAD_NEWS_LINES = 3  # 한 종목 경고에 보여 줄 공시 수 (나머지는 건수만)

def bad_news_lines(found: dict) -> list[str]:
  # 최근 악재 공시 경고. 없으면 빈 목록. 전략 규칙이 아니라 사람이 판단하라는 표시다
  items = found.get('bad_news') or []
  if not items:
    return []
  shown = [f'· {b.day:%m-%d} [{b.kind}] {b.title[:40]}' for b in items[:MAX_BAD_NEWS_LINES]]
  more = [f'· 외 {len(items) - MAX_BAD_NEWS_LINES}건'] if len(items) > MAX_BAD_NEWS_LINES else []
  return [f'⚠️ 최근 악재 공시 {len(items)}건'] + shown + more

def _eok(million: int) -> str:
  # 백만 원 단위 → 억 원 (소수 한 자리)
  return f'{million / 100:+,.1f}억'

def flow_lines(found: dict) -> list[str]:
  # 직전 수급 표시. 양매수(직전 10거래일 외국인 · 기관계 모두 순매수)면 강조한다. 수급 필터는 이미 통과한 후보다
  pair = found.get('flow5')
  if pair is None:
    return ['수급: 데이터 없음'] if 'flow5' in found else []
  both = ['🔥 양매수 (직전 10거래일 외국인 · 기관 모두 순매수)'] if found.get('both10') else []
  return both + [f'수급 직전 {INVESTOR_FILTER_DAYS}거래일: 외국인 {_eok(pair[0])} · 기관 {_eok(pair[1])}']

def envelope_lines(found: dict) -> list[str]:
  # Envelope(20,20) 하단 근접일 때만 한 줄 (rn/config.py ENVELOPE_*). 참고 표시다
  if not found.get('env_near'):
    return []
  lower = found['env_lower']
  gap = (found['candidate'].zone_price - lower) / lower
  return [f'📉 엔벨로프(20,20) 하단 근접: 하단 {lower:,}원 · 예약가와 {gap:+.1%}']

def first_order_lines(found: dict, capital: int | None) -> list[str]:
  # 예약 매수가 기준 1차 예상 금액 · 수량. 원금(TOTAL_CAPITAL)이 없으면 보여 주지 않는다. 주문이 아니라 안내다
  if not capital:
    return []
  plan = plan_order(found['candidate'].zone_price, first_buy_amount(capital))
  if plan.quantity == 0:
    return [f'1차 예상: {plan.skip_reason}']
  return [f'1차 예상 {plan.amount:,}원 · {plan.quantity:,}주 (예약가 기준)']

def candidate_text(found: dict, live: bool = False, capital: int | None = None) -> str:
  c = found['candidate']
  price_label = '현재가' if live else '종가'
  return '\n'.join([
    f'📌 {found["name"]} ({found["code"]})',
    f'{price_label} {found["close"]:,}원 · 시총 {format_market_cap(found["market_cap"])}',
    f'RN선 {c.lower:,}원 (상단 {c.upper:,}원)',
    f'예약 매수가 {c.zone_price:,}원 — {_distance_text(c)}',
    *envelope_lines(found),
    *first_order_lines(found, capital),
    *flow_lines(found),
    f'상단 -4% 터치 시작 {found["days_since_touch"]}일 전 · 1,500억 거래대금 {found["big_volume_days"]}회',
    *bad_news_lines(found),
  ])

def candidate_buttons(code: str, as_of: date, can_order: bool = True) -> list[list[Button]]:
  # 종목 수가 MAX_POSITIONS(3)만큼 차면(9절) 새 1차 후보에는 주문 버튼을 주지 않는다
  first = [Button('✅ 주문', callback_data('order', code, as_of))] if can_order else []
  return [first + [Button('✏️ 가격 바꾸기', callback_data('price', code, as_of))]]

def header_text(count: int, as_of: date, live: bool = False, excluded: int = 0, title: str | None = None) -> str:
  title = title or (f'장중 현재가 기준 {as_of} (확정 아님)' if live else f'{as_of} 마감 기준 내일 후보')
  body = f'후보 {count}개' if count else '조건에 맞는 후보가 없습니다'
  if excluded:
    body += f' (수급 필터로 {excluded}개 제외)'
  return f'{title}\n{body}\n{DISCLAIMER}'

def build_messages(found: list[dict], as_of: date, live: bool = False, can_order: bool = True, capital: int | None = None, excluded: int = 0,
                   title: str | None = None) -> list[Message]:
  # 첫 메시지는 요약, 이어서 종목마다 한 메시지(버튼이 종목별이라). 한 메시지가 텔레그램 길이 제한을 넘지 않는다
  header = Message(header_text(len(found), as_of, live, excluded, title), [])
  return [header] + [
    Message(candidate_text(f, live, capital), candidate_buttons(f['code'], as_of, can_order)) for f in found
  ]

def price_change_text(zone_price: int, price: int, floored_from, plan) -> str:
  # 가격을 바꾼 뒤 확인받는 메시지 (12절). 2차 가격은 1차의 실제 체결가 기준이다 (9절)
  gap = (price - zone_price) / zone_price
  lines = [
    f'입력 가격 {floored_from:,}원 → 호가 단위로 내림 {price:,}원' if floored_from is not None else f'주문 가격 {price:,}원',
    f'원래 예약가 {zone_price:,}원 대비 {gap:+.1%}',
  ]
  if plan.skip_reason:
    lines.append(f'⚠️ {plan.skip_reason}')
  else:
    lines.append(f'수량 {plan.quantity:,}주 · 금액 {plan.amount:,}원')
    if plan.reduced:
      lines.append('(주문 가능 현금이 모자라 목표 금액보다 줄였습니다)')
  lines.append('2차 매수가는 1차 실제 체결가 기준입니다.')
  return '\n'.join(lines)

def confirm_buttons(code: str, as_of: date, can_confirm: bool = True) -> list[list[Button]]:
  # 수량이 1주 미만이면 주문 확인 버튼 없이 원래 가격으로 돌아가기만 둔다
  confirm = [Button('✅ 이 가격으로 주문', callback_data('confirm', code, as_of))] if can_confirm else []
  return [confirm + [Button('↩️ 원래 가격', callback_data('reset', code, as_of))]]
