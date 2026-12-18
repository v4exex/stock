# 내 체결(trade_executions)에 기법 꼬리표 붙이기 + 종목 차트의 내 포지션 화면 값 (spec/05-차트.md "내 포지션")
# 체결 줄은 증권사 공통 이름(trade_executions 컬럼)으로 받는다. 한투 응답을 바꾸는 일은 collect/executions.py가 한다
# 어느 기법의 매매인지: 봇이 낸 1차는 주문번호로 확실(bot), 2차 예약 체결 · 매도는 같은 종목 · 날짜 · 가격으로 추정(inferred), 나머지는 모름(None)
# 기법이 늘면 tag_execution에 그 기법의 규칙을 더한다 (지금은 rn뿐)
from rn.config import TAKE_PROFIT_STEPS
from rn.position import expiry_date, target_price

NO_TAG = {'strategy': None, 'how': None}

def avg_price(qty: int | None, amount: int | None) -> int | None:
  return round(amount / qty) if qty and amount else None

def is_second_fill(row: dict, seconds: list[dict]) -> bool:
  # 2차 예약이 체결된 매수: 예약 단가와 같은 주문 단가 · 예약 기간 안
  return any(row['order_price'] == s['ord_rsvn_unpr'] and s['rsvn_ord_rcit_dt'] <= row['ord_dt'] <= s['rsvn_end_dt'] for s in seconds)

def tag_execution(row: dict, entries: list[dict], seconds: list[dict]) -> dict:
  # row: 체결 한 줄(공통 이름). entries · seconds: 같은 계좌 · 같은 종목의 RN 기록 → { strategy, how }
  buy = row['side'] == 'buy'
  if buy and any((e['ord_dt'], e['odno']) == (row['ord_dt'], row['order_id']) for e in entries):
    return {'strategy': 'rn', 'how': 'bot'}
  if buy and is_second_fill(row, seconds):
    return {'strategy': 'rn', 'how': 'inferred'}
  if not buy and any(e['filled_dt'] and e['filled_dt'] <= row['ord_dt'] for e in entries):
    return {'strategy': 'rn', 'how': 'inferred'}
  return NO_TAG

def tag_all(rows: list[dict], entries: list[dict], seconds: list[dict]) -> list[dict]:
  # 여러 종목이 섞인 체결 줄에 꼬리표를 붙인다 (기록은 종목코드 pdno로 나눈다)
  def of(records, code):
    return [r for r in records if r['pdno'] == code]
  return [{**row, **tag_execution(row, of(entries, row['stck_shrn_iscd']), of(seconds, row['stck_shrn_iscd']))} for row in rows]

def marker_label(row: dict) -> str:
  # 차트 마커 글자: 봇 1차 · RN 2차(추정 또는 사용자 지정) · 매도 · 그 밖의 매수
  if row['side'] == 'sell':
    return '매도'
  if row['strategy'] == 'rn':
    return '1차' if row['how'] == 'bot' else '2차'
  return '매수'

def second_view(s: dict) -> dict:
  return {'drop_pct': s['drop_pct'], 'price': s['ord_rsvn_unpr'], 'qty': s['ord_rsvn_qty'], 'end_dt': s['rsvn_end_dt'],
          'cancelled': s['cncl_ord_dt'] is not None, 'filled_qty': s['tot_ccld_qty'] or 0}

def entry_view(entry: dict, seconds: list[dict]) -> dict:
  # 1차 기록 하나: 1차 체결가 · 만기 · 2차 예약
  mine = [s for s in seconds if (s['ord_dt'], s['odno']) == (entry['ord_dt'], entry['odno'])]
  return {
    'ord_dt': entry['ord_dt'], 'odno': entry['odno'], 'rn_lower': entry['rn_lower'], 'rn_upper': entry['rn_upper'],
    'zone_price': entry['zone_price'], 'hold_days': entry['hold_days'], 'filled_dt': entry['filled_dt'],
    'qty': entry['tot_ccld_qty'], 'avg_price': avg_price(entry['tot_ccld_qty'], entry['tot_ccld_amt']),
    'expiry_dt': expiry_date(entry['filled_dt'], entry['hold_days']) if entry['filled_dt'] else None,
    'seconds': [second_view(s) for s in mine],
  }

def holding_of(executions: list[dict]) -> dict | None:
  # 저장된 체결(날짜 · 시각순)을 쌓아 지금 보유: { qty, avg_price, since }. 0주가 되면 새로 시작한다(이동평균). 보유가 없으면 None
  # 체결은 하루 한 번(16:30) 쌓이므로 오늘 매매는 그 뒤에 반영된다. 기록 시작 전부터 들고 있던 주식은 모른다
  qty, cost, since = 0, 0, None
  for e in executions:
    if e['side'] == 'buy':
      since = since if qty > 0 else e['ord_dt']
      qty, cost = qty + e['qty'], cost + e['amount']
    elif qty > 0:
      sold = min(e['qty'], qty)
      qty, cost = qty - sold, cost - cost * sold / qty
  return {'qty': qty, 'avg_price': round(cost / qty), 'since': since} if qty > 0 else None

def holding_view(holding: dict | None, entries: list[dict], steps=TAKE_PROFIT_STEPS) -> dict | None:
  # 보유 중일 때만: 실제 평단 · 수량 + 이 보유를 연 RN 기록이 있으면 익절 참고선(실제 평단 기준)과 그 기록(2차 예약선용)
  if not holding:
    return None
  rn = [e for e in entries if e['filled_dt'] and e['filled_dt'] >= holding['since']]
  entry = rn[-1] if rn else None
  take = [{'pct': float(step * 100), 'price': target_price(holding['avg_price'], step)} for step in steps] if entry else []
  return {**holding, 'take_profits': take, 'entry': {'ord_dt': entry['ord_dt'], 'odno': entry['odno']} if entry else None}

def execution_view(row: dict) -> dict:
  return {'broker': row['broker'], 'ord_dt': row['ord_dt'], 'ord_tmd': row['ord_tmd'], 'order_id': row['order_id'], 'side': row['side'],
          'qty': row['qty'], 'amount': row['amount'], 'avg_price': avg_price(row['qty'], row['amount']),
          'strategy': row['strategy'], 'how': row['how'], 'label': marker_label(row)}

def position_view(entries: list[dict], seconds: list[dict], executions: list[dict]) -> dict:
  # 한 종목의 RN 기록 + 저장된 체결(날짜순) → 화면 값. 평단 · 익절 · 2차 예약선은 holding이 있을 때(보유 중)만 그린다
  return {'entries': [entry_view(e, seconds) for e in entries], 'executions': [execution_view(r) for r in executions],
          'holding': holding_view(holding_of(executions), entries)}
