// 차트 위 배지(매수 · 매도 · 공시)와 말풍선 글 (순수 함수, spec/05). 그리는 것은 ChartBadges.jsx
// 같은 날 · 같은 종류는 배지 하나로 묶고, 말풍선에 줄을 늘린다
import { executionNotes } from './positionData.js'

export const BADGE_TEXT = { buy: '매수', sell: '매도', disclosure: '악재' }

function grouped(entries) {
  const map = new Map()
  for (const [key, item, line] of entries) {
    const found = map.get(key) ?? { ...item, lines: [] }
    found.lines.push(line)
    map.set(key, found)
  }
  return [...map.values()]
}

// 배지 목록: { key, time, kind, price(붙일 가격: 매수는 저가 아래, 매도 · 공시는 고가 위), lines }. 차트에 있는 날짜만
export function badgeItems(position, disclosures, rows, showDisclosures) {
  const day = new Map(rows.map((r) => [r.stck_bsop_date, r]))
  const trades = [...executionNotes(position)].flatMap(([time, notes]) =>
    day.has(time) ? notes.map((n) => [`${time}:${n.side}`, { key: `${time}:${n.side}`, time, kind: n.side, price: n.side === 'buy' ? day.get(time).stck_lwpr : day.get(time).stck_hgpr }, n.text]) : [])
  const discs = showDisclosures ? (disclosures ?? []).filter((d) => day.has(d.data_dt)).map((d) =>
    [`${d.data_dt}:disclosure`, { key: `${d.data_dt}:disclosure`, time: d.data_dt, kind: 'disclosure', price: day.get(d.data_dt).stck_hgpr }, `${d.label} — ${d.title}`]) : []
  return grouped([...trades, ...discs])
}

// 화면 좌표 붙이기: x는 날짜, y는 가격. 매수는 캔들 아래, 매도 · 공시는 캔들 위에 쌓는다. 가격 칸 밖이면 뺀다
export function placeBadges(items, toX, toY, paneHeight, gap = 6, height = 18) {
  const stacked = new Map()
  return items.flatMap((item) => {
    const x = toX(item.time)
    const y = toY(item.price)
    if (x === null || y === null) return []
    const n = item.kind === 'buy' ? 0 : (stacked.get(item.time) ?? 0)
    if (item.kind !== 'buy') stacked.set(item.time, n + 1)
    const top = item.kind === 'buy' ? y + gap : y - gap - height * (n + 1) - 2 * n
    return top < 0 || top > paneHeight - height ? [] : [{ ...item, x, top }]
  })
}

export const hasDisclosureInRange = (disclosures, rows) => {
  const days = new Set(rows.map((r) => r.stck_bsop_date))
  return (disclosures ?? []).some((d) => days.has(d.data_dt))
}
