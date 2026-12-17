// 상단 메뉴 목록 (spec/01-화면뼈대.md). 메뉴를 늘리거나 순서를 바꿀 때는 여기만 고친다
// note: 아직 만들지 않은 화면에 보여 줄 한 줄 설명
export const MENU = [
  { path: '/', label: '대시보드', icon: 'bi-speedometer2' },
  { path: '/alerts', label: '알림', icon: 'bi-bell', note: '텔레그램으로 보낸 후보 · 체결 · 2차 예약 · 만기 알림을 모아 봅니다.' },
  { path: '/account', label: '계좌·주문', icon: 'bi-wallet2', note: '보유 종목과 주문 · 기간예약 내역을 보고, 매도와 취소를 합니다. 매수는 텔레그램에서만 합니다.' },
  { path: '/themes', label: '왜 올랐나', icon: 'bi-graph-up-arrow', note: '오른 종목의 이유 키워드와 같은 테마로 묶인 종목들을 봅니다.' },
  { path: '/risk', label: '악재 판단', icon: 'bi-exclamation-triangle', note: '최근 공시 · 뉴스로 악재인지 LLM이 판단합니다.' },
  { path: '/talk', label: '종목 토론', icon: 'bi-chat-dots', note: '사려는 종목에 대해 LLM과 짧게 이야기합니다.' },
  { path: '/chart', label: 'RN 차트', icon: 'bi-bar-chart-steps', note: '일봉 위에 RN선과 예약 매수가를 그립니다.' },
  { path: '/jobs', label: '작업 로그', icon: 'bi-list-check' },
]
