# KIS 주식주문(현금) 매수 · 정정취소 · 일별주문체결조회 (실전). 주문은 사용자가 버튼이나 명령으로 직접 시킨 것만 낸다
# 실전인지 모의투자인지는 .env의 TRADING_MODE가 정한다 (mock이면 모의, 그 밖은 실전 계좌). 맨 위에 [실전] 또는 [모의투자]가 찍힌다
# 사용: uv run python -m kis.order buy 종목코드 가격 수량 [--거래소 KRX|SOR|NXT]   (TRADING_MODE=live 일 때만, 1회 금액 상한 안에서)
#       uv run python -m kis.order list [종목코드]          오늘 주문 · 체결 내역 (KRX · NXT 모두)
#       uv run python -m kis.order cancel 주문번호 [--거래소 ...]   미체결 주문 전량 취소 (주문한 거래소와 같게)
# 응답 컬럼 이름은 API가 준 그대로(소문자). 숫자만 변환한다
import sys
from datetime import date
from typing import Callable

from config import settings
from kis.account import Account, parse_account
from kis.client import kis_get, kis_post
from kis.market_hours import now_kst
from kis.order_guard import check_order
from kis.session import Session, trading_session
from rn.tick import floor_to_tick

ORDER_PATH = '/uapi/domestic-stock/v1/trading/order-cash'
BUY_TR_ID = 'TTTC0012U'      # 실전 현금매수. 모의는 VTTC0012U
CANCEL_PATH = '/uapi/domestic-stock/v1/trading/order-rvsecncl'
CANCEL_TR_ID = 'TTTC0013U'   # 실전 정정취소. 모의는 VTTC0013U
CCLD_PATH = '/uapi/domestic-stock/v1/trading/inquire-daily-ccld'
CCLD_TR_ID = 'TTTC0081R'     # 실전 3개월 이내 일별 주문체결조회. 모의는 VTTC0081R
CCLD_BEFORE_TR_ID = {False: 'CTSC9215R', True: 'VTSC9215R'}   # 3개월 이전 일별 주문체결조회 (실전 · 모의). 앞 글자가 T가 아니라 mock_tr_id로 바뀌지 않는다
CCLD_PAGE_MAX = 100   # 한 번에 오는 최대 줄 수 (연속조회는 하지 않는다)

LIMIT_ORDER = '00'   # 주문구분: 지정가
ORDER_EXCHANGES = ('KRX', 'SOR', 'NXT')   # SOR: 한투가 유리한 거래소를 골라 보냄(스마트 주문). 종목에 따라 거절된다(APBK3009). 거래소 선택 없으면 KRX
DEFAULT_EXCHANGE = 'KRX'   # 나중에 SOR로 바꾸려면 이 한 줄만 고친다
LIST_EXCHANGE = 'ALL'   # 체결조회는 KRX · NXT 주문을 모두 본다

ORDER_TEXT = ('ord_dt', 'odno', 'orgn_odno', 'pdno', 'prdt_name', 'ord_dvsn_name', 'sll_buy_dvsn_cd', 'sll_buy_dvsn_cd_name', 'cncl_yn', 'ord_orgno', 'ord_tmd')
ORDER_INTS = ('ord_qty', 'ord_unpr', 'tot_ccld_qty', 'tot_ccld_amt', 'rmn_qty', 'cnc_cfrm_qty')

Post = Callable[[str, str, dict], dict]
Get = Callable[[str, str, dict], dict]

def _lower(item: dict) -> dict:
  return {k.lower(): v for k, v in item.items()}

def buy_body(account: Account, code: str, qty: int, price: int, exchange: str = DEFAULT_EXCHANGE) -> dict:
  # 값은 문자열로 보내야 한다 (KIS 규칙). 지정가라 단가가 필수다
  return {'CANO': account.cano, 'ACNT_PRDT_CD': account.acnt_prdt_cd, 'PDNO': code, 'ORD_DVSN': LIMIT_ORDER,
          'ORD_QTY': str(qty), 'ORD_UNPR': str(price), 'EXCG_ID_DVSN_CD': exchange, 'SLL_TYPE': '', 'CNDT_PRIC': ''}

def validate_exchange(exchange: str) -> str | None:
  return None if exchange in ORDER_EXCHANGES else f'거래소는 {" · ".join(ORDER_EXCHANGES)} 중 하나여야 합니다: {exchange}'

