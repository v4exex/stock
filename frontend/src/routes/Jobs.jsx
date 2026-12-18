import { useEffect, useState } from 'react'
import { itemsFor, nextIndex, otherRuns, resultOf, timeOf } from './schedule.js'
import { useJobRuns } from './useJobRuns.js'

// 작업 로그: 오늘 봇 · 서버가 언제 무엇을 하는지, 지금이 어디쯤인지 (한국 시간)
// 지난 일정에는 작업 기록(job_runs, spec/03-작업기록.md)으로 ✅ 성공 · ❌ 실패 · ⚪ 기록 없음을 붙인다
const KST = { timeZone: 'Asia/Seoul' }
const RESULT_ICON = { ok: 'bi-check-circle-fill', fail: 'bi-x-circle-fill', none: 'bi-dash-circle', count: 'bi-bell-fill' }
const WEEKDAYS = '일월화수목금토'   // toLocaleDateString weekday 'short' → 0(일) ~ 6(토)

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
  const weekdayIndex = WEEKDAYS.indexOf(weekday)
  return { hm, day, weekday, weekdayIndex, minutes: h * 60 + m, weekend: weekdayIndex % 6 === 0 }
}

function RunResult({ result }) {
  if (!result) return null
  return (
    <span className={`schedule-result is-${result.tone}`}>
      <i className={`bi ${RESULT_ICON[result.tone]}`} aria-hidden="true" />
      {result.text}
    </span>
  )
}

function ScheduleRow({ item, state, result }) {
  return (
    <li className={`schedule-row is-${state}`}>
      <span className="schedule-at">{item.at}</span>
      <span className="schedule-title">{item.title}</span>
      {item.detail && <span className="schedule-detail">{item.detail}</span>}
      <RunResult result={result} />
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

// 오늘 일정에 없는 작업의 기록 (주간 작업을 손으로 돌렸을 때 등)
function OtherRuns({ runs, names }) {
  if (!runs.length) return null
  return (
    <>
      <h2 className="today-sub">일정 밖 기록</h2>
      <ol className="schedule">
        {runs.map((r) => (
          <ScheduleRow key={r.started_at + r.job} item={{ at: timeOf(r.started_at), title: names[r.job] ?? r.job }} state="done"
            result={{ tone: r.ok ? 'ok' : 'fail', text: r.summary || (r.ok ? '완료' : '실패') }} />
        ))}
      </ol>
    </>
  )
}

function Jobs() {
  const now = koreaParts(useKoreaNow())
  const { runs, names, error } = useJobRuns()
  const items = itemsFor(now.weekdayIndex)
  const next = nextIndex(items, now.minutes)
  return (
    <section className="today">
      <h1 className="today-date">
        {now.day} <span className="today-weekday">{now.weekday}요일</span>
      </h1>
      <p className="today-lead">
        {now.weekend ? '주말에는 서버 작업만 돕니다.' : '오늘 봇이 하는 일입니다. 알림은 텔레그램으로 옵니다.'}
      </p>
      {error && <p className="panel-error">작업 기록을 불러오지 못했습니다: {error}</p>}
      <ol className="schedule">
        {items.map((item, i) => [
          i === next && <NowMarker key="now" hm={now.hm} />,
          <ScheduleRow key={item.at + item.title} item={item} state={i < next ? 'done' : 'todo'} result={resultOf(item, runs, i < next)} />,
        ])}
        {next === items.length && <NowMarker hm={now.hm} />}
      </ol>
      <OtherRuns runs={otherRuns(items, runs)} names={names} />
    </section>
  )
}

export default Jobs
