import { useEffect, useState } from 'react'
import { BADGE_TEXT, placeBadges } from './badgeData.js'

// 차트 위에 얹는 HTML 배지(매수 · 매도 · 공시). 차트를 끌거나 확대하면 다시 자리를 잡는다
// 배지에 마우스를 올리면 말풍선으로 자세한 글(체결 수량 · 가격, 공시 제목)을 보여 준다
function Badge({ badge }) {
  const [open, setOpen] = useState(false)
  return (
    <div className={`chart-badge is-${badge.kind}`} style={{ left: badge.x, top: badge.top }}
      onMouseEnter={() => setOpen(true)} onMouseLeave={() => setOpen(false)}>
      {BADGE_TEXT[badge.kind]}
      {open && (
        <div className={`chart-bubble ${badge.kind === 'buy' ? 'is-below' : 'is-above'}`}>
          <div className="chart-bubble-date">{badge.time}</div>
          {badge.lines.map((line, i) => <div key={i}>{line}</div>)}
        </div>
      )}
    </div>
  )
}

function ChartBadges({ api, items }) {
  const [placed, setPlaced] = useState([])
  useEffect(() => {
    if (!api) return undefined
    const { chart, series } = api
    let frame = 0
    const update = () => {
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(() => {
        const toX = (time) => chart.timeScale().timeToCoordinate(time)
        const toY = (price) => series.priceToCoordinate(price)
        setPlaced(placeBadges(items, toX, toY, chart.panes()[0].getHeight()))
      })
    }
    // 날짜 범위 · 크기 · 세로 확대(마우스 움직임으로 잡는다)가 바뀔 때마다 다시 잡는다
    chart.timeScale().subscribeVisibleLogicalRangeChange(update)
    chart.timeScale().subscribeSizeChange(update)
    chart.subscribeCrosshairMove(update)
    update()
    return () => {
      cancelAnimationFrame(frame)
      chart.timeScale().unsubscribeVisibleLogicalRangeChange(update)
      chart.timeScale().unsubscribeSizeChange(update)
      chart.unsubscribeCrosshairMove(update)
    }
  }, [api, items])
  return (
    <div className="chart-badges">
      {placed.map((badge) => <Badge key={badge.key} badge={badge} />)}
    </div>
  )
}

export default ChartBadges
