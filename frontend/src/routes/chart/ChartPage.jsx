import { useParams } from 'react-router'
import { canSeeAdmin } from '../session.js'
import CandidatePicker from './CandidatePicker.jsx'
import InvestorCard from './InvestorCard.jsx'
import SignalCard from './SignalCard.jsx'
import StockChart from './StockChart.jsx'
import StockSearch from './StockSearch.jsx'
import { useChart } from './useChart.js'
import { useDisclosures } from './useDisclosures.js'
import { usePosition } from './usePosition.js'

// 종목 메뉴 (spec/05-차트.md): /chart/종목코드. 종목명으로 찾거나, 대시보드 후보 · 추천에서 종목을 누르면 여기로 온다
const won = (n) => n.toLocaleString('ko-KR')

function RnSummary({ rn, close }) {
  if (!rn) return null
  const gap = (rn.zone_price - close) / close
  return (
    <p className="chart-rn">
      <span className="chart-rn-tag">RN 후보</span>
      {won(rn.lower)}선 (상단 {won(rn.upper)}) · 매수가 <strong>{won(rn.zone_price)}</strong>
      {rn.below ? ' · 이미 매수가 아래' : ` · 종가에서 ${(gap * 100).toFixed(1)}%`}
      {rn.touch_date && ` · 상단 터치 ${rn.touch_date} (${rn.days_since_touch}일 경과)`}
    </p>
  )
}

function ChartHead({ data }) {
  const last = data.rows[data.rows.length - 1]
  return (
    <div className="chart-head">
      <h1 className="chart-title">
        {data.name || data.code} <span className="chart-code">{data.code}</span>
      </h1>
      <p className="chart-meta">종가 {won(last.stck_clpr)}원 · {last.stck_bsop_date} 기준 · 최근 {data.rows.length}거래일</p>
      <RnSummary rn={data.rn} close={last.stck_clpr} />
    </div>
  )
}

function ChartPage() {
  const { code } = useParams()
  const { data, error, loading } = useChart(code)
  const mine = usePosition(code, canSeeAdmin())   // 내 포지션: admin만
  const disclosures = useDisclosures(code, canSeeAdmin())   // 악재 공시: admin만
  return (
    <section className="chart-page">
      <div className="chart-toolbar">
        <StockSearch />
        <CandidatePicker current={code} />
      </div>
      {!code && <p className="panel-meta">종목명을 넣거나, 대시보드의 후보 · 추천에서 종목을 누르세요.</p>}
      {loading && <p className="panel-meta">불러오는 중…</p>}
      {error && <p className="panel-error">{error}</p>}
      {data && (
        <div className="panel chart-panel">
          <ChartHead data={data} />
          {mine.error && <p className="panel-error">{mine.error}</p>}
          <div className="chart-body">
            <div className="chart-main">
              <StockChart key={data.code} data={data} position={mine.position} disclosures={disclosures} height={data.index ? 650 : 560} />
            </div>
            <aside className="chart-side">
              <SignalCard />
              <InvestorCard code={data.code} />
            </aside>
          </div>
        </div>
      )}
    </section>
  )
}

export default ChartPage
