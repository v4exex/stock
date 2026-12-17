import { formatEok } from './quote.js'

// 개인 · 외국인 · 기관 순매수. 0을 가운데 둔 막대: 순매수는 오른쪽 빨강, 순매도는 왼쪽 파랑. 길이는 셋 중 가장 큰 값 기준
function FlowRow({ label, eok, max }) {
  const width = max ? (Math.abs(eok) / max) * 50 : 0
  const side = eok >= 0 ? 'is-buy' : 'is-sell'
  return (
    <li className="flow-row">
      <span className="flow-label">{label}</span>
      <span className="flow-track" aria-hidden="true">
        <span className={`flow-bar ${side}`} style={{ width: `${width}%` }} />
      </span>
      <span className={`flow-value ${eok >= 0 ? 'is-up' : 'is-down'}`}>{formatEok(eok)}</span>
    </li>
  )
}

function InvestorFlow({ flow, error }) {
  if (error) return <p className="flow-note">수급을 불러오지 못함</p>
  if (!flow) return null
  const max = Math.max(...flow.rows.map((r) => Math.abs(r.eok)))
  return (
    <ul className="flow" aria-label="투자자별 순매수">
      {flow.rows.map((r) => <FlowRow key={r.label} {...r} max={max} />)}
    </ul>
  )
}

export default InvestorFlow
