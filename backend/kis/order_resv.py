# KIS 주식예약주문(기간예약) 매수 · 조회 · 취소. 실전 전용 — 모의 서버는 예약주문을 지원하지 않는다 (rn기법.md 12절)
# 기간예약: 종료일까지 매 영업일 미체결 수량이 지정가로 다시 나간다. 한투가 처리 결과를 알려 주지 않으므로 조회로 확인해야 한다
# 사용: uv run python -m kis.order_resv buy 종목코드 가격 수량 종료일(YYYYMMDD)   (TRADING_MODE=live 일 때만, 15:40 ~ 다음 영업일 07:30)
#       uv run python -m kis.order_resv list [종목코드]      취소되지 않은 예약 내역
#       uv run python -m kis.order_resv cancel 예약순번
# 응답 컬럼 이름은 API가 준 그대로(소문자). 숫자만 변환한다
import sys
from datetime import date, datetime, timedelta

from config import settings
from kis.account import Account, parse_account
from kis.client import kis_get, kis_post
from kis.market_hours import is_resv_open, now_kst
from kis.order import LIMIT_ORDER, Get, Post, validate_buy
from kis.order_guard import check_order
from kis.session import Session, trading_session

RESV_PATH = '/uapi/domestic-stock/v1/trading/order-resv'
RESV_TR_ID = 'CTSC0008U'
RESV_LIST_PATH = '/uapi/domestic-stock/v1/trading/order-resv-ccnl'
RESV_LIST_TR_ID = 'CTSC0004R'
RESV_CANCEL_PATH = '/uapi/domestic-stock/v1/trading/order-resv-rvsecncl'
RESV_CANCEL_TR_ID = 'CTSC0009U'

BUY = '02'
CASH = '10'
MAX_RESV_DAYS = 30   # 예약 종료일은 접수일부터 달력일로 최대 30일

RESV_TEXT = ('rsvn_ord_seq', 'rsvn_ord_ord_dt', 'rsvn_ord_rcit_dt', 'rsvn_end_dt', 'pdno', 'kor_item_shtn_name', 'sll_buy_dvsn_cd',
             'ord_dvsn_name', 'odno', 'prcs_rslt', 'rjct_rson2', 'cncl_ord_dt')
RESV_INTS = ('ord_rsvn_qty', 'ord_rsvn_unpr', 'tot_ccld_qty', 'tot_ccld_amt')

def _lower(item: dict) -> dict:
  return {k.lower(): v for k, v in item.items()}

def resv_buy_body(account: Account, code: str, qty: int, price: int, end: date) -> dict:
  return {'CANO': account.cano, 'ACNT_PRDT_CD': account.acnt_prdt_cd, 'PDNO': code, 'ORD_QTY': str(qty), 'ORD_UNPR': str(price),
          'SLL_BUY_DVSN_CD': BUY, 'ORD_DVSN_CD': LIMIT_ORDER, 'ORD_OBJT_CBLC_DVSN_CD': CASH, 'RSVN_ORD_END_DT': f'{end:%Y%m%d}'}

def validate_end(end: date, today: date) -> str | None:
  if today < end <= today + timedelta(days=MAX_RESV_DAYS):
    return None
  return f'예약 종료일은 내일부터 {MAX_RESV_DAYS}일 안이어야 합니다: {end}'

def place_resv_buy(account: Account, code: str, qty: int, price: int, end: date, post: Post = kis_post) -> dict:
  # 지정가 기간예약 매수 한 건. 접수되면 {'rsvn_ord_seq'}. 거절이면 RuntimeError(KIS 메시지)
  return _lower(post(RESV_PATH, RESV_TR_ID, resv_buy_body(account, code, qty, price, end))['output'])

def to_resv(item: dict) -> dict:
  row = {c: item.get(c, '') for c in RESV_TEXT}
  row.update({c: int(item[c]) for c in RESV_INTS if item.get(c) not in (None, '')})
  return row

def fetch_resv_orders(account: Account, start: date, end: date, code: str = '', get: Get = kis_get) -> list[dict]:
  # start ~ end의 취소되지 않은 예약. 한 번에 최대 20건이고 연속조회는 하지 않는다 (3종목 × 3분할 = 최대 9건)
  body = get(RESV_LIST_PATH, RESV_LIST_TR_ID, {
    'RSVN_ORD_ORD_DT': f'{start:%Y%m%d}', 'RSVN_ORD_END_DT': f'{end:%Y%m%d}', 'RSVN_ORD_SEQ': '', 'TMNL_MDIA_KIND_CD': '00',
    'CANO': account.cano, 'ACNT_PRDT_CD': account.acnt_prdt_cd, 'PRCS_DVSN_CD': '0', 'CNCL_YN': 'Y', 'PDNO': code,
    'SLL_BUY_DVSN_CD': '', 'CTX_AREA_FK200': '', 'CTX_AREA_NK200': '',
  })
  return [to_resv(_lower(i)) for i in body.get('output') or []]

