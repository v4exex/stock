// 악재 공시(GET /api/chart/{code}/disclosures, admin) → 차트 마커 · 표시줄 글 (순수 함수, spec/06 "차트에 어떻게 그리나")
export const DISCLOSURE_COLOR = '#ff8a3d'

// 공시 마커: 캔들 위 작은 네모, 글자 없이. 차트에 있는 날짜만, 같은 날 여러 건이면 하나
export function disclosureMarkers(disclosures, rows) {
  const days = new Set(rows.map((r) => r.stck_bsop_date))
  const marked = [...new Set((disclosures ?? []).map((d) => d.data_dt))].filter((day) => days.has(day))
  return marked.map((day) => ({ time: day, position: 'aboveBar', shape: 'square', color: DISCLOSURE_COLOR, size: 0.8 }))
}

// 날짜 → 그날 악재 공시 글들 (표시줄용). 예: '유상증자 — (주)예시 유상증자결정(주주배정)'
export function disclosureNotes(disclosures) {
  const notes = new Map()
  for (const d of disclosures ?? []) notes.set(d.data_dt, [...(notes.get(d.data_dt) ?? []), `${d.label} — ${d.title}`])
  return notes
}

// 공시가 날 휴일 · 장 마감 뒤 날짜는 차트에 없을 수 있다: 차트 범위 안 공시가 하나라도 있는지
export const hasDisclosureInRange = (disclosures, rows) => disclosureMarkers(disclosures, rows).length > 0
