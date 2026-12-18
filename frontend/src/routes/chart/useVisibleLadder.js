import { useEffect } from 'react'

// RN선: 지금 오른쪽 가격축에 보이는 범위 안에 든 선만 그린다 (12-18). 끌기 · 확대로 범위가 바뀌면 다시 맞춘다
// api: { chart, series }, lines: ladderLines(data) (서버가 보낸 RN선 후보 전부), draw: 선 한 개를 그려 IPriceLine을 돌려주는 함수
export function useVisibleLadder(api, lines, draw) {
  useEffect(() => {
    if (!api) return undefined
    const { chart, series } = api
    const shown = new Map()   // 가격 → 그린 선
    let frame = 0
    const sync = () => {
      const top = series.coordinateToPrice(0)
      const bottom = series.coordinateToPrice(chart.panes()[0].getHeight())
      if (top === null || bottom === null) return
      const visible = new Set(lines.filter((l) => l.price >= bottom && l.price <= top).map((l) => l.price))
      for (const [price, line] of shown) {
        if (!visible.has(price)) {
          series.removePriceLine(line)
          shown.delete(price)
        }
      }
      for (const l of lines) if (visible.has(l.price) && !shown.has(l.price)) shown.set(l.price, draw(series, l))
    }
    const update = () => {
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(sync)
    }
    chart.timeScale().subscribeVisibleLogicalRangeChange(update)
    chart.timeScale().subscribeSizeChange(update)
    chart.subscribeCrosshairMove(update)   // 세로축만 늘이고 줄일 때는 다른 알림이 없어 마우스 움직임으로 잡는다
    update()
    return () => {
      cancelAnimationFrame(frame)
      chart.timeScale().unsubscribeVisibleLogicalRangeChange(update)
      chart.timeScale().unsubscribeSizeChange(update)
      chart.unsubscribeCrosshairMove(update)
    }
  }, [api, lines, draw])
}