def split_exchange(args: list[str]) -> tuple[list[str], str]:
  # '--거래소 NXT'를 인자에서 떼어 (나머지 인자, 거래소)로 돌려준다. 없으면 기본 DEFAULT_EXCHANGE
  if '--거래소' not in args:
    return args, DEFAULT_EXCHANGE
  i = args.index('--거래소')
  if i + 1 >= len(args):
    raise SystemExit('--거래소 뒤에 KRX · SOR · NXT 중 하나를 적어 주세요')
  return args[:i] + args[i + 2:], args[i + 1].upper()

def validate_buy(code: str, qty: int, price: int) -> str | None:
  # 호가 단위에 맞지 않거나 숫자가 이상하면 KIS에 보내기 전에 막는다
  if not (code.isdigit() and len(code) == 6):
    return f'종목코드는 숫자 6자리여야 합니다: {code}'
  if qty < 1 or price < 1:
    return '수량과 가격은 1 이상이어야 합니다'
  if floor_to_tick(price) != price:
    return f'가격 {price:,}원은 호가 단위에 맞지 않습니다 (가까운 호가: {floor_to_tick(price):,}원)'
  return None

def place_buy(account: Account, code: str, qty: int, price: int, post: Post = kis_post, exchange: str = DEFAULT_EXCHANGE) -> dict:
  # 지정가 매수 한 건. 접수되면 {'krx_fwdg_ord_orgno', 'odno', 'ord_tmd'}. 거절이면 RuntimeError(KIS 메시지)
  body = post(ORDER_PATH, BUY_TR_ID, buy_body(account, code, qty, price, exchange))
  return _lower(body['output'])

def cancel_body(account: Account, orgno: str, odno: str, exchange: str = DEFAULT_EXCHANGE) -> dict:
  # 전량 취소: 잔량전부(Y)이면 수량 · 단가는 0으로 보낸다
  return {'CANO': account.cano, 'ACNT_PRDT_CD': account.acnt_prdt_cd, 'KRX_FWDG_ORD_ORGNO': orgno, 'ORGN_ODNO': odno,
          'ORD_DVSN': LIMIT_ORDER, 'RVSE_CNCL_DVSN_CD': '02', 'ORD_QTY': '0', 'ORD_UNPR': '0', 'QTY_ALL_ORD_YN': 'Y',
          'EXCG_ID_DVSN_CD': exchange}

def cancel_order(account: Account, orgno: str, odno: str, post: Post = kis_post, exchange: str = DEFAULT_EXCHANGE) -> dict:
  return _lower(post(CANCEL_PATH, CANCEL_TR_ID, cancel_body(account, orgno, odno, exchange))['output'])

def to_order(item: dict) -> dict:
  row = {c: item.get(c, '') for c in ORDER_TEXT}
  row.update({c: int(item[c]) for c in ORDER_INTS if item.get(c) not in (None, '')})
  return row

def ccld_params(account: Account, start: date, end: date, code: str = '', odno: str = '', filled_only: bool = False) -> dict:
  # 일별 주문체결조회 요청 값. CCLD_DVSN 00 전체 · 01 체결만
  return {
    'CANO': account.cano, 'ACNT_PRDT_CD': account.acnt_prdt_cd, 'INQR_STRT_DT': f'{start:%Y%m%d}', 'INQR_END_DT': f'{end:%Y%m%d}',
    'SLL_BUY_DVSN_CD': '00', 'PDNO': code, 'CCLD_DVSN': '01' if filled_only else '00', 'INQR_DVSN': '00', 'INQR_DVSN_3': '00',
    'ORD_GNO_BRNO': '', 'ODNO': odno, 'INQR_DVSN_1': '', 'CTX_AREA_FK100': '', 'CTX_AREA_NK100': '', 'EXCG_ID_DVSN_CD': LIST_EXCHANGE,
  }

def fetch_orders(account: Account, day: date, code: str = '', odno: str = '', get: Get = kis_get) -> list[dict]:
  # 그날의 주문 · 체결 내역(역순, 최대 100건). 매수와 매도를 모두 본다. 연속조회는 하지 않는다
  body = get(CCLD_PATH, CCLD_TR_ID, ccld_params(account, day, day, code, odno))
  return [to_order(i) for i in body.get('output1', [])]

