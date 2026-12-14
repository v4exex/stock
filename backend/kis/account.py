# KIS 계좌 조회: 주식잔고조회 · 매수가능조회 (실전, 조회 전용 — 주문은 하지 않는다)
# 사용: uv run python -m kis.account [종목코드 기준가]   (계좌번호는 .env의 KIS_ACCOUNT_NO, 화면에는 찍지 않는다)
# 컬럼 이름은 API가 준 그대로 쓰고 숫자만 변환한다
import sys
from typing import Callable, NamedTuple

from kis.client import kis_get
from kis.session import trading_session

BALANCE_PATH = '/uapi/domestic-stock/v1/trading/inquire-balance'
BALANCE_TR_ID = 'TTTC8434R'     # 실전. 모의는 VTTC8434R
BUYABLE_PATH = '/uapi/domestic-stock/v1/trading/inquire-psbl-order'
BUYABLE_TR_ID = 'TTTC8908R'     # 실전. 모의는 VTTC8908R

HOLDING_INTS = ('hldg_qty', 'ord_psbl_qty', 'pchs_amt', 'prpr', 'evlu_amt', 'evlu_pfls_amt')
HOLDING_TEXT = ('pdno', 'prdt_name')
HOLDING_DECIMALS = ('pchs_avg_pric', 'evlu_pfls_rt')
SUMMARY_INTS = ('dnca_tot_amt', 'nxdy_excc_amt', 'prvs_rcdl_excc_amt', 'scts_evlu_amt', 'tot_evlu_amt', 'nass_amt',
                'pchs_amt_smtl_amt', 'evlu_amt_smtl_amt', 'evlu_pfls_smtl_amt')
BUYABLE_INTS = ('ord_psbl_cash', 'nrcvb_buy_amt', 'nrcvb_buy_qty', 'max_buy_amt', 'max_buy_qty', 'psbl_qty_calc_unpr')

class Account(NamedTuple):
  cano: str            # 종합계좌번호 앞 8자리
  acnt_prdt_cd: str    # 계좌상품코드 뒤 2자리

class Balance(NamedTuple):
  holdings: list[dict]   # 보유 종목 (보유수량 0인 당일 전량매도 잔고는 뺀다)
  summary: dict          # 예수금 · 총평가금액 등 계좌 합계

Get = Callable[[str, str, dict], dict]

def parse_account(text: str | None) -> Account:
  # '12345678-01' → Account. 형식이 다르면 한국어 오류
  parts = (text or '').strip().split('-')
  if len(parts) != 2 or not (parts[0].isdigit() and len(parts[0]) == 8 and parts[1].isdigit() and len(parts[1]) == 2):
    raise ValueError('KIS_ACCOUNT_NO는 .env에 12345678-01 형식(앞 8자리-뒤 2자리)으로 적어야 합니다')
  return Account(*parts)

def _ints(item: dict, columns: tuple[str, ...]) -> dict:
  return {c: int(item[c]) for c in columns if item.get(c) not in (None, '')}

def to_holding(item: dict) -> dict:
  row = {c: item[c] for c in HOLDING_TEXT}
  row.update(_ints(item, HOLDING_INTS))
  row.update({c: float(item[c]) for c in HOLDING_DECIMALS if item.get(c) not in (None, '')})
  return row

def parse_balance(body: dict) -> Balance:
  holdings = [to_holding(i) for i in body.get('output1', []) if int(i.get('hldg_qty') or 0) > 0]
  summary = _ints(body['output2'][0], SUMMARY_INTS) if body.get('output2') else {}
  return Balance(holdings, summary)

def parse_buyable(body: dict) -> dict:
  return _ints(body['output'], BUYABLE_INTS)

def fetch_balance(account: Account, get: Get = kis_get) -> Balance:
  # 보유 종목은 최대 50건까지 한 번에 온다. 이 앱은 5종목만 들고 있어 연속조회는 하지 않는다
  body = get(BALANCE_PATH, BALANCE_TR_ID, {
    'CANO': account.cano, 'ACNT_PRDT_CD': account.acnt_prdt_cd, 'AFHR_FLPR_YN': 'N', 'OFL_YN': '', 'INQR_DVSN': '02',
    'UNPR_DVSN': '01', 'FUND_STTL_ICLD_YN': 'N', 'FNCG_AMT_AUTO_RDPT_YN': 'N', 'PRCS_DVSN': '00',
    'CTX_AREA_FK100': '', 'CTX_AREA_NK100': '',
  })
  return parse_balance(body)

def fetch_buyable(account: Account, code: str, price: int, get: Get = kis_get) -> dict:
  # 시장가(01)로 조회해야 종목 증거금율이 반영된 가능수량이 나온다. 미수 없이 살 수 있는 몫은 nrcvb_buy_amt · nrcvb_buy_qty
  body = get(BUYABLE_PATH, BUYABLE_TR_ID, {
    'CANO': account.cano, 'ACNT_PRDT_CD': account.acnt_prdt_cd, 'PDNO': code, 'ORD_UNPR': str(price), 'ORD_DVSN': '01',
    'CMA_EVLU_AMT_ICLD_YN': 'N', 'OVRS_ICLD_YN': 'N',
  })
  return parse_buyable(body)

def balance_lines(balance: Balance) -> list[str]:
  s = balance.summary
  lines = [f"예수금 {s.get('dnca_tot_amt', 0):,}원 · 총평가금액 {s.get('tot_evlu_amt', 0):,}원 · 보유 {len(balance.holdings)}종목"]
  lines += [f"  {h['pdno']} {h['prdt_name']} {h.get('hldg_qty', 0):,}주 · 평단 {h.get('pchs_avg_pric', 0):,.0f} · 현재가 {h.get('prpr', 0):,}" for h in balance.holdings]
  return lines

if __name__ == '__main__':
  session = trading_session()
  account = parse_account(session.account_no)
  print(f'[{session.label}]')
  print('\n'.join(balance_lines(fetch_balance(account, session.get))))
  if len(sys.argv) == 3:
    print('매수가능:', fetch_buyable(account, sys.argv[1], int(sys.argv[2]), session.get))
