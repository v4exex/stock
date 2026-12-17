import IndexTile from './IndexTile.jsx'
import { useIndices } from './useIndices.js'

// 대시보드 상단: 지수 칸들을 촘촘한 격자로 가로로 흘린다(넓은 화면에서 두 줄). 국내 지수 칸 안에 투자자 순매수 한 줄 (spec/02-대시보드-지수.md)
function marketState(now = new Date()) {
  // 국내 정규장(평일 09:00~15:30, 한국 시간) 여부
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat('en-US', { timeZone: 'Asia/Seoul', weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false })
      .formatToParts(now).map((p) => [p.type, p.value]),
  )
  const minutes = Number(parts.hour) * 60 + Number(parts.minute)
  const weekday = !['Sat', 'Sun'].includes(parts.weekday)
  return weekday && minutes >= 540 && minutes < 930 ? '장중' : '장 마감'
}

const timeOf = (iso) => (iso ? iso.slice(11, 16) : '')

// 칸 순서 (넓은 화면에서 5칸씩 두 줄). 윗줄: 국내 · 환율 · 금 · 비트코인, 아랫줄: 미국 지수 · VIX
// 여기에 없는 지수가 서버에 새로 생기면 맨 뒤에 붙는다
const ORDER = ['KOSPI', 'KOSDAQ', 'USDKRW', 'GOLD', 'BTC', 'NASDAQ', 'NDX', 'SPX', 'DJI', 'VIX']

const byOrder = (quotes) => {
  const rank = (q) => (ORDER.includes(q.key) ? ORDER.indexOf(q.key) : ORDER.length)
  return [...quotes].sort((a, b) => rank(a) - rank(b))
}

function PanelHead({ fetchedAt }) {
  const state = marketState()
  return (
    <div className="panel-head">
      <h2 className="panel-title">시장</h2>
      <span className={`market-state ${state === '장중' ? 'is-open' : ''}`}>{state}</span>
      {fetchedAt && <span className="panel-meta">{timeOf(fetchedAt)} 기준</span>}
    </div>
  )
}

function MarketPanel() {
  const { quotes, fetchedAt, error, loading } = useIndices()
  return (
    <section className="panel market" aria-busy={loading}>
      <PanelHead fetchedAt={fetchedAt} />
      {error && <p className="panel-error">지수를 불러오지 못했습니다: {error}. 서버(uv run fastapi dev)가 켜져 있는지 확인하세요.</p>}
      {loading && !quotes.length && <p className="panel-meta">불러오는 중…</p>}
      <div className="market-grid">
        {byOrder(quotes).map((q) => <IndexTile key={q.key} quote={q} />)}
      </div>
    </section>
  )
}

export default MarketPanel