def fetch_executions(account: Account, code: str, start: date, end: date, get: Get = kis_get, before: bool = False, mock: bool = False) -> list[dict]:
  # 한 종목의 기간 체결 내역(체결된 주문만, 매수 · 매도). before=True면 3개월 이전 조회. 최대 100줄 (넘으면 오래된 쪽이 빠질 수 있다)
  tr_id = CCLD_BEFORE_TR_ID[mock] if before else CCLD_TR_ID
  body = get(CCLD_PATH, tr_id, ccld_params(account, start, end, code, filled_only=True))
  return [to_order(i) for i in body.get('output1', [])]

def order_status(order: dict) -> str:
  # 한 주문의 상태를 한국어로: 취소 · 체결 · 일부 체결 · 미체결
  filled, total = order.get('tot_ccld_qty', 0), order.get('ord_qty', 0)
  # 실제 응답은 취소돼도 cncl_yn이 비어 있다. 체결 0 · 잔량 0이면 취소된 것으로 본다 (취소 주문 자신의 줄도 잔량 0)
  if order['cncl_yn'] == 'Y' or (not filled and order.get('rmn_qty') == 0):
    return '취소됨'
  if total and filled >= total:
    return '전량 체결'
  return f'일부 체결 {filled:,}/{total:,}주' if filled else '미체결'

def order_line(order: dict) -> str:
  return (f"{order['ord_dt']} {order['ord_tmd']} · {order['pdno']} {order['prdt_name']} · {order['sll_buy_dvsn_cd_name']} "
          f"{order.get('ord_qty', 0):,}주 @{order.get('ord_unpr', 0):,}원 · {order_status(order)} · 주문번호 {order['odno']}")

def refusal(code: str, qty: int, price: int, today: date, exchange: str = DEFAULT_EXCHANGE) -> str | None:
  # 보내기 전 검사: 형식 → 안전장치(모드 · 금액 상한 · 중복). 시험 주문은 알림이 없어 기준일을 오늘로 본다
  return validate_exchange(exchange) or validate_buy(code, qty, price) or check_order(
    mode=settings.TRADING_MODE, capital=settings.TOTAL_CAPITAL, amount=qty * price, key=(code, today, 'first'), today=today, placed=set())

def run_buy(account: Account, args: list[str], session: Session, exchange: str = DEFAULT_EXCHANGE) -> None:
  code, price, qty = args[0], int(args[1]), int(args[2])
  today = now_kst().date()
  reason = refusal(code, qty, price, today, exchange)
  if reason:
    raise SystemExit(f'주문하지 않았습니다: {reason}')
  result = place_buy(account, code, qty, price, session.post, exchange)
  print(f"접수됨: 주문번호 {result['odno']} (거래소 조직번호 {result['krx_fwdg_ord_orgno']}, 시각 {result['ord_tmd']})")
  for order in fetch_orders(account, today, code, result['odno'], session.get):
    print(order_line(order))

def run_cancel(account: Account, odno: str, session: Session, exchange: str = DEFAULT_EXCHANGE) -> None:
  reason = validate_exchange(exchange)
  if reason:
    raise SystemExit(f'취소하지 않았습니다: {reason}')
  today = now_kst().date()
  found = fetch_orders(account, today, odno=odno, get=session.get)
  if not found:
    raise SystemExit(f'오늘 주문 중 주문번호 {odno}을(를) 찾지 못했습니다')
  result = cancel_order(account, found[0]['ord_orgno'], odno, session.post, exchange)
  print(f"취소 접수: 새 주문번호 {result['odno']}")
  for order in fetch_orders(account, today, odno=odno, get=session.get):
    print(order_line(order))

if __name__ == '__main__':
  usage = '사용: kis.order buy 종목코드 가격 수량 | list [종목코드] | cancel 주문번호 (buy · cancel은 --거래소 KRX|SOR|NXT)'
  cmd, *rest = sys.argv[1:] or ['']
  rest, exchange = split_exchange(rest)
  session = trading_session()
  account = parse_account(session.account_no)
  print(f'[{session.label}]')
  if cmd == 'buy' and len(rest) == 3:
    run_buy(account, rest, session, exchange)
  elif cmd == 'cancel' and len(rest) == 1:
    run_cancel(account, rest[0], session, exchange)
  elif cmd == 'list':
    print('\n'.join(order_line(o) for o in fetch_orders(account, now_kst().date(), rest[0] if rest else '', get=session.get)) or '오늘 주문이 없습니다')
  else:
    raise SystemExit(usage)
