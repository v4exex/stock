import { useEffect, useState } from 'react'
import { SCHEDULE, nextIndex } from './schedule.js'

// 작업 로그: 오늘 봇 · 서버가 언제 무엇을 하는지, 지금이 어디쯤인지 (한국 시간)
// 다음: 작업마다 성공 · 실패 기록(서버의 작업 기록 테이블)을 붙인다
const KST = { timeZone: 'Asia/Seoul' }

function useKoreaNow() {
  const [now, setNow] = useState(() => new Date())
  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 30_000)
    return () => clearInterval(id)
  }, [])
  return now
}

function koreaParts(date) {
  const hm = date.toLocaleTimeString('ko-KR', { ...KST, hour: '2-digit', minute: '2-digit', hour12: false })
  const weekday = date.toLocaleDateString('ko-KR', { ...KST, weekday: 'short' })
  const day = date.toLocaleDateString('ko-KR', { ...KST, month: 'long', day: 'numeric' })
  const [h, m] = hm.split(':').map(Number)
  return { hm, day, weekday, minutes: h * 60 + m, weekend: weekday === '토' || weekday === '일' }
}

function ScheduleRow({ item, state }) {
  return (
    <li className={`schedule-row is-${state}`}>
      <span className="schedule-at">{item.at}</span>
      <span className="schedule-title">{item.title}</span>
      {item.detail && <span className="schedule-detail">{item.detail}</span>}
    </li>
  )
}

function NowMarker({ hm }) {
  return (
    <li className="schedule-now" aria-label={`지금 ${hm}`}>
      <span className="schedule-at">{hm}</span>
      <span className="schedule-title">지금</span>
    </li>
  )
}

function Jobs() {
  const now = koreaParts(useKoreaNow())
  const items = now.weekend ? SCHEDULE.filter((item) => item.weekend) : SCHEDULE
  const next = nextIndex(items, now.minutes)
  return (
    <section className="today">
      <h1 className="today-date">
        {now.day} <span className="today-weekday">{now.weekday}요일</span>
      </h1>
      <p className="today-lead">
        {now.weekend ? '주말에는 새벽 백업만 돕니다.' : '오늘 봇이 하는 일입니다. 알림은 텔레그램으로 옵니다.'}
      </p>
      <ol className="schedule">
        {items.map((item, i) => [
          i === next && <NowMarker key="now" hm={now.hm} />,
          <ScheduleRow key={item.at + item.title} item={item} state={i < next ? 'done' : 'todo'} />,
        ])}
        {next === items.length && <NowMarker hm={now.hm} />}
      </ol>
    </section>
  )
}

export default Jobs
