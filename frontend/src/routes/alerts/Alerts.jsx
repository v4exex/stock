import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import { getSeenId, markSeen } from './alertsSeen.js'
import { useAlerts } from './useAlerts.js'

// 알림 화면 (spec/01 "/alerts", admin): 텔레그램으로 보낸 것 중 행동이 필요하거나 문제가 생긴 알림을 최신순으로
// 열면 모두 읽음이 되고, 이번에 새로 온 알림은 표시해 둔다. 누르면 관련 화면(종목 차트 · 작업 로그 · 대시보드)으로 간다
const KIND = {
  candidates: { label: '후보', icon: 'bi-stars' },
  trade: { label: '매매', icon: 'bi-arrow-left-right' },
  expiry: { label: '만기', icon: 'bi-hourglass-split' },
  failure: { label: '문제', icon: 'bi-exclamation-triangle-fill' },
}

const timeText = (iso) => `${iso.slice(5, 10).replace('-', '/')} ${iso.slice(11, 16)}`

function AlertItem({ alert, isNew }) {
  const navigate = useNavigate()
  const kind = KIND[alert.kind] ?? { label: alert.kind, icon: 'bi-bell' }
  const go = alert.link ? () => navigate(alert.link) : undefined
  return (
    <li className={`alert-item is-${alert.kind}${isNew ? ' is-new' : ''}${go ? ' is-link' : ''}`} onClick={go}>
      <div className="alert-head">
        <span className="alert-kind"><i className={`bi ${kind.icon}`} aria-hidden="true" /> {kind.label}</span>
        <span className="alert-time">{timeText(alert.created_at)}</span>
        {isNew && <span className="alert-new">새 알림</span>}
        {go && <i className="bi bi-chevron-right alert-go" aria-hidden="true" />}
      </div>
      <p className="alert-text">{alert.text}</p>
    </li>
  )
}

function Alerts() {
  const { alerts, error, loading } = useAlerts()
  const [seenBefore] = useState(getSeenId)   // 이 화면을 열기 전까지 본 곳. 그 뒤 알림을 '새 알림'으로 표시한다
  useEffect(() => {
    if (alerts.length) markSeen(alerts)
  }, [alerts])
  return (
    <section className="alerts-page">
      <h1 className="today-date">알림</h1>
      <p className="today-lead">체결 · 2차 예약 · 만기 · 새 후보 · 문제가 생긴 작업만 모았습니다. 정상으로 끝난 작업은 작업 로그에 있습니다.</p>
      {error && <p className="panel-error">알림을 불러오지 못했습니다: {error}</p>}
      {loading && <p className="panel-meta">불러오는 중…</p>}
      {!loading && !error && !alerts.length && <p className="panel-meta">아직 알림이 없습니다.</p>}
      <ol className="alert-list">
        {alerts.map((a) => <AlertItem key={a.id} alert={a} isNew={a.id > seenBefore} />)}
      </ol>
    </section>
  )
}

export default Alerts
