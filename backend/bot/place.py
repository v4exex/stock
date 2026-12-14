# 텔레그램 버튼으로 1차 주문을 내는 순서 (rn기법.md 12절): 검사 → 주문 → 기록 → 안내 글
# 주문 · 기록 · 중복 조회는 인자로 받는다(테스트에서 가짜로 바꿀 수 있게). 실제 연결은 live_first_order
from datetime import date
from typing import Callable

from sqlalchemy.orm import Session

from config import settings
from database import engine
from kis.account import Account, parse_account
from kis.market_hours import now_kst
from kis.order import place_buy, validate_buy
from kis.order_guard import PlacedKey, check_order
from kis.session import Session as KisSession, trading_session
from bot.entry_store import load_placed_keys, save_entry
from bot.open_positions import fetch_open_codes
from rn.config import HOLD_DAYS_DEFAULT, MAX_POSITIONS
from rn.entry import entry_row
from rn.order_plan import has_room

def refused_text(reason: str) -> str:
  return f'주문하지 않았습니다: {reason}'

def rejected_text(error: Exception) -> str:
  return f'주문이 거절되었습니다: {error}'

def unknown_text(error: Exception) -> str:
  # 응답을 못 받았다: 주문이 나갔는지 알 수 없다. 다시 누르면 중복 주문이 될 수 있으니 확인부터 한다
  return f'주문 결과를 확인하지 못했습니다 ({error}). 한투 앱에서 주문 내역을 확인해 주세요. 확인 전에 다시 주문하지 마세요.'

def accepted_text(label: str, found: dict, qty: int, price: int, odno: str) -> str:
  return (f'✅ [{label}] 1차 주문이 접수되었습니다\n{found["name"]} ({found["code"]}) {qty:,}주 @ {price:,}원 '
          f'(지정가 · 금액 {qty * price:,}원)\n주문번호 {odno}')

SAVE_FAILED_TEXT = '⚠️ 주문은 접수되었지만 기록(rn_entries) 저장에 실패했습니다. 이 알림으로는 다시 주문하지 마세요.'

def room_reason(count_open: Callable[[], set[str]]) -> str | None:
  # 보유 + 미체결이 MAX_POSITIONS(3)종목이면 새 1차 주문을 막는다. 조회에 실패하면 모르는 채로 주문하지 않는다
  try:
    codes = count_open()
  except Exception as error:
    return f'보유 · 미체결 종목을 확인하지 못했습니다 ({error})'
  return None if has_room(len(codes)) else f'보유·미체결이 이미 {MAX_POSITIONS}종목이라 새 종목은 주문하지 않습니다'

def first_order(found: dict, as_of: date, price: int, qty: int, *, mode: str, capital: int | None, today: date, kis: KisSession,
                load_placed: Callable[[], set[PlacedKey]], save: Callable[[dict], None], count_open: Callable[[], set[str]],
                place: Callable = place_buy) -> str:
  # 사용자에게 보여 줄 한국어 결과 글을 돌려준다. 접수되었을 때만 기록하고, 기록이 실패해도 주문은 이미 나간 것이다
  code = found['code']
  reason = validate_buy(code, qty, price) or check_order(
    mode=mode, capital=capital, amount=qty * price, key=(code, as_of, 'first'), today=today, placed=load_placed()
  ) or room_reason(count_open)
  if reason:
    return refused_text(reason)
  try:
    account: Account = parse_account(kis.account_no)
  except ValueError as error:
    return refused_text(str(error))
  try:
    order = place(account, code, qty, price, kis.post)
  except RuntimeError as error:   # KIS가 거절 메시지를 준 경우: 주문은 나가지 않았다
    return rejected_text(error)
  except Exception as error:      # 네트워크 끊김 등: 나갔는지 모른다
    return unknown_text(error)
  text = accepted_text(kis.label, found, qty, price, order['odno'])
  try:
    save(entry_row(order=order, ord_dt=today, code=code, as_of=as_of, candidate=found['candidate'], hold_days=HOLD_DAYS_DEFAULT,
                   qty=qty, price=price, trading_mode=mode))
  except Exception:
    return f'{text}\n{SAVE_FAILED_TEXT}'
  return text

def live_first_order(found: dict, as_of: date, price: int, qty: int) -> str:
  # 실제 연결: .env의 TRADING_MODE · TOTAL_CAPITAL, 실전/모의 세션, 실제 DB
  def load_placed() -> set[PlacedKey]:
    with Session(engine) as db:
      return load_placed_keys(db)

  def save(row: dict) -> None:
    with Session(engine) as db, db.begin():
      save_entry(db, row)

  kis = trading_session()
  return first_order(found, as_of, price, qty, mode=settings.TRADING_MODE, capital=settings.TOTAL_CAPITAL, today=now_kst().date(),
                     kis=kis, load_placed=load_placed, save=save, count_open=lambda: fetch_open_codes(kis))
