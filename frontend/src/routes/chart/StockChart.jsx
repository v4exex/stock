import { useEffect, useMemo, useRef, useState } from 'react'
import { CandlestickSeries, HistogramSeries, LineSeries, LineStyle, createChart, createSeriesMarkers, createTextWatermark } from 'lightweight-charts'
import ChartLegend from './ChartLegend.jsx'
import { disclosureMarkers, disclosureNotes, hasDisclosureInRange } from './disclosureData.js'
import { executionNotes, positionLines, positionMarkers } from './positionData.js'
import { ENVELOPE, candleData, dateKey, envelopeLower, indexData, ladderLines, legendByDate, rnCandidateLines, toMillionShort, tradeValueData } from './chartData.js'

// 종목 일봉 차트 (TradingView Lightweight Charts v5, spec/05-차트.md). 차트 메뉴에서는 크게, AI 분석에서는 작게(compact) 쓴다
// data: GET /api/chart/{code} 응답. 기법의 선(지금은 RN)은 가격선(createPriceLine)으로 그린다
// 라이선스(Apache 2.0)상 TradingView 표기가 필요해 attributionLogo를 켜 둔다
const COLORS = {
  text: '#8d8d99',
  grid: 'rgba(255, 255, 255, 0.04)',
  border: '#2c2c35',
  up: '#f04452',
  down: '#3182f6',
}

const STYLE = { solid: LineStyle.Solid, dashed: LineStyle.Dashed, dotted: LineStyle.Dotted }
const WON_FORMAT = { type: 'custom', formatter: (p) => Math.round(p).toLocaleString('ko-KR'), minMove: 1 }

function chartOptions(compact) {
  return {
    autoSize: true,
    layout: {
      background: { color: 'transparent' },
      textColor: COLORS.text,
      fontFamily: "'Pretendard Variable', Pretendard, system-ui, sans-serif",
      fontSize: compact ? 10 : 12,
      attributionLogo: true,
      panes: { separatorColor: COLORS.border },
    },
    grid: { vertLines: { color: COLORS.grid }, horzLines: { color: COLORS.grid } },
    rightPriceScale: { borderColor: COLORS.border },
    timeScale: { borderColor: COLORS.border, rightOffset: compact ? 2 : 6 },
    localization: { locale: 'ko-KR' },   // 숫자 모양은 칸(시리즈)마다 priceFormat으로 (차트 전체 priceFormatter는 칸별 형식을 덮어쓴다)
    handleScroll: !compact,
    handleScale: !compact,
  }
}

function addCandles(chart) {
  return chart.addSeries(CandlestickSeries, {
    upColor: COLORS.up, downColor: COLORS.down, borderUpColor: COLORS.up, borderDownColor: COLORS.down,
    wickUpColor: COLORS.up, wickDownColor: COLORS.down, priceLineVisible: false, priceFormat: WON_FORMAT,
  })
}

const SUB_PANE_SHARE = 0.14   // 아래 칸 하나가 차트 전체 높이에서 차지하는 비율 (650px이면 약 90px)
const INDEX_COLOR = 'rgba(220, 220, 228, 0.85)'

function paneLabel(chart, paneIndex, text) {
  // 칸 왼쪽 위에 이름 (예: 코스피)
  createTextWatermark(chart.panes()[paneIndex], {
    horzAlign: 'left', vertAlign: 'top',
    lines: [{ text, color: COLORS.text, fontSize: 11, fontFamily: "'Pretendard Variable', Pretendard, system-ui, sans-serif" }],
  })
}

function addIndex(chart, index, paneIndex) {
  // 가운데 칸: 종목 시장의 지수(코스피 · 코스닥) 종가 선. 날짜축은 위 차트와 함께 움직인다
  const line = chart.addSeries(LineSeries, {
    color: INDEX_COLOR, lineWidth: 1, priceLineVisible: false, lastValueVisible: true,
    priceFormat: { type: 'custom', formatter: (p) => p.toLocaleString('ko-KR', { maximumFractionDigits: 2 }), minMove: 0.01 },
  }, paneIndex)
  line.setData(indexData(index.rows))
  line.priceScale().applyOptions({ scaleMargins: { top: 0.08, bottom: 0.08 } })   // 칸이 낮아 위아래 여백을 줄여 오르내림이 보이게
  paneLabel(chart, paneIndex, index.name)
}

function addTradeValue(chart, rows, paneIndex) {
  // 아래 칸: 거래대금 (백만 원 단위, K · M)
  const value = chart.addSeries(HistogramSeries, {
    priceFormat: { type: 'custom', formatter: toMillionShort, minMove: 1 }, priceLineVisible: false, lastValueVisible: false,
  }, paneIndex)
  value.setData(tradeValueData(rows))
  paneLabel(chart, paneIndex, '거래대금')
}

// 위 차트 아래 칸들: [지수(있으면), 거래대금] 순서로 1번 칸부터
function addSubPanes(chart, data) {
  const panes = [data.index && ((i) => addIndex(chart, data.index, i)), (i) => addTradeValue(chart, data.rows, i)].filter(Boolean)
  panes.forEach((add, i) => add(i + 1))
  // 높이는 비율로 나눈다 (setHeight는 옆 칸 높이를 가져와 칸 순서에 따라 크기가 달라진다)
  chart.panes()[0].setStretchFactor(1 - SUB_PANE_SHARE * panes.length)
  panes.forEach((_, i) => chart.panes()[i + 1].setStretchFactor(SUB_PANE_SHARE))
}

