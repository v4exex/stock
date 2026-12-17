# 네트워크 없이: 보유가 3종목에 차면 새 종목의 미체결 매수를 취소하고, 취소 · 실패한 주문은 다시 건드리지 않는다
import asyncio
from datetime import datetime

from bot.auto_cancel import auto_cancel_loop, cancel_all, cancel_text, check_once
from bot.fill_alert import FillMemory
from kis.market_hours import KST

HELD = [{'pdno': '005930', 'prdt_name': '삼성전자'}, {'pdno': '251270', 'prdt_name': '넷마블'}, {'pdno': '000660', 'prdt_name': 'SK하이닉스'}]

def pending(odno: str, code: str = '035720') -> dict:
  return {'ord_dt': '20261217', 'pdno': code, 'prdt_name': '카카오', 'odno': odno, 'ord_orgno': '06010', 'sll_buy_dvsn_cd_name': '현금매수', 'cncl_yn': '',
          'ord_qty': 10, 'tot_ccld_qty': 0, 'rmn_qty': 10, 'ord_unpr': 50_000}

class Kis:
  label, account_no, post = '모의투자', '12345678-01', staticmethod(lambda *a: {})

def patch_fetch(monkeypatch, holdings, orders):
  monkeypatch.setattr('bot.auto_cancel.fetch_holdings', lambda account, kis: holdings)
  monkeypatch.setattr('bot.auto_cancel.fetch_today_orders', lambda account, kis: orders)

def test_cancel_all_continues_after_a_failure():
  def cancel(account, orgno, odno, post):
    if odno == '2':
      raise RuntimeError('거절')
  done, failed = cancel_all(None, [pending('1'), pending('2'), pending('3')], None, cancel)
  assert [o['odno'] for o in done] == ['1', '3'] and [o['odno'] for o, _ in failed] == ['2']

def test_check_once_cancels_new_code_orders_when_holdings_are_full(monkeypatch):
  patch_fetch(monkeypatch, HELD, [pending('1'), pending('2', code='005930')])
  cancelled, handled = [], set()
  text = check_once(Kis, handled, cancel=lambda account, orgno, odno, post: cancelled.append(odno))
  assert cancelled == ['1'] and handled == {'1'}   # 이미 보유한 삼성전자의 미체결(2)은 남긴다
  assert '3종목' in text and '삼성전자' in text and '카카오' in text and '주문번호 1' in text

def test_check_once_does_nothing_below_the_limit(monkeypatch):
  patch_fetch(monkeypatch, HELD[:2], [pending('1')])
  assert check_once(Kis, set(), cancel=lambda *a: (_ for _ in ()).throw(AssertionError('취소하면 안 된다'))) is None

def test_handled_orders_are_not_cancelled_or_reported_again(monkeypatch):
  patch_fetch(monkeypatch, HELD, [pending('1')])
  def broken(account, orgno, odno, post):
    raise RuntimeError('취소 거절')
  handled = set()
  first = check_once(Kis, handled, cancel=broken)
  assert '취소하지 못했습니다' in first and '취소 거절' in first
  assert check_once(Kis, handled, cancel=broken) is None   # 같은 실패를 1분마다 알리지 않는다

def test_check_once_reports_fills_from_the_same_order_list(monkeypatch):
  memory = FillMemory()
  orders = [pending('1')]
  patch_fetch(monkeypatch, HELD[:2], orders)
  assert check_once(Kis, set(), fills=memory) is None                    # 첫 조회는 기준값
  orders[0] = {**pending('1'), 'tot_ccld_qty': 4, 'tot_ccld_amt': 200_000, 'rmn_qty': 6, 'ord_dt': '20261217'}
  patch_fetch(monkeypatch, HELD[:2], orders)
  text = check_once(Kis, set(), fills=memory)
  assert '💰 [모의투자] 체결' in text and '카카오 (035720) 매수 4주 체결' in text and '취소' not in text

def test_cancel_text_lists_done_and_failed():
  text = cancel_text('모의투자', HELD, [pending('1')], [(pending('2'), RuntimeError('거절'))])
  assert '취소했습니다' in text and '직접 취소' in text

def test_loop_checks_only_while_market_is_open_and_survives_errors():
  sent, calls = [], []
  def check():
    calls.append(1)
    if len(calls) == 1:
      raise RuntimeError('조회 오류')
    return '취소했습니다'
  async def send(text):
    sent.append(text)
  ticks = iter([True, True, False, True])   # 열림 · 열림 · 닫힘 · 열림(여기서 멈춘다)
  async def sleep(_):
    pass
  def is_open(now):
    try:
      return next(ticks)
    except StopIteration:
      raise asyncio.CancelledError
  try:
    asyncio.run(auto_cancel_loop(send, check, is_open=is_open, now=lambda: datetime(2026, 12, 15, tzinfo=KST), sleep=sleep))
  except asyncio.CancelledError:
    pass
  assert len(calls) == 3 and sent == ['취소했습니다', '취소했습니다']

def run_loop_ticks(ticks, check_at_start):
  calls = []
  def check():
    calls.append(1)
  ticks = iter(ticks)
  async def sleep(_):
    pass
  def is_open(now):
    try:
      return next(ticks)
    except StopIteration:
      raise asyncio.CancelledError
  async def send(text):
    pass
  try:
    asyncio.run(auto_cancel_loop(send, check, is_open=is_open, now=lambda: datetime(2026, 12, 15, 8, 45, tzinfo=KST), sleep=sleep,
                                 check_at_start=check_at_start))
  except asyncio.CancelledError:
    pass
  return len(calls)

def test_check_at_start_runs_once_before_market_opens():
  # 08:45에 켜면 바로 한 번(기준값) → 닫힘 → 열림에서 한 번
  assert run_loop_ticks([False, False, True], check_at_start=True) == 2
  assert run_loop_ticks([False, False, True], check_at_start=False) == 1
  # 장중에 켜면 시작 확인을 따로 하지 않는다 (반복의 첫 확인이 곧바로 돈다)
  assert run_loop_ticks([True, True], check_at_start=True) == 1
