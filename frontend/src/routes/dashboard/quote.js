// /api/market/indices 한 항목 → 화면에 쓰는 값. 출처마다 다른 필드 이름을 여기서만 안다
// 한투 국내(bstp_nmix_*) · 한투 해외(ovrs_nmix_*) · 업비트(source 'upbit': trade_price · signed_change_* · change)
// 한투 prdy_vrss_sign: 1 상한 · 2 상승 · 3 보합 · 4 하한 · 5 하락 / 업비트 change: RISE · EVEN · FALL
const FIELDS = {
  U: { price: 'bstp_nmix_prpr', change: 'bstp_nmix_prdy_vrss', rate: 'bstp_nmix_prdy_ctrt' },
  N: { price: 'ovrs_nmix_prpr', change: 'ovrs_nmix_prdy_vrss', rate: 'prdy_ctrt' },
  X: { price: 'ovrs_nmix_prpr', change: 'ovrs_nmix_prdy_vrss', rate: 'prdy_ctrt' },
}

const direction = (sign) => (sign === '1' || sign === '2' ? 'up' : sign === '4' || sign === '5' ? 'down' : 'flat')
const UPBIT_DIRECTION = { RISE: 'up', FALL: 'down', EVEN: 'flat' }

function fromKis(item) {
  const f = FIELDS[item.mrkt_div]
  const o = item.output1
  return {
    price: Number(o[f.price]),
    change: Math.abs(Number(o[f.change])),
    rate: Math.abs(Number(o[f.rate])),
    dir: direction(o.prdy_vrss_sign),
    series: item.output2.map((r) => Number(r[f.price])),
    digits: 2,
    flow: toFlow(item.investor),
    flowError: item.investor_error,
  }
}

function fromUpbit(item) {
  const t = item.ticker
  return {
    price: t.trade_price,
    change: Math.abs(t.signed_change_price),
    rate: Math.abs(t.signed_change_rate * 100),
    dir: UPBIT_DIRECTION[t.change] ?? 'flat',
    series: item.candles.map((c) => c.trade_price),
    digits: 0,   // 원화 가격이라 소수점 없이
  }
}

export function toQuote(item) {
  if (item.error) return { ...item, ok: false }
  const values = item.source === 'upbit' ? fromUpbit(item) : fromKis(item)
  return { key: item.key, name: item.name, group: item.group, ok: true, ...values }
}

// 투자자별 순매수 (한투 대금은 백만 원 단위 → 억 원). 국내 지수에만 있다
const INVESTORS = [
  ['개인', 'prsn_ntby_tr_pbmn'],
  ['외국인', 'frgn_ntby_tr_pbmn'],
  ['기관', 'orgn_ntby_tr_pbmn'],
]

function toFlow(investor) {
  if (!investor) return null
  return {
    date: investor.stck_bsop_date,
    rows: INVESTORS.map(([label, field]) => ({ label, eok: Number(investor[field]) / 100 })),
  }
}

export const formatEok = (eok) => `${eok > 0 ? '+' : eok < 0 ? '−' : ''}${Math.round(Math.abs(eok)).toLocaleString('ko-KR')}억`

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

export const formatPrice = (q) => number(q.price, q.digits)
export const formatChange = (q) => `${MARK[q.dir]}${number(q.change, q.digits)} (${MARK[q.dir]}${number(q.rate, 2)}%)`
