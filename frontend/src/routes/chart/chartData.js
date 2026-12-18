// GET /api/chart/{code} 응답 → 차트에 넣을 값 (순수 함수). 일봉 필드 이름은 한투 그대로(stck_*)
export const candleData = (rows) =>
  rows.map((r) => ({ time: r.stck_bsop_date, open: r.stck_oprc, high: r.stck_hgpr, low: r.stck_lwpr, close: r.stck_clpr }))

// 아래 칸 거래대금(원). 한 가지 색, 큰 거래대금(1,500억 이상)인 날만 다른 색
export const TRADE_VALUE = { big: 150_000_000_000, color: 'rgba(141, 141, 153, 0.45)', bigColor: '#9b7bff' }
export const tradeValueData = (rows) =>
  rows.map((r) => ({
    time: r.stck_bsop_date,
    value: r.acml_tr_pbmn,
    color: r.acml_tr_pbmn >= TRADE_VALUE.big ? TRADE_VALUE.bigColor : TRADE_VALUE.color,
  }))

// 원 → 키움처럼 백만 원 단위에 K · M (1,500억 = 150,000백만 = '150K', 1조 = '1M', 30억 = '3,000')
const trimZero = (text) => text.replace(/\.0$/, '')
export function toMillionShort(won) {
  const million = won / 1_000_000
  if (million >= 1_000_000) return `${trimZero((million / 1_000_000).toFixed(1))}M`
  if (million >= 1_000) return `${Math.round(million / 1_000).toLocaleString('ko-KR')}K`
  return Math.round(million).toLocaleString('ko-KR')
}

// 엔벨로프 하단선: 종가 period일 단순이동평균 × (1 - pct). 앞 period-1일은 평균이 없어 비운다
export const ENVELOPE = { period: 20, pct: 0.2, color: '#f04452' }
export function envelopeLower(rows, period = ENVELOPE.period, pct = ENVELOPE.pct) {
  return rows.slice(period - 1).map((r, i) => {
    const window = rows.slice(i, i + period)
    const mean = window.reduce((sum, w) => sum + w.stck_clpr, 0) / period
    return { time: r.stck_bsop_date, value: mean * (1 - pct) }
  })
}

const won = (n) => n.toLocaleString('ko-KR')
const RN_COLOR = '#e0b341'   // RN선: 캔들(빨강 · 파랑) · 엔벨로프(빨강)와 겹치지 않는 금색
const RN_FAINT = 'rgba(224, 179, 65, 0.45)'   // 주된 선이 아닌 RN선 (선 두께는 1px가 최소라 흐린 색 · 점선으로 얇게 보인다)

// 주된 RN선: 마지막 종가 바로 아래 선 · 바로 위 선 (같은 값이면 그 선과 위 선)
export function mainLadder(ladder, close) {
  const below = ladder.filter((p) => p <= close)
  const above = ladder.filter((p) => p > close)
  return new Set([below[below.length - 1], above[0]].filter((p) => p !== undefined))
}

// RN선 후보 전부 (그리는 것은 지금 가격축 범위 안의 것만, useVisibleLadder). 주된 두 선은 2px 금색 점선, 나머지는 1px 흐린 점점선. 선 위 글자 없이 축에 값만
// style: solid · dashed · dotted, label: 오른쪽 축에 값 표시
export function ladderLines(data, compact = false) {
  const ladder = data.ladder || []
  const main = mainLadder(ladder, data.rows[data.rows.length - 1]?.stck_clpr ?? 0)
  return ladder.map((price) => main.has(price)
    ? { price, color: RN_COLOR, width: 2, style: 'dashed', label: !compact, title: '' }
    : { price, color: RN_FAINT, width: 1, style: 'dotted', label: !compact, title: '' })
}

// 지금 RN 후보의 매수가 · 2차 참고가. 후보가 아니면 빈 목록 (화면에서 'RN' 체크를 켰을 때만 그린다)
export function rnCandidateLines(data, compact = false) {
  const rn = data.rn
  if (!rn) return []
  return [
    { price: rn.zone_price, color: '#f04452', width: 2, style: 'solid', label: true, title: `매수가 ${won(rn.zone_price)}` },
    { price: rn.second_price, color: '#3182f6', width: 1, style: 'dashed', label: !compact, title: `2차 참고 ${won(rn.second_price)}` },
  ]
}

// 지수 일봉(GET /api/chart의 index.rows) → 선 데이터
export const indexData = (rows) => rows.map((r) => ({ time: r.stck_bsop_date, value: r.bstp_nmix_prpr }))

// 차트 시각(문자열 'YYYY-MM-DD' 또는 { year, month, day }) → 'YYYY-MM-DD'
const pad = (n) => String(n).padStart(2, '0')
export const dateKey = (time) => (typeof time === 'string' ? time : `${time.year}-${pad(time.month)}-${pad(time.day)}`)

// 마우스를 올린 날의 정보 (왼쪽 위 표시줄). 날짜 → { date, open, high, low, close, change(전일 대비 비율 · 첫날은 null), value, index }
export function legendByDate(data) {
  const indexOf = new Map((data.index?.rows ?? []).map((r) => [r.stck_bsop_date, r.bstp_nmix_prpr]))
  return new Map(data.rows.map((r, i) => {
    const prev = data.rows[i - 1]
    return [r.stck_bsop_date, {
      date: r.stck_bsop_date, open: r.stck_oprc, high: r.stck_hgpr, low: r.stck_lwpr, close: r.stck_clpr,
      change: prev ? (r.stck_clpr - prev.stck_clpr) / prev.stck_clpr : null,
      value: r.acml_tr_pbmn, index: indexOf.get(r.stck_bsop_date) ?? null,
    }]
  }))
}

// 원 → '1,670억' (표시줄용. 1억 미만은 0억)
export const toEok = (won) => `${Math.round(won / 100_000_000).toLocaleString('ko-KR')}억`
