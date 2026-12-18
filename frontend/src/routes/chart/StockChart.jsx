import { useEffect, useRef } from 'react'
import { CandlestickSeries, HistogramSeries, LineSeries, LineStyle, createChart } from 'lightweight-charts'
import { ENVELOPE, candleData, chartLines, envelopeLower, toMillionShort, tradeValueData } from './chartData.js'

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

function chartOptions(compact) {
  return {
    autoSize: true,
    layout: {
      background: { color: 'transparent' },
      textColor: COLORS.text,
      fontFamily: "'Pretendard Variable', Pretendard, system-ui, sans-serif",
      fontSize: compact ? 10 : 12,
      attributionLogo: true,
    },
    grid: { vertLines: { color: COLORS.grid }, horzLines: { color: COLORS.grid } },
    rightPriceScale: { borderColor: COLORS.border },
    timeScale: { borderColor: COLORS.border, rightOffset: compact ? 2 : 6 },
    localization: { locale: 'ko-KR', priceFormatter: (p) => Math.round(p).toLocaleString('ko-KR') },
    handleScroll: !compact,
    handleScale: !compact,
  }
}

function addCandles(chart) {
  return chart.addSeries(CandlestickSeries, {
    upColor: COLORS.up, downColor: COLORS.down, borderUpColor: COLORS.up, borderDownColor: COLORS.down,
    wickUpColor: COLORS.up, wickDownColor: COLORS.down, priceLineVisible: false,
  })
}

function addTradeValue(chart) {
  // 아래 칸: 거래대금 (백만 원 단위, K · M)
  const value = chart.addSeries(HistogramSeries, {
    priceFormat: { type: 'custom', formatter: toMillionShort, minMove: 1 }, priceLineVisible: false, lastValueVisible: false,
  }, 1)
  chart.panes()[1].setHeight(90)
  return value
}

function addEnvelope(chart) {
  // 엔벨로프(20, 20%) 하단선. 마지막 값 표시 · 십자선 표시는 끈다(가격선 라벨과 겹치지 않게)
  return chart.addSeries(LineSeries, {
    color: ENVELOPE.color, lineWidth: 2, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false,
  })
}

function drawLines(series, lines) {
  for (const line of lines) {
    series.createPriceLine({
      price: line.price, color: line.color, lineWidth: line.width, lineStyle: STYLE[line.style],
      axisLabelVisible: line.label, title: line.title,
    })
  }
}

function StockChart({ data, height = 520, compact = false }) {
  const box = useRef(null)
  useEffect(() => {
    const chart = createChart(box.current, chartOptions(compact))
    const candles = addCandles(chart)
    candles.setData(candleData(data.rows))
    if (!compact) addTradeValue(chart).setData(tradeValueData(data.rows))
    addEnvelope(chart).setData(envelopeLower(data.rows))
    drawLines(candles, chartLines(data, compact))
    chart.timeScale().fitContent()
    return () => chart.remove()
  }, [data, compact])
  return <div ref={box} className="stock-chart" style={{ height }} />
}

export default StockChart
