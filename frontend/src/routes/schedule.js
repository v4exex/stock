// 봇 · 서버가 하루에 하는 일 (서버 crontab · bot/app.py 기준). weekend: 주말에도 도는 일
export const SCHEDULE = [
  { at: '05:00', title: 'DB 백업', detail: '실패하면 텔레그램으로 알립니다', weekend: true },
  { at: '08:40', title: '아침 후보 · 만기 알림', detail: '어제 마감 기준 1차 후보와 보유 만기 종목' },
  { at: '09:00', title: '장 시작', detail: '1분마다 체결 알림 · 보유 3종목이면 새 매수 자동 취소' },
  { at: '10:00', title: '장중 후보', detail: '현재가로 다시 검사' },
  { at: '12:00', title: '장중 후보', detail: '현재가로 다시 검사' },
  { at: '14:00', title: '장중 후보', detail: '현재가로 다시 검사' },
  { at: '15:30', title: '장 마감' },
  { at: '15:45', title: '1차 체결 확인', detail: '체결을 기록하고 알립니다' },
  { at: '16:00', title: '2차 예약', detail: '체결가 기준 -17 · -20 · -23%, 전량 매도 종목은 예약 취소' },
  { at: '16:30', title: '데이터 수집', detail: '일봉 · 지수 · 수급 · 뉴스 · 공시, 끝나면 결과 알림' },
]

// 'HH:MM' → 분
export const toMinutes = (at) => {
  const [h, m] = at.split(':').map(Number)
  return h * 60 + m
}

// 지금(분) 기준으로 다음에 올 일의 위치. 모두 지났으면 목록 길이
export const nextIndex = (items, nowMinutes) => {
  const i = items.findIndex((item) => toMinutes(item.at) > nowMinutes)
  return i === -1 ? items.length : i
}
