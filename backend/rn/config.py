# RN존 기법 설정값 (rn기법.md 11절). 계산 오차를 막으려고 Decimal로 둔다
from decimal import Decimal

LADDER = (Decimal('1'), Decimal('1.5'), Decimal('2'), Decimal('3'), Decimal('5'), Decimal('7.5'))
MIN_LINE = 1_000

ARM_PCT = Decimal('0.96')
ZONE_PCT = Decimal('1.04')
SECOND_BUY_PCT = Decimal('0.80')

ARM_MAX_DAYS = None  # 대기 유효기간(달력일): 마지막 상단 터치 뒤 이 일수를 넘기면 대기가 풀린다. None이면 제한 없음 (6절, 백테스트로 정하는 중)
TOUCH_END_DROP = Decimal('0.10')  # 상단 터치 구간이 끝나는 하락률: 저가가 조건 성립가(U × 0.96)보다 이만큼 낮아지면 그 구간이 끝나고, 다시 닿으면 새 구간이다 [사용자, 2026-12-18]
CANDIDATE_RANGE =Decimal('0.10')  # 종가에서 zone_price까지 이 비율 이내면 후보 (7절)
REBOUND_PCT = Decimal('0.15')  # 신호 후 최저 저가 대비 고가가 이만큼 오르면 그 선 알림 종료 (7절)

SPLIT_MIN_CHANGE = Decimal('0.20')  # 전날 종가와 그날 기준가(종가 − prdy_vrss)가 이 비율 이상 어긋나면 분할로 본다. 0이면 권리락도 분할 (12절)

VOLUME_THRESHOLD = 150_000_000_000  # 일 거래대금 1,500억 원 (5절). acml_tr_pbmn은 원 단위
VOLUME_LOOKBACK_DAYS = 365  # 이 기간(달력일) 안에 확인한다
VOLUME_MIN_COUNT = 1  # 1,500억 이상인 날이 이만큼 이상이어야 한다

MAX_POSITIONS = 3  # 체결되어 보유 중인 종목만 센다 (미체결은 세지 않고, 보유가 차면 새 종목의 미체결 매수는 자동 취소) [사용자, 2026-12-15]. 수급 필터를 건 백테스트에서 3종목이 수익 대비 낙폭이 가장 좋아 5 → 3 (2026-12-11)
SECOND_BUY_MULTIPLIER = 2  # 2차 금액은 1차의 2배
SECOND_SPLIT_DROP_PCTS = (20, 17, 23)  # 실전 2차 3분할의 하락률(%). 남는 주는 이 순서로 한 주씩 더 준다 [사용자, 2026-12-16]. 백테스트는 SECOND_BUY_PCT 한 가격을 쓴다
FIRST_BUY_NUMERATOR = 1  # 1차 금액 = 원금의 1/9 (2차는 1차의 2배 = 2/9). 3종목이 다 차도 예약 합계가 원금이라 한도를 따로 막지 않아도 된다
FIRST_BUY_DENOMINATOR = 9
HOLD_DAYS_CHOICES = (60, 90)  # 1차 주문 때 종목별로 고른다 (달력일)
HOLD_DAYS_DEFAULT = 60
BAD_NEWS_WINDOW_DAYS = 10  # 알림에 "최근 악재 공시"로 보여 줄 기간(달력일). 백테스트의 제외 기간과 같게 둔다 (15-3절)

TAKE_PROFIT_STEPS = (Decimal('0.07'), Decimal('0.135'), Decimal('0.20'))  # 백테스트 익절: 평단 대비 이 수익률마다 1/3씩 (9절)
BREAKEVEN_TRIGGER = Decimal('0.15')  # 백테스트 B · C 가정: 평단 대비 이만큼 고가에 오른 뒤 종가가 평단 이하면 정리 (9절)

# 백테스트 비용. 보수적으로 잡은 임시값(왕복 약 0.3%)이며 실제 수수료율 · 거래세율로 나중에 고친다
BUY_COST_RATE = Decimal('0.0005')    # 매수 수수료 0.05%
SELL_COST_RATE = Decimal('0.0025')   # 매도 수수료 0.05% + 증권거래세 0.2%

PRICE_LIMIT_PCT = Decimal('0.30')  # 가격제한폭: 전일 종가 ±30%. 이 밖의 주문 가격은 받지 않는다 (12절 가격 직접 입력)
INVESTOR_FILTER_DAYS = 5   # 수급 필터: 직전 이 거래일 동안 외국인 + 기관계 순매수 대금 합이 0 이하이면 후보에서 뺀다 (백테스트로 정함, 수급은 체결일 이전 값만)
INVESTOR_BOTH_DAYS = 10    # 양매수 표시: 직전 이 거래일 동안 외국인 합 > 0 이고 기관계 합 > 0 이면 알림에 표시만 한다 (거르지 않는다)

# Envelope(20,20) 하단 근접 표시 [사용자, 2026-12-17]: 예약 매수가가 하단(20일 종가 평균 × 0.8)의 ±5% 안이면 알림에 표시하고 맨 앞에 둔다
# 거르지 않는다. 백테스트로 확인하지 않은 사람용 참고 표시다
ENVELOPE_DAYS = 20
ENVELOPE_PCT = Decimal('0.20')
ENVELOPE_NEAR = Decimal('0.05')
