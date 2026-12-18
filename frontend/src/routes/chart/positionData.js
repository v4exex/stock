// 내 포지션(GET /api/chart/{code}/position, admin) → 차트 마커 · 가로선 (순수 함수, spec/05-차트.md)
const won = (n) => n.toLocaleString('ko-KR')
export const POSITION_COLORS = { buy: '#ffb020', sell: '#2dd4bf', avg: '#e8e8ec', takeProfit: '#2dd4bf', second: '#3182f6' }

// 체결 마커: 매수 ▲(캔들 아래) · 매도 ▼(캔들 위). 차트에 있는 날짜만 (마커 날짜는 캔들 날짜와 같아야 한다)
export function positionMarkers(position, rows) {
  const days = new Set(rows.map((r) => r.stck_bsop_date))
  return (position?.executions ?? [])
    .filter((e) => days.has(e.ord_dt))
    .map((e) => {
      const buy = e.side === 'buy'
      return {
        time: e.ord_dt, position: buy ? 'belowBar' : 'aboveBar', shape: buy ? 'arrowUp' : 'arrowDown',
        color: buy ? POSITION_COLORS.buy : POSITION_COLORS.sell, text: `${e.label} ${won(e.qty)}주`,
      }
    })
}

// 지금 진행 중인 1차 기록: 체결됐고 보유 만기가 오늘 이후인 것 중 마지막. 없으면 null (지난 매매는 마커만 남는다)
export function activeEntry(position, today) {
  const live = (position?.entries ?? []).filter((e) => e.filled_dt && e.expiry_dt >= today)
  return live[live.length - 1] ?? null
}

// 진행 중인 기록의 가로선: 평단 · 익절 참고(1차 평단 기준) · 취소하지 않은 2차 예약
export function positionLines(position, today) {
  const entry = activeEntry(position, today)
  if (!entry?.avg_price) return []
  return [
    { price: entry.avg_price, color: POSITION_COLORS.avg, width: 1, style: 'solid', label: true, title: `평단 ${won(entry.avg_price)}` },
    ...entry.take_profits.map((t) => ({ price: t.price, color: POSITION_COLORS.takeProfit, width: 1, style: 'dashed', label: true, title: `익절 +${t.pct}%` })),
    ...entry.seconds.filter((s) => !s.cancelled).map((s) => ({ price: s.price, color: POSITION_COLORS.second, width: 1, style: 'dashed', label: true, title: `2차 -${s.drop_pct}%` })),
  ]
}

// 한국 시간 오늘 'YYYY-MM-DD'
export const todayKst = () => new Date().toLocaleDateString('sv-SE', { timeZone: 'Asia/Seoul' })
