# KIS 주식주문(현금) 매수 · 정정취소 · 일별주문체결조회 (실전). 주문은 사용자가 버튼이나 명령으로 직접 시킨 것만 낸다
# 사용: uv run python -m kis.order buy 종목코드 가격 수량   (TRADING_MODE=live 일 때만, 1회 금액 상한 안에서)
#       uv run python -m kis.order list [종목코드]          오늘 주문 · 체결 내역
#       uv run python -m kis.order cancel 주문번호          미체결 주문 전량 취소
# 응답 컬럼 이름은 API가 준 그대로(소문자). 숫자만 변환한다
import sys
from datetime import date
from typing import Callable

from config import settings
from kis.account import Account, parse_account
from kis.client import kis_get, kis_post
from kis.market_hours import now_kst
from kis.order_guard import check_order
from rn.tick import floor_to_tick

ORDER_PATH = '/uapi/domestic-stock/v1/trading/order-cash'
BUY_TR_ID = 'TTTC0012U'      # 실전 현금매수. 모의는 VTTC0012U
CANCEL_PATH = '/uapi/domestic-stock/v1/trading/order-rvsecncl'
CANCEL_TR_ID = 'TTTC0013U'   # 실전 정정취소. 모의는 VTTC0013U
CCLD_PATH = '/uapi/domestic-stock/v1/trading/inquire-daily-ccld'
CCLD_TR_ID = 'TTTC0081R'     # 실전 3개월 이내 일별 주문체결조회. 모의는 VTTC0081R

LIMIT_ORDER = '00'   # 주문구분: 지정가
EXCHANGE = 'KRX'

ORDER_TEXT = ('ord_dt', 'odno', 'orgn_odno', 'pdno', 'prdt_name', 'ord_dvsn_name', 'sll_buy_dvsn_cd_name', 'cncl_yn', 'ord_orgno', 'ord_tmd')
ORDER_INTS = ('ord_qty', 'ord_unpr', 'tot_ccld_qty', 'tot_ccld_amt', 'rmn_qty', 'cnc_cfrm_qty')

Post = Callable[[str, str, dict], dict]
Get = Callable[[str, str, dict], dict]

def _lower(item: dict) -> dict:
  return {k.lower(): v for k, v in item.items()}

def buy_body(account: Account, code: str, qty: int, price: int) -> dict:
  # 값은 문자열로 보내야 한다 (KIS 규칙). 지정가라 단가가 필수다
  return {'CANO': account.cano, 'ACNT_PRDT_CD': account.acnt_prdt_cd, 'PDNO': code, 'ORD_DVSN': LIMIT_ORDER,
          'ORD_QTY': str(qty), 'ORD_UNPR': str(price), 'EXCG_ID_DVSN_CD': EXCHANGE, 'SLL_TYPE': '', 'CNDT_PRIC': ''}

def validate_buy(code: str, qty: int, price: int) -> str | None:
  # 호가 단위에 맞지 않거나 숫자가 이상하면 KIS에 보내기 전에 막는다
  if not (code.isdigit() and len(code) == 6):
    return f'종목코드는 숫자 6자리여야 합니다: {code}'
  if qty < 1 or price < 1:
    return '수량과 가격은 1 이상이어야 합니다'
  if floor_to_tick(price) != price:
    return f'가격 {price:,}원은 호가 단위에 맞지 않습니다 (가까운 호가: {floor_to_tick(price):,}원)'
  return None

def place_buy(account: Account, code: str, qty: int, price: int, post: Post = kis_post) -> dict:
  # 지정가 매수 한 건. 접수되면 {'krx_fwdg_ord_orgno', 'odno', 'ord_tmd'}. 거절이면 RuntimeError(KIS 메시지)
  body = post(ORDER_PATH, BUY_TR_ID, buy_body(account, code, qty, price))
  return _lower(body['output'])

def cancel_body(account: Account, orgno: str, odno: str) -> dict:
  # 전량 취소: 잔량전부(Y)이면 수량 · 단가는 0으로 보낸다
  return {'CANO': account.cano, 'ACNT_PRDT_CD': account.acnt_prdt_cd, 'KRX_FWDG_ORD_ORGNO': orgno, 'ORGN_ODNO': odno,
          'ORD_DVSN': LIMIT_ORDER, 'RVSE_CNCL_DVSN_CD': '02', 'ORD_QTY': '0', 'ORD_UNPR': '0', 'QTY_ALL_ORD_YN': 'Y',
          'EXCG_ID_DVSN_CD': EXCHANGE}

