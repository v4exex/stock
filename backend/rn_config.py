# RN존 기법 설정값 (rn기법.md 11절). 계산 오차를 막으려고 Decimal로 둔다
from decimal import Decimal

LADDER = (Decimal('1'), Decimal('1.5'), Decimal('2'), Decimal('3'), Decimal('5'), Decimal('7.5'))
MIN_LINE = 1_000

ARM_PCT = Decimal('0.96')
ZONE_PCT = Decimal('1.04')
SECOND_BUY_LEVELS = (Decimal('0.83'), Decimal('0.80'), Decimal('0.77'))
