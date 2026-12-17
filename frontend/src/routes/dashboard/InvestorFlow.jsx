import { formatEok } from './quote.js'

// 투자자별 순매수 한 줄 (토스처럼 코스피 · 코스닥 칸 안에 작게). 순매수 빨강 · 순매도 파랑. 단위 억 원
// 칸이 좁아 '외국인'은 증권가 줄임말 '외인'으로 쓴다
const SHORT = { 외국인: '외인' }

function InvestorFlow({ flow, error }) {
  if (error) return <p className="flow-line is-missing">수급을 불러오지 못함</p>
  if (!flow) return null
  return (
    <p className="flow-line" title="투자자별 순매수 (억 원)" aria-label="투자자별 순매수">
      {flow.rows.map((r) => (
        <span key={r.label} className="flow-item">
          <span className="flow-label">{SHORT[r.label] ?? r.label}</span>
          <span className={r.eok >= 0 ? 'is-up' : 'is-down'}>{formatEok(r.eok)}</span>
        </span>
      ))}
    </p>
  )
}

export default InvestorFlow
