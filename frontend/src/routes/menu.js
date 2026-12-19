// 상단 메뉴 목록 (spec/01-화면뼈대.md). 메뉴를 늘리거나 순서를 바꿀 때는 여기만 고친다
// icon: 평소 선 아이콘, iconActive: 지금 보고 있는 메뉴의 꽉 찬 아이콘 (아이폰 탭바 방식, bootstrap-icons의 -fill 짝)
// note: 아직 만들지 않은 화면에 보여 줄 한 줄 설명
// adminOnly: admin 전용. guest에게는 메뉴가 보이지 않고, 주소로 들어와도 대시보드로 돌려보낸다 (App.jsx의 AdminOnly, spec/04-로그인.md)
// 첫 화면(대시보드, '/')은 메뉴 칸 없이 왼쪽 로고를 눌러 간다 (Layout.jsx · App.jsx)
export const MENU = [
  { path: '/alerts', label: '알림', icon: 'bi-bell', iconActive: 'bi-bell-fill', adminOnly: true },
  { path: '/account', label: '계좌·주문', icon: 'bi-wallet', iconActive: 'bi-wallet-fill', adminOnly: true, note: '보유 종목과 주문 · 기간예약 내역을 보고, 매도와 취소를 합니다. 매수는 텔레그램에서만 합니다.' },
  { path: '/returns', label: '수익률', icon: 'bi-bar-chart-line', iconActive: 'bi-bar-chart-line-fill', adminOnly: true, note: '실제 매매 기록으로 수익률을 기법별 · 증권사별 · 기간별로 봅니다.' },
  { path: '/backtest', label: '백테스트', icon: 'bi-rewind', iconActive: 'bi-rewind-fill' },
  { path: '/ai', label: 'AI 분석', icon: 'bi-chat-square-text', iconActive: 'bi-chat-square-text-fill', note: '종목을 꺼내면 오늘 오르거나 내린 이유 · 악재 경고 · 우리 기법 관점(후보 · 보유 · 2차 예약)을 요약하고, 이어서 AI와 이야기합니다.' },
  { path: '/chart', label: '종목', icon: 'bi-building', iconActive: 'bi-building-fill', note: '종목명으로 찾아 일봉 위에 기법의 선과 예약 매수가를 그립니다 (지금은 RN선, 기법이 늘면 함께). 후보 · 추천 목록에서 종목을 누르면 /chart/종목코드로 옵니다. 나중에 수급 등 여러 정보와 AI 요약을 함께 보여 줍니다.' },
  { path: '/search', label: '뉴스·공시', icon: 'bi-file-earmark-text', iconActive: 'bi-file-earmark-text-fill', adminOnly: true },
  { path: '/jobs', label: '작업 로그', icon: 'bi-clipboard-check', iconActive: 'bi-clipboard-check-fill', adminOnly: true },
]
