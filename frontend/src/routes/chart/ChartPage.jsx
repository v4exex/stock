import { useState } from 'react'
import { useNavigate, useParams } from 'react-router'
import { isAdmin } from '../session.js'
import StockChart from './StockChart.jsx'
import { useChart } from './useChart.js'
import { usePosition } from './usePosition.js'

// 차트 메뉴 (spec/05-차트.md): /chart/종목코드. 대시보드 후보 · 추천에서 종목을 누르면 여기로 온다
const won = (n) => n.toLocaleString('ko-KR')

function CodeForm({ code }) {
  const navigate = useNavigate()
  const [text, setText] = useState(code || '')
  const submit = (event) => {
    event.preventDefault()
    const next = text.trim()
    if (/^\d{6}$/.test(next)) navigate(`/chart/${next}`)
  }
  return (
    <form className="chart-form" onSubmit={submit}>
      <input className="form-control chart-input" inputMode="numeric" maxLength={6} placeholder="종목코드 6자리 (예: 009150)"
        aria-label="종목코드" value={text} onChange={(e) => setText(e.target.value)} />
      <button type="submit" className="btn chart-go" disabled={!/^\d{6}$/.test(text.trim())}>보기</button>
    </form>
  )
}

function RnSummary({ rn, close }) {
  if (!rn) return null
  const gap = (rn.zone_price - close) / close
  return (
    <p className="chart-rn">
      <span className="chart-rn-tag">RN 후보</span>
      {won(rn.lower)}선 (상단 {won(rn.upper)}) · 매수가 <strong>{won(rn.zone_price)}</strong>
      {rn.below ? ' · 이미 매수가 아래' : ` · 종가에서 ${(gap * 100).toFixed(1)}%`}
      {rn.touch_date && ` · 상단 터치 ${rn.touch_date}`}
    </p>
  )
}

function ChartHead({ data }) {
  const last = data.rows[data.rows.length - 1]
  return (
    <div className="chart-head">
      <h1 className="chart-title">
        {data.name || data.code} <span className="chart-code">{data.code}</span>
      </h1>
      <p className="chart-meta">종가 {won(last.stck_clpr)}원 · {last.stck_bsop_date} 기준 · 최근 {data.rows.length}거래일</p>
      <RnSummary rn={data.rn} close={last.stck_clpr} />
    </div>
  )
}

function ChartPage() {
  const { code } = useParams()
  const { data, error, loading } = useChart(code)
  const mine = usePosition(code, isAdmin())   // 내 포지션: admin만
  const positionError = mine.error || mine.position?.error
  return (
    <section className="chart-page">
      <CodeForm key={code} code={code} />
      {!code && <p className="panel-meta">종목코드를 넣거나, 대시보드의 후보 · 추천에서 종목을 누르세요.</p>}
      {loading && <p className="panel-meta">불러오는 중…</p>}
      {error && <p className="panel-error">{error}</p>}
      {data && (
        <div className="panel chart-panel">
          <ChartHead data={data} />
          {positionError && <p className="panel-error">{positionError}</p>}
          <StockChart data={data} position={mine.position} height={data.index ? 650 : 560} />
        </div>
      )}
    </section>
  )
}

export default ChartPage
