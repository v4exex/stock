import { toEok } from './chartData.js'

// 차트 왼쪽 위 표시줄: 마우스를 올린 날(없으면 마지막 날)의 시가 · 고가 · 저가 · 종가 · 등락률 · 거래대금 · 지수
// notes: 그날 체결 · 악재 공시 글 (둘째 줄부터, { text, tone })
const won = (n) => n.toLocaleString('ko-KR')
const tone = (change) => (change > 0 ? 'is-up' : change < 0 ? 'is-down' : '')

function Item({ label, value, className = '' }) {
  return (
    <span className="chart-legend-item">
      <span className="chart-legend-label">{label}</span> <span className={className}>{value}</span>
    </span>
  )
}

function ChartLegend({ info, indexName, notes = [] }) {
  if (!info) return null
  const cls = tone(info.change)
  return (
    <div className="chart-legend">
      <span className="chart-legend-date">{info.date}</span>
      <Item label="시" value={won(info.open)} />
      <Item label="고" value={won(info.high)} />
      <Item label="저" value={won(info.low)} />
      <Item label="종" value={won(info.close)} className={cls} />
      {info.change !== null && <span className={cls}>{info.change > 0 ? '+' : ''}{(info.change * 100).toFixed(2)}%</span>}
      <Item label="거래대금" value={toEok(info.value)} />
      {indexName && info.index !== null && <Item label={indexName} value={info.index.toLocaleString('ko-KR', { maximumFractionDigits: 2 })} />}
      {notes.map((note, i) => <span key={i} className={`chart-legend-note ${note.tone}`}>{note.text}</span>)}
    </div>
  )
}

export default ChartLegend
