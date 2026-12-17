import InvestorFlow from './InvestorFlow.jsx'
import Sparkline from './Sparkline.jsx'
import { formatChange, formatPrice } from './quote.js'

// 지수 한 칸 (촘촘하게): 미니 차트 왼쪽 · 이름 / 현재값 / 전일 대비 오른쪽. note가 있으면 이름 옆에 작게 (미국 지수 '전일')
// 국내 지수는 칸 맨 아래에 투자자별 순매수 한 줄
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
    <div className="tile">
      <Sparkline values={quote.series} dir={quote.dir} />
      <div className="tile-text">
        <span className="tile-name">
          {quote.name}
          {quote.note && <span className="tile-note">{quote.note}</span>}
        </span>
        <span className="tile-price">{formatPrice(quote)}</span>
        <span className={`tile-change is-${quote.dir}`}>{formatChange(quote)}</span>
      </div>
      <InvestorFlow flow={quote.flow} error={quote.flowError} />
    </div>
  )
}

export default IndexTile
