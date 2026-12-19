// 백테스트 화면의 기법 목록 (spec/07-백테스트.md). 새 기법은 여기에 한 줄 더한다
// settings: 화면에 보여 줄 기본 설정 (지금은 backend/backtest/capital/run.py의 기본값을 옮겨 적은 것, 서버 연결 전)
export const STRATEGIES = [
  {
    key: 'rn',
    label: 'RN',
    settings: [
      { label: '원금', value: '3,000만 원' },
      { label: '1차 금액', value: '원금의 2/15' },
      { label: '동시 보유', value: '5종목' },
      { label: '투입 한도', value: '원금의 1.0배' },
      { label: '보유 만기', value: '60일' },
    ],
  },
]

// 성과 요약 칸. 값은 서버 연결 뒤 QuantStats로 채운다
export const METRICS = [
  { key: 'annual_return', label: '연 수익률' },
  { key: 'max_drawdown', label: 'MDD (최대 낙폭)' },
  { key: 'sharpe', label: '샤프 비율' },
  { key: 'sortino', label: '소르티노 비율' },
  { key: 'win_rate', label: '승률' },
  { key: 'profit_factor', label: '손익비' },
]

export const strategyOf = (key) => STRATEGIES.find((s) => s.key === key) ?? STRATEGIES[0]
