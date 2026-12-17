# 보유가 한도(3종목)에 차면 체결되지 않은 새 종목의 매수 주문을 자동으로 취소한다 (rn기법.md 9 · 12절)
# 취소는 주문을 거두는 일이라 자동으로 하고, 한 뒤에는 텔레그램으로 알린다. 새 주문은 이 모듈이 절대 내지 않는다
# 장중에 1분마다 잔고 + 오늘 주문을 조회한다 (auto_cancel_loop). 취소는 거래소 기본값(KRX)으로 보낸다 — 우리가 낸 주문이 KRX라서다
# 같은 조회로 장중 체결 알림도 한다 (bot.fill_alert): 체결 수량이 늘어난 주문만 알린다
import asyncio
from datetime import datetime
from typing import Callable

from bot.fill_alert import FillMemory, check_fills
from bot.open_positions import fetch_holdings, fetch_today_orders
from kis.account import Account, parse_account
from kis.market_hours import is_market_open, now_kst
from kis.order import cancel_order
from kis.session import Session, trading_session
from rn.config import MAX_POSITIONS
from rn.positions import excess_pending_buys

INTERVAL_SECONDS = 60

def cancel_all(account: Account, targets: list[dict], post: Callable, cancel: Callable = cancel_order) -> tuple[list[dict], list[tuple[dict, Exception]]]:
  # 하나가 실패해도 나머지는 계속 취소한다. (취소된 주문, (실패한 주문, 오류))
  done, failed = [], []
  for order in targets:
    try:
      cancel(account, order['ord_orgno'], order['odno'], post)
      done.append(order)
    except Exception as error:
      failed.append((order, error))
  return done, failed

def order_text(order: dict) -> str:
  return f"{order['prdt_name']} ({order['pdno']}) {order.get('rmn_qty', 0):,}주 @{order.get('ord_unpr', 0):,}원 · 주문번호 {order['odno']}"

def cancel_text(label: str, holdings: list[dict], done: list[dict], failed: list[tuple[dict, Exception]]) -> str:
  names = ', '.join(h.get('prdt_name') or h['pdno'] for h in holdings)
  lines = [f'🛑 [{label}] 보유가 {len(holdings)}종목({names})이 되어 한도 {MAX_POSITIONS}종목에 찼습니다']
  if done:
    lines += ['체결되지 않은 새 종목의 매수 주문을 취소했습니다:'] + [f'· {order_text(o)}' for o in done]
  if failed:
    lines += ['⚠️ 취소하지 못했습니다. 한투 앱에서 직접 취소해 주세요:'] + [f'· {order_text(o)} ({e})' for o, e in failed]
  return '\n'.join(lines)

def cancel_excess(kis: Session, account: Account, holdings: list[dict], orders: list[dict], handled: set[str], cancel: Callable) -> str | None:
  # 취소했거나 실패해서 알린 주문은 handled에 적어 두고 다시 건드리지 않는다 (같은 실패를 1분마다 알리지 않게). 취소할 것이 없으면 None
  targets = [o for o in excess_pending_buys(holdings, orders) if o['odno'] not in handled]
  if not targets:
    return None
  done, failed = cancel_all(account, targets, kis.post, cancel)
  handled.update(o['odno'] for o in done)
  handled.update(o['odno'] for o, _ in failed)
  return cancel_text(kis.label, holdings, done, failed)

def check_once(kis: Session, handled: set[str], cancel: Callable = cancel_order, fills: FillMemory | None = None) -> str | None:
  # 잔고 + 오늘 주문을 한 번 조회해 (1) 늘어난 체결을 알리고 (2) 한도를 넘는 미체결 매수를 취소한다. 알릴 것이 없으면 None
  account = parse_account(kis.account_no)
  holdings = fetch_holdings(account, kis)
  orders = fetch_today_orders(account, kis)
  texts = [check_fills(kis.label, orders, fills) if fills else None, cancel_excess(kis, account, holdings, orders, handled, cancel)]
  return '\n\n'.join(t for t in texts if t) or None

def make_live_check() -> Callable[[], str | None]:
  # 실제 연결: .env의 TRADING_MODE에 맞는 실전/모의 세션. 켜 있는 동안 handled · 체결 기억을 유지한다
  handled: set[str] = set()
  fills = FillMemory()
  return lambda: check_once(trading_session(), handled, fills=fills)

async def run_check(send: Callable, check: Callable[[], str | None]) -> None:
  # 한 번 실패해도(조회 오류 등) 반복은 계속한다. 알릴 것이 있으면 send로 보낸다
  try:
    text = await asyncio.to_thread(check)
    if text:
      await send(text)
  except Exception as error:
    print(f'자동 취소 · 체결 확인 실패: {error}', flush=True)

async def auto_cancel_loop(send: Callable, check: Callable[[], str | None], interval: float = INTERVAL_SECONDS,
                           is_open: Callable[[datetime], bool] = is_market_open, now: Callable[[], datetime] = now_kst,
                           sleep: Callable = asyncio.sleep, check_at_start: bool = False) -> None:
  # 장중에만 확인한다. check_at_start면 켜자마자 장 시간과 상관없이 한 번 확인한다:
  # 체결 알림의 기준값을 켠 시각에 잡아야, 장 시작 전에 켜도 09:00 시가 체결을 기준값에 묻지 않고 알린다
  if check_at_start and not is_open(now()):
    await run_check(send, check)
  while True:
    if is_open(now()):
      await run_check(send, check)
    await sleep(interval)
