import IndexTile from './IndexTile.jsx'
import { groupQuotes } from './quote.js'
import { useIndices } from './useIndices.js'

// 대시보드 상단: 국내 · 미국 · 환율·변동성 지수 판 (spec/02-대시보드-지수.md)
const GROUP_NOTE = { 미국: '전일 종가' }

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
      <div className="market-groups">
        {groupQuotes(quotes).map((group) => (
          <div className="market-group" key={group.name}>
            <h3 className="group-name">
              {group.name}
              {GROUP_NOTE[group.name] && <span className="group-note">{GROUP_NOTE[group.name]}</span>}
            </h3>
            {group.items.map((q) => <IndexTile key={q.key} quote={q} />)}
          </div>
        ))}
      </div>
    </section>
  )
}

export default MarketPanel
