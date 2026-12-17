import InvestorFlow from './InvestorFlow.jsx'
import Sparkline from './Sparkline.jsx'
import { formatChange, formatPrice } from './quote.js'

// 지수 한 칸: 미니 차트 · 이름 · 현재값 · 전일 대비 (+ 국내 지수는 투자자별 순매수)
function IndexTile({ quote }) {
  if (!quote.ok) {
    return (
      <div className="tile is-error" title={quote.error}>
        <span className="tile-name">{quote.name}</span>
        <span className="tile-error">불러오지 못함</span>
      </div>
    )
  }
  return (
    <div className="tile-wrap">
      <div className="tile">
        <Sparkline values={quote.series} dir={quote.dir} />
        <div className="tile-text">
          <span className="tile-name">{quote.name}</span>
          <span className="tile-price">{formatPrice(quote)}</span>
          <span className={`tile-change is-${quote.dir}`}>{formatChange(quote)}</span>
        </div>
      </div>
      <InvestorFlow flow={quote.flow} error={quote.flowError} />
    </div>
  )
}

export default IndexTile
