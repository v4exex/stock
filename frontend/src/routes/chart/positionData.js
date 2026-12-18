// 내 포지션(GET /api/chart/{code}/position, admin) → 차트 마커 · 가로선 (순수 함수, spec/05-차트.md)
const won = (n) => n.toLocaleString('ko-KR')
export const POSITION_COLORS = { buy: '#ffb020', sell: '#2dd4bf', avg: '#e8e8ec', takeProfit: '#2dd4bf', second: '#3182f6' }

// 체결 마커: 매수 ▲(캔들 아래) · 매도 ▼(캔들 위), 글자 없이 화살표만. 차트에 있는 날짜만 (마커 날짜는 캔들 날짜와 같아야 한다)
// 무엇을 몇 주 샀는지는 마우스를 올리면 표시줄에 나온다 (executionNotes)
export function positionMarkers(position, rows) {
  const days = new Set(rows.map((r) => r.stck_bsop_date))
  return (position?.executions ?? [])
    .filter((e) => days.has(e.ord_dt))
    .map((e) => {
      const buy = e.side === 'buy'
      return { time: e.ord_dt, position: buy ? 'belowBar' : 'aboveBar', shape: buy ? 'arrowUp' : 'arrowDown', color: buy ? POSITION_COLORS.buy : POSITION_COLORS.sell }
    })
}

// 날짜 → 그날 체결 글들 (표시줄용). 예: '1차 매수 3주 @90,000'
export function executionNotes(position) {
  const notes = new Map()
  for (const e of position?.executions ?? []) {
    const what = e.label === '매도' || e.label === '매수' ? e.label : `${e.label} 매수`
    const text = `${what} ${won(e.qty)}주${e.avg_price ? ` @${won(e.avg_price)}` : ''}`
    notes.set(e.ord_dt, [...(notes.get(e.ord_dt) ?? []), { text, side: e.side }])
  }
  return notes
}

// 보유 중일 때만(holding, 저장된 체결로 계산한 지금 수량 · 평단) 가로선: 실제 평단 · 익절 참고(실제 평단 기준) · 이 보유를 연 RN 기록의 취소 안 한 2차 예약
// 다 팔았으면 빈 목록 (체결 마커만 남는다)
export function positionLines(position) {
  const holding = position?.holding
  if (!holding) return []
  const entry = holding.entry && position.entries.find((e) => e.ord_dt === holding.entry.ord_dt && e.odno === holding.entry.odno)
  return [
    { price: holding.avg_price, color: POSITION_COLORS.avg, width: 1, style: 'solid', label: true, title: `평단 ${won(holding.avg_price)} · ${won(holding.qty)}주` },
    ...holding.take_profits.map((t) => ({ price: t.price, color: POSITION_COLORS.takeProfit, width: 1, style: 'dashed', label: true, title: `익절 +${t.pct}%` })),
    ...(entry?.seconds ?? []).filter((s) => !s.cancelled).map((s) => ({ price: s.price, color: POSITION_COLORS.second, width: 1, style: 'dashed', label: true, title: `2차 -${s.drop_pct}%` })),
  ]
}