function addEnvelope(chart) {
  // 엔벨로프(20, 20%) 하단선. 마지막 값 표시 · 십자선 표시는 끈다(가격선 라벨과 겹치지 않게)
  return chart.addSeries(LineSeries, {
    color: ENVELOPE.color, lineWidth: 2, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false, priceFormat: WON_FORMAT,
  })
}

function drawLines(series, lines) {
  // 만든 가격선들을 돌려준다 (나중에 지울 수 있게)
  return lines.map((line) => series.createPriceLine({
    price: line.price, color: line.color, lineWidth: line.width, lineStyle: STYLE[line.style],
    axisLabelVisible: line.label, title: line.title,
  }))
}

// 차트 오른쪽 위 체크 (기본은 꺼짐): RN 매수가(RN 후보일 때만) · 공시(admin, 차트 기간에 악재 공시가 있을 때만)
function ChartToggle({ label, checked, onChange }) {
  return (
    <label className="chart-toggle">
      <input type="checkbox" className="form-check-input" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      {label}
    </label>
  )
}

const byTime = (a, b) => (a.time < b.time ? -1 : a.time > b.time ? 1 : 0)

// 표시줄 둘째 줄: 그날 체결 · (공시 체크를 켰으면) 악재 공시
function notesOf(day, trades, disclosures, showDisclosures) {
  const tradeNotes = (trades.get(day) ?? []).map((n) => ({ text: n.text, tone: n.side === 'buy' ? 'is-buy' : 'is-sell' }))
  const discNotes = showDisclosures ? (disclosures.get(day) ?? []).map((text) => ({ text, tone: 'is-disclosure' })) : []
  return [...tradeNotes, ...discNotes]
}

// position: 내 포지션(admin만, 없으면 null) — 체결 마커(화살표만)와 진행 중인 매매의 평단 · 익절 · 2차 예약선
// disclosures: 악재 공시(admin만) — '공시' 체크를 켜면 캔들 위 네모. 무엇인지는 마우스를 올리면 표시줄에
function StockChart({ data, position = null, disclosures = [], height = 520, compact = false }) {
  const box = useRef(null)
  const [hovered, setHovered] = useState(null)   // 마우스를 올린 날 'YYYY-MM-DD' (없으면 마지막 날을 보인다)
  const [showRn, setShowRn] = useState(false)
  const [showDisclosures, setShowDisclosures] = useState(false)
  const candlesRef = useRef(null)
  const markersRef = useRef(null)
  const legend = useMemo(() => legendByDate(data), [data])
  const trades = useMemo(() => executionNotes(position), [position])
  const discNotes = useMemo(() => disclosureNotes(disclosures), [disclosures])
  useEffect(() => {
    const chart = createChart(box.current, chartOptions(compact))
    const candles = addCandles(chart)
    candles.setData(candleData(data.rows))
    if (!compact) addSubPanes(chart, data)
    addEnvelope(chart).setData(envelopeLower(data.rows))
    drawLines(candles, ladderLines(data, compact))
    markersRef.current = createSeriesMarkers(candles, [])
    if (position) drawLines(candles, positionLines(position))
    chart.timeScale().fitContent()
    chart.subscribeCrosshairMove((param) => setHovered(param.time ? dateKey(param.time) : null))
    candlesRef.current = candles
    return () => {
      candlesRef.current = null
      markersRef.current = null
      chart.remove()
    }
  }, [data, position, compact])
  useEffect(() => {
    // 마커: 체결(늘) + 악재 공시(체크를 켰을 때). 차트를 다시 만들지 않고 마커만 바꾼다
    const markers = [...positionMarkers(position, data.rows), ...(showDisclosures ? disclosureMarkers(disclosures, data.rows) : [])]
    markersRef.current?.setMarkers(markers.sort(byTime))
  }, [data, position, disclosures, showDisclosures, compact])
  useEffect(() => {
    // RN 체크: 차트를 다시 만들지 않고 선만 더하고 지운다 (확대 · 끌기 상태가 그대로 남는다)
    const candles = candlesRef.current
    if (!candles || !showRn) return undefined
    const lines = drawLines(candles, rnCandidateLines(data, compact))
    return () => {
      if (candlesRef.current === candles) lines.forEach((line) => candles.removePriceLine(line))
    }
  }, [showRn, data, position, compact])
  const info = legend.get(hovered) ?? legend.get(data.rows[data.rows.length - 1]?.stck_bsop_date)
  const canShowDisclosures = !compact && hasDisclosureInRange(disclosures, data.rows)
  return (
    <div className="stock-chart-wrap">
      {!compact && <ChartLegend info={info} indexName={data.index?.name} notes={info ? notesOf(info.date, trades, discNotes, showDisclosures) : []} />}
      <div className="chart-toggles">
        {data.rn && <ChartToggle label="RN 매수가" checked={showRn} onChange={setShowRn} />}
        {canShowDisclosures && <ChartToggle label="공시" checked={showDisclosures} onChange={setShowDisclosures} />}
      </div>
      <div ref={box} className="stock-chart" style={{ height }} />
    </div>
  )
}

export default StockChart
