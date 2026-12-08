# RN존 기법 설정값 (rn기법.md 11절). 계산 오차를 막으려고 Decimal로 둔다
from decimal import Decimal

LADDER = (Decimal('1'), Decimal('1.5'), Decimal('2'), Decimal('3'), Decimal('5'), Decimal('7.5'))
MIN_LINE = 1_000

ARM_PCT = Decimal('0.96')
ZONE_PCT = Decimal('1.04')
SECOND_BUY_PCT = Decimal('0.80')

CANDIDATE_RANGE = Decimal('0.15')  # 종가에서 zone_price까지 이 비율 이내면 후보 (7절)
REBOUND_PCT = Decimal('0.15')  # 신호 후 최저 저가 대비 고가가 이만큼 오르면 그 선 알림 종료 (7절)

SPLIT_MIN_CHANGE = Decimal('0.20')  # 전날 종가와 그날 기준가(종가 − prdy_vrss)가 이 비율 이상 어긋나면 분할로 본다. 0이면 권리락도 분할 (12절)