def cancel_order(account: Account, orgno: str, odno: str, post: Post = kis_post) -> dict:
  return _lower(post(CANCEL_PATH, CANCEL_TR_ID, cancel_body(account, orgno, odno))['output'])

def to_order(item: dict) -> dict:
  row = {c: item.get(c, '') for c in ORDER_TEXT}
  row.update({c: int(item[c]) for c in ORDER_INTS if item.get(c) not in (None, '')})
  return row

def fetch_orders(account: Account, day: date, code: str = '', odno: str = '', get: Get = kis_get) -> list[dict]:
  # 그날의 주문 · 체결 내역(역순, 최대 100건). 매수와 매도를 모두 본다. 연속조회는 하지 않는다
  ymd = f'{day:%Y%m%d}'
  body = get(CCLD_PATH, CCLD_TR_ID, {
    'CANO': account.cano, 'ACNT_PRDT_CD': account.acnt_prdt_cd, 'INQR_STRT_DT': ymd, 'INQR_END_DT': ymd,
    'SLL_BUY_DVSN_CD': '00', 'PDNO': code, 'CCLD_DVSN': '00', 'INQR_DVSN': '00', 'INQR_DVSN_3': '00',
    'ORD_GNO_BRNO': '', 'ODNO': odno, 'INQR_DVSN_1': '', 'CTX_AREA_FK100': '', 'CTX_AREA_NK100': '', 'EXCG_ID_DVSN_CD': EXCHANGE,
  })
  return [to_order(i) for i in body.get('output1', [])]

def order_status(order: dict) -> str:
  # 한 주문의 상태를 한국어로: 취소 · 체결 · 일부 체결 · 미체결
  if order['cncl_yn'] == 'Y':
    return '취소됨'
  filled, total = order.get('tot_ccld_qty', 0), order.get('ord_qty', 0)
  if total and filled >= total:
    return '전량 체결'
  return f'일부 체결 {filled:,}/{total:,}주' if filled else '미체결'

def order_line(order: dict) -> str:
  return (f"{order['ord_dt']} {order['ord_tmd']} · {order['pdno']} {order['prdt_name']} · {order['sll_buy_dvsn_cd_name']} "
          f"{order.get('ord_qty', 0):,}주 @{order.get('ord_unpr', 0):,}원 · {order_status(order)} · 주문번호 {order['odno']}")

def refusal(code: str, qty: int, price: int, today: date) -> str | None:
  # 보내기 전 검사: 형식 → 안전장치(모드 · 금액 상한 · 중복). 시험 주문은 알림이 없어 기준일을 오늘로 본다
  return validate_buy(code, qty, price) or check_order(
    mode=settings.TRADING_MODE, capital=settings.TOTAL_CAPITAL, amount=qty * price, key=(code, today, 'first'), today=today, placed=set())

def run_buy(account: Account, args: list[str]) -> None:
  code, price, qty = args[0], int(args[1]), int(args[2])
  today = now_kst().date()
  reason = refusal(code, qty, price, today)
  if reason:
    raise SystemExit(f'주문하지 않았습니다: {reason}')
  result = place_buy(account, code, qty, price)
  print(f"접수됨: 주문번호 {result['odno']} (거래소 조직번호 {result['krx_fwdg_ord_orgno']}, 시각 {result['ord_tmd']})")
  for order in fetch_orders(account, today, code, result['odno']):
    print(order_line(order))

def run_cancel(account: Account, odno: str) -> None:
  today = now_kst().date()
  found = fetch_orders(account, today, odno=odno)
  if not found:
    raise SystemExit(f'오늘 주문 중 주문번호 {odno}을(를) 찾지 못했습니다')
  result = cancel_order(account, found[0]['ord_orgno'], odno)
  print(f"취소 접수: 새 주문번호 {result['odno']}")
  for order in fetch_orders(account, today, odno=odno):
    print(order_line(order))

if __name__ == '__main__':
  usage = '사용: kis.order buy 종목코드 가격 수량 | list [종목코드] | cancel 주문번호'
  cmd, *rest = sys.argv[1:] or ['']
  account = parse_account(settings.KIS_ACCOUNT_NO)
  if cmd == 'buy' and len(rest) == 3:
    run_buy(account, rest)
  elif cmd == 'cancel' and len(rest) == 1:
    run_cancel(account, rest[0])
  elif cmd == 'list':
    print('\n'.join(order_line(o) for o in fetch_orders(account, now_kst().date(), rest[0] if rest else '')) or '오늘 주문이 없습니다')
  else:
    raise SystemExit(usage)
