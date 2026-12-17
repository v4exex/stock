import { useId } from 'react'

// 최근 일별 값을 작은 선 그래프로 (라이브러리 없이 SVG). 색은 오늘 방향(dir)을 따른다
const W = 96
const H = 44
const PAD = 3

function toPoints(values) {
  const min = Math.min(...values)
  const span = Math.max(...values) - min || 1
  const step = (W - PAD * 2) / Math.max(values.length - 1, 1)
  return values.map((v, i) => [PAD + i * step, PAD + (H - PAD * 2) * (1 - (v - min) / span)])
}

function Sparkline({ values, dir }) {
  const gradientId = useId()
  if (values.length < 2) return <svg className="spark" viewBox={`0 0 ${W} ${H}`} aria-hidden="true" />
  const points = toPoints(values)
  const line = points.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' ')
  const [lastX, lastY] = points[points.length - 1]
  const area = `${PAD},${H} ${line} ${lastX.toFixed(1)},${H}`
  return (
    <svg className={`spark is-${dir}`} viewBox={`0 0 ${W} ${H}`} aria-hidden="true">
      <defs>
        <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="currentColor" stopOpacity="0.28" />
          <stop offset="100%" stopColor="currentColor" stopOpacity="0" />
        </linearGradient>
      </defs>
      <polygon points={area} fill={`url(#${gradientId})`} />
      <polyline points={line} fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" strokeLinecap="round" />
      <circle cx={lastX} cy={lastY} r="2.2" fill="currentColor" />
    </svg>
  )
}

export default Sparkline