def fetch_recent_resv(account: Account, today: date, code: str = '', get: Get = kis_get) -> list[dict]:
  # 아직 살아 있을 수 있는 예약: 최근 MAX_RESV_DAYS일. 장 마감 뒤 낸 예약은 주문일이 다음 영업일로 잡힐 수 있어 앞으로 며칠도 본다
  return fetch_resv_orders(account, today - timedelta(days=MAX_RESV_DAYS + 1), today + timedelta(days=7), code, get)

def resv_cancel_body(account: Account, resv: dict) -> dict:
  # 조직번호는 조회 응답에 없고, 비워 보내도 취소된다 (2026-12-16 실전 확인)
  return {'CANO': account.cano, 'ACNT_PRDT_CD': account.acnt_prdt_cd, 'RSVN_ORD_SEQ': resv['rsvn_ord_seq'],
          'RSVN_ORD_ORGNO': '', 'RSVN_ORD_ORD_DT': resv['rsvn_ord_ord_dt']}

def cancel_resv(account: Account, resv: dict, post: Post = kis_post) -> dict:
  # 이미 일반주문으로 나간 오늘 몫은 취소되지 않는다. 다음 영업일부터의 예약만 사라진다
  # 성공이면 {'nrml_prcs_yn': 'Y'}. 응답이 와도 Y가 아니면 취소되지 않은 것으로 본다
  result = _lower(post(RESV_CANCEL_PATH, RESV_CANCEL_TR_ID, resv_cancel_body(account, resv)).get('output') or {})
  if result.get('nrml_prcs_yn') != 'Y':
    raise RuntimeError(f'예약 취소가 정상 처리되지 않았습니다: {result}')
  return result

def find_resv(orders: list[dict], seq: str) -> dict | None:
  # 순번 앞의 0은 무시하고 비교한다
  return next((o for o in orders if o['rsvn_ord_seq'].lstrip('0') == seq.lstrip('0')), None)

def resv_line(o: dict) -> str:
  reason = f" ({o['rjct_rson2']})" if o['rjct_rson2'].strip() else ''
  return (f"예약순번 {o['rsvn_ord_seq']} · {o['pdno']} {o['kor_item_shtn_name']} · {'매수' if o['sll_buy_dvsn_cd'] == BUY else '매도'} "
          f"{o.get('ord_rsvn_qty', 0):,}주 @{o.get('ord_rsvn_unpr', 0):,}원 · 체결 {o.get('tot_ccld_qty', 0):,}주 · "
          f"접수 {o['rsvn_ord_rcit_dt']} · 주문일 {o['rsvn_ord_ord_dt']} · 종료 {o['rsvn_end_dt']} · 처리 {o['prcs_rslt'].strip() or '-'}{reason}")

def refusal(code: str, qty: int, price: int, end: date, now: datetime) -> str | None:
  # 보내기 전 검사: 형식 → 종료일 → 모의 → 접수 시간 → 안전장치(모드 · 금액 상한)
  today = now.date()
  mock = '모의 서버는 예약주문을 지원하지 않습니다' if settings.TRADING_MODE == 'mock' else None
  closed = None if is_resv_open(now) else '예약주문은 15:40부터 다음 영업일 07:30까지만 받습니다 (23:40~00:10 제외)'
  return validate_buy(code, qty, price) or validate_end(end, today) or mock or closed or check_order(
    mode=settings.TRADING_MODE, capital=settings.TOTAL_CAPITAL, amount=qty * price, key=(code, today, 'second'), today=today, placed=set())

def run_buy(account: Account, args: list[str], session: Session) -> None:
  code, price, qty, end = args[0], int(args[1]), int(args[2]), datetime.strptime(args[3], '%Y%m%d').date()
  reason = refusal(code, qty, price, end, now_kst())
  if reason:
    raise SystemExit(f'예약하지 않았습니다: {reason}')
  print(f"예약 접수됨: 예약순번 {place_resv_buy(account, code, qty, price, end, session.post)['rsvn_ord_seq']}")

def run_cancel(account: Account, seq: str, session: Session) -> None:
  found = find_resv(fetch_recent_resv(account, now_kst().date(), get=session.get), seq)
  if not found:
    raise SystemExit(f'취소하지 않았습니다: 예약순번 {seq}을(를) 찾지 못했습니다')
  print(resv_line(found))
  print(f'취소 접수: {cancel_resv(account, found, session.post)}')

if __name__ == '__main__':
  cmd, *rest = sys.argv[1:] or ['']
  if settings.TRADING_MODE == 'mock':
    raise SystemExit('모의 서버는 예약주문을 지원하지 않습니다')
  session = trading_session()
  account = parse_account(session.account_no)
  print(f'[{session.label}]')
  if cmd == 'buy' and len(rest) == 4:
    run_buy(account, rest, session)
  elif cmd == 'cancel' and len(rest) == 1:
    run_cancel(account, rest[0], session)
  elif cmd == 'list':
    orders = fetch_recent_resv(account, now_kst().date(), rest[0] if rest else '', session.get)
    print('\n'.join(map(resv_line, orders)) or '예약 내역이 없습니다')
  else:
    raise SystemExit('사용: kis.order_resv buy 종목코드 가격 수량 종료일(YYYYMMDD) | list [종목코드] | cancel 예약순번')
