# 종목 차트의 내 포지션 (admin 전용, spec/05-차트.md): rn_entries · rn_second_orders와 한투 체결 조회를 대조한다
# 체결은 DB에 저장하지 않고 차트를 열 때마다 한투에서 받는다 (rn기법.md 12절 [사용자, 2026-12-17])
# 어느 기법의 매매인지: 봇이 낸 1차는 주문번호로 확실(bot), 2차 예약 체결 · 매도는 같은 종목 · 날짜 · 가격으로 추정(inferred), 나머지는 모름(None)
# 기법이 늘면 tag_execution에 그 기법의 규칙을 더한다 (지금은 rn뿐)
from datetime import date, datetime, timedelta

from rn.config import TAKE_PROFIT_STEPS
from rn.position import expiry_date, target_price

INNER_DAYS = 89   # 한투 '3개월 이내' 조회로 볼 날 수. 이보다 오래된 날은 '3개월 이전' 조회로 받는다
SELL, BUY = '01', '02'   # 한투 sll_buy_dvsn_cd

def query_periods(start: date, today: date) -> list[tuple[date, date, bool]]:
  # (시작, 끝, 3개월 이전 조회인가). 오래된 구간부터
  cut = today - timedelta(days=INNER_DAYS)
  inner = [(max(start, cut), today, False)]
  return ([(start, cut - timedelta(days=1), True)] if start < cut else []) + inner

def avg_price(qty: int | None, amount: int | None) -> int | None:
  return round(amount / qty) if qty and amount else None

def ymd(text: str) -> date:
  return datetime.strptime(text, '%Y%m%d').date()

def execution_row(order: dict) -> dict:
  # 한투 체결조회 한 줄 → 화면용 (날짜는 date, 매수 · 매도는 buy · sell)
  qty, amount = order.get('tot_ccld_qty', 0), order.get('tot_ccld_amt', 0)
  return {
    'ord_dt': ymd(order['ord_dt']), 'ord_tmd': order.get('ord_tmd', ''), 'odno': order['odno'],
    'side': 'sell' if order.get('sll_buy_dvsn_cd') == SELL else 'buy',
    'qty': qty, 'amount': amount, 'avg_price': avg_price(qty, amount), 'ord_unpr': order.get('ord_unpr', 0),
  }

def is_second_fill(row: dict, seconds: list[dict]) -> bool:
  # 2차 예약이 체결된 매수: 예약 단가와 같은 주문 단가 · 예약 기간 안
  return any(row['ord_unpr'] == s['ord_rsvn_unpr'] and s['rsvn_ord_rcit_dt'] <= row['ord_dt'] <= s['rsvn_end_dt'] for s in seconds)

def tag_execution(row: dict, entries: list[dict], seconds: list[dict]) -> dict:
  # → { strategy, how, label }. label은 차트 마커 글자
  if row['side'] == 'buy' and any((e['ord_dt'], e['odno']) == (row['ord_dt'], row['odno']) for e in entries):
    return {'strategy': 'rn', 'how': 'bot', 'label': '1차'}
  if row['side'] == 'buy' and is_second_fill(row, seconds):
    return {'strategy': 'rn', 'how': 'inferred', 'label': '2차'}
  if row['side'] == 'sell' and any(e['filled_dt'] and e['filled_dt'] <= row['ord_dt'] for e in entries):
    return {'strategy': 'rn', 'how': 'inferred', 'label': '매도'}
  return {'strategy': None, 'how': None, 'label': '매도' if row['side'] == 'sell' else '매수'}

def second_view(s: dict) -> dict:
  return {'drop_pct': s['drop_pct'], 'price': s['ord_rsvn_unpr'], 'qty': s['ord_rsvn_qty'], 'end_dt': s['rsvn_end_dt'],
          'cancelled': s['cncl_ord_dt'] is not None, 'filled_qty': s['tot_ccld_qty'] or 0}

def entry_view(entry: dict, seconds: list[dict], steps=TAKE_PROFIT_STEPS) -> dict:
  # 1차 기록 하나: 평단 · 만기 · 익절 참고선(1차 평단 기준) · 2차 예약
  avg = avg_price(entry['tot_ccld_qty'], entry['tot_ccld_amt'])
  mine = [s for s in seconds if (s['ord_dt'], s['odno']) == (entry['ord_dt'], entry['odno'])]
  return {
    'ord_dt': entry['ord_dt'], 'odno': entry['odno'], 'rn_lower': entry['rn_lower'], 'rn_upper': entry['rn_upper'],
    'zone_price': entry['zone_price'], 'hold_days': entry['hold_days'], 'filled_dt': entry['filled_dt'],
    'qty': entry['tot_ccld_qty'], 'avg_price': avg,
    'expiry_dt': expiry_date(entry['filled_dt'], entry['hold_days']) if entry['filled_dt'] else None,
    'take_profits': [{'pct': float(step * 100), 'price': target_price(avg, step)} for step in steps] if avg else [],
    'seconds': [second_view(s) for s in mine],
  }

def position_view(entries: list[dict], seconds: list[dict], orders: list[dict]) -> dict:
  # 한투 체결 줄들(여러 구간을 합친 것)을 날짜순으로 정리하고 기법 꼬리표를 붙인다. 체결 0인 줄은 뺀다
  rows = sorted((execution_row(o) for o in orders if o.get('tot_ccld_qty')), key=lambda r: (r['ord_dt'], r['ord_tmd']))
  return {
    'entries': [entry_view(e, seconds) for e in entries],
    'executions': [{**r, **tag_execution(r, entries, seconds)} for r in rows],
  }
