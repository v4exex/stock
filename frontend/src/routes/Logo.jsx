// 사이트 로고 (시안 비교 중: '/logo-1-red-glass.jpg' · '/logo-2-dark-gold.jpg' · '/logo-3-minimal-candle.jpg')
const LOGO_SRC = '/logo-2-dark-gold.jpg'

function Logo({ size = 48 }) {
  return (
    <span
      style={{
        display: 'inline-block',
        width: size,
        height: size,
        borderRadius: Math.round(size * 0.27),
        overflow: 'hidden',
        flexShrink: 0,
      }}
    >
      <img
        src={LOGO_SRC}
        width={size}
        height={size}
        alt="홈"
        style={{
          width: '100%',
          height: '100%',
          objectFit: 'cover',
          transform: 'scale(1.25)',
          display: 'block',
        }}
      />
    </span>
  )
}

export default Logo
