// 봇 · 서버가 하루에 하는 일 (서버 crontab · bot/app.py 기준). weekend: 주말에도 도는 일 · days: 그 요일에만 도는 일(0 일요일 ~ 6 토요일)
// jobs: 이 일정과 짝인 작업 기록 이름 (backend/bot/job_log.py의 JOBS, spec/03-작업기록.md)
// match: 'day' 그날 그 작업 기록 전부(봇을 켤 때 따라잡기로 다른 시각에 돌아도 잡힌다) · 'hour' 같은 시에 시작한 기록만(하루 여러 번 도는 일)
// counted: 알릴 것이 있을 때만 기록되는 작업이라 ✅ 대신 건수를 보여 준다
export const SCHEDULE = [
  { at: '03:00', title: '빅카인즈 넣기', detail: 'inbox의 엑셀을 DB에 넣고 processed로 옮깁니다', days: [1], jobs: ['bigkinds'], match: 'day' },
  { at: '05:00', title: 'DB 백업', detail: '실패하면 텔레그램으로 알립니다', weekend: true, jobs: ['backup'], match: 'day' },
  { at: '08:40', title: '아침 후보 · 만기 알림', detail: '어제 마감 기준 1차 후보와 보유 만기 종목', jobs: ['morning_candidates', 'expiry'], match: 'day' },
  { at: '09:00', title: '장 시작', detail: '1분마다 체결 알림 · 보유 3종목이면 새 매수 자동 취소', jobs: ['auto_cancel'], match: 'day', counted: true },
  { at: '10:00', title: '장중 후보', detail: '현재가로 다시 검사', jobs: ['live_candidates'], match: 'hour' },
  { at: '12:00', title: '장중 후보', detail: '현재가로 다시 검사', jobs: ['live_candidates'], match: 'hour' },
  { at: '14:00', title: '장중 후보', detail: '현재가로 다시 검사', jobs: ['live_candidates'], match: 'hour' },
  { at: '15:30', title: '장 마감' },
  { at: '15:45', title: '1차 체결 확인', detail: '체결을 기록하고 알립니다', jobs: ['fill_check'], match: 'day' },
  { at: '16:00', title: '2차 예약', detail: '체결가 기준 -17 · -20 · -23%, 전량 매도 종목은 예약 취소', jobs: ['second_orders'], match: 'day' },
  { at: '16:30', title: '데이터 수집', detail: '일봉 · 지수 · 수급 · 뉴스 · 공시, 끝나면 결과 알림', jobs: ['collect'], match: 'day' },
  { at: '22:30', title: '빅카인즈 받기', detail: '최근 9일 특징주 엑셀을 inbox에 받습니다', days: [0], jobs: ['bigkinds_fetch'], match: 'day' },
]

// 오늘(요일 0~6) 보일 일정. days가 있으면 그 요일만, 없으면 평일 전부 · 주말엔 weekend만
export const itemsFor = (weekday) =>
  SCHEDULE.filter((item) => (item.days ? item.days.includes(weekday) : weekday % 6 !== 0 || item.weekend))

// 오늘 일정과 짝이 없는 기록 (손으로 돌린 주간 작업 등). 기록이 있는데 화면에 안 보이는 일이 없게 한다
export const otherRuns = (items, runs) => {
  const shown = new Set(items.flatMap((item) => item.jobs ?? []))
  return runs.filter((r) => !shown.has(r.job))
}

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

// 'YYYY-MM-DDTHH:MM:SS+09:00' → 시 (기록은 서버가 한국 시간으로 준다)
const hourOf = (iso) => Number(iso.slice(11, 13))

// 'YYYY-MM-DDTHH:MM:SS+09:00' → 'HH:MM'
export const timeOf = (iso) => iso.slice(11, 16)

// 일정 하나와 짝인 기록들
export function runsOf(item, runs) {
  if (!item.jobs) return []
  const mine = runs.filter((r) => item.jobs.includes(r.job))
  return item.match === 'hour' ? mine.filter((r) => hourOf(r.started_at) === Number(item.at.slice(0, 2))) : mine
}

// 일정 하나의 결과 표시: { tone: 'ok' | 'fail' | 'none' | 'count', text } 또는 표시 안 함(null)
export function resultOf(item, runs, passed) {
  if (!item.jobs) return null
  const mine = runsOf(item, runs)
  const failed = mine.filter((r) => !r.ok)
  if (failed.length) return { tone: 'fail', text: failed[failed.length - 1].summary || '실패' }
  if (item.counted) return mine.length ? { tone: 'count', text: `알림 ${mine.length}건 · 마지막: ${mine[mine.length - 1].summary ?? ''}` } : null
  if (mine.length) return { tone: 'ok', text: mine.map((r) => r.summary).filter(Boolean).join(' · ') || '완료 (알릴 것 없음)' }
  return passed ? { tone: 'none', text: '기록 없음' } : null
}
