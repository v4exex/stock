import { useInvestors } from './useInvestors.js'

// 차트 오른쪽 아래: 수급 (investor_daily_trades). 5 · 10 · 20일 합계와 최근 10일, 외국인 · 기관 · 개인 순매수 금액(억)
const PARTIES = [['frgn_ntby_tr_pbmn', '외국인'], ['orgn_ntby_tr_pbmn', '기관'], ['prsn_ntby_tr_pbmn', '개인']]
const DAILY_ROWS = 10

// 백만 원 → '+12.3억' (100억 이상은 소수 없이)
function eok(million) {
  const v = million / 100
  const text = Math.abs(v) >= 100 ? Math.round(v).toLocaleString('ko-KR') : v.toFixed(1)
  return `${v > 0 ? '+' : ''}${text}억`
}
const tone = (v) => (v > 0 ? 'is-up' : v < 0 ? 'is-down' : '')

function AmountCells({ row }) {
  return PARTIES.map(([field]) => <td key={field} className={`num ${tone(row[field])}`}>{eok(row[field])}</td>)
}

function InvestorTable({ head, rows, labelOf }) {
  return (
    <table className="flow-table">
      <thead>
        <tr><th>{head}</th>{PARTIES.map(([field, name]) => <th key={field} className="num">{name}</th>)}</tr>
      </thead>
      <tbody>
        {rows.map((row) => <tr key={labelOf(row)}><td>{labelOf(row)}</td><AmountCells row={row} /></tr>)}
      </tbody>
    </table>
  )
}

function InvestorCard({ code }) {
  const { data, error } = useInvestors(code)
  return (
    <section className="side-card">
      <h2 className="side-title">수급 <span className="side-unit">순매수 · 억 원</span></h2>
      {error && <p className="panel-error">{error}</p>}
      {data && !data.rows.length && <p className="panel-meta">수급 데이터가 없습니다.</p>}
      {data && data.rows.length > 0 && (
        <>
          <InvestorTable head="합계" rows={data.sums} labelOf={(s) => `${s.days}일`} />
          <InvestorTable head="일자" rows={data.rows.slice(0, DAILY_ROWS)} labelOf={(r) => r.stck_bsop_date.slice(5).replace('-', '/')} />
        </>
      )}
    </section>
  )
}

export default InvestorCard
