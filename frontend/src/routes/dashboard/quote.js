// /api/market/indices 한 항목 → 화면에 쓰는 값. 국내(bstp_nmix_*)와 해외(ovrs_nmix_*) 필드 이름 차이를 여기서만 안다
// prdy_vrss_sign: 1 상한 · 2 상승 · 3 보합 · 4 하한 · 5 하락
const FIELDS = {
  U: { price: 'bstp_nmix_prpr', change: 'bstp_nmix_prdy_vrss', rate: 'bstp_nmix_prdy_ctrt' },
  N: { price: 'ovrs_nmix_prpr', change: 'ovrs_nmix_prdy_vrss', rate: 'prdy_ctrt' },
  X: { price: 'ovrs_nmix_prpr', change: 'ovrs_nmix_prdy_vrss', rate: 'prdy_ctrt' },
}

const direction = (sign) => (sign === '1' || sign === '2' ? 'up' : sign === '4' || sign === '5' ? 'down' : 'flat')

export function toQuote(item) {
  if (item.error) return { ...item, ok: false }
  const f = FIELDS[item.mrkt_div]
  const o = item.output1
  return {
    key: item.key,
    name: item.name,
    group: item.group,
    ok: true,
    price: Number(o[f.price]),
    change: Math.abs(Number(o[f.change])),
    rate: Math.abs(Number(o[f.rate])),
    dir: direction(o.prdy_vrss_sign),
    series: item.output2.map((r) => Number(r[f.price])),
  }
}

// 묶음 순서는 서버가 준 순서를 따른다
export function groupQuotes(quotes) {
  const groups = []
  for (const q of quotes) {
    const g = groups.find((x) => x.name === q.group)
    if (g) g.items.push(q)
    else groups.push({ name: q.group, items: [q] })
  }
  return groups
}

const number = (value, digits) => value.toLocaleString('ko-KR', { minimumFractionDigits: digits, maximumFractionDigits: digits })
const MARK = { up: '+', down: '−', flat: '' }

export const formatPrice = (q) => number(q.price, 2)
export const formatChange = (q) => `${MARK[q.dir]}${number(q.change, 2)} (${MARK[q.dir]}${number(q.rate, 2)}%)`
