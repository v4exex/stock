// GET /api/chart/{code} 응답 → 차트에 넣을 값 (순수 함수). 일봉 필드 이름은 한투 그대로(stck_*)
export const candleData = (rows) =>
  rows.map((r) => ({ time: r.stck_bsop_date, open: r.stck_oprc, high: r.stck_hgpr, low: r.stck_lwpr, close: r.stck_clpr }))

export const volumeData = (rows, colors) =>
  rows.map((r) => ({
    time: r.stck_bsop_date,
    value: r.acml_vol,
    color: r.stck_clpr >= r.stck_oprc ? `${colors.up}66` : `${colors.down}66`,
  }))

const won = (n) => n.toLocaleString('ko-KR')

// 그릴 가로선들. 사다리(라운드넘버)는 흐리게, 지금 후보 선과 매수가는 진하게
// style: solid · dashed · dotted, label: 오른쪽 축에 값 표시
export function chartLines(data, compact = false) {
  const rn = data.rn
  const candidate = rn ? new Set([rn.lower, rn.upper]) : new Set()
  const ladder = (data.ladder || [])
    .filter((price) => !candidate.has(price))
    .map((price) => ({ price, color: 'rgba(255, 255, 255, 0.18)', width: 1, style: 'dotted', label: false, title: compact ? '' : won(price) }))
  if (!rn) return ladder
  return [
    ...ladder,
    { price: rn.upper, color: 'rgba(255, 255, 255, 0.45)', width: 1, style: 'dashed', label: !compact, title: `상단 ${won(rn.upper)}` },
    { price: rn.lower, color: '#e8e8ec', width: 2, style: 'solid', label: !compact, title: `RN ${won(rn.lower)}` },
    { price: rn.zone_price, color: '#f04452', width: 2, style: 'solid', label: true, title: `매수가 ${won(rn.zone_price)}` },
    { price: rn.second_price, color: '#3182f6', width: 1, style: 'dashed', label: !compact, title: `2차 참고 ${won(rn.second_price)}` },
  ]
}
