// 사이트 로고: 4번 시안(레드 3D 반등 + 골드 타점) 적용. 전체 시안 1~6번은 .agents/agy/logo-drafts/ 보관
const LOGO_SRC = '/logo-4-red-3d.jpg'

function Logo({ size = 44 }) {
  return (
    <span
      style={{
        display: 'inline-block',
        width: size,
        height: size,
        borderRadius: Math.round(size * 0.27),
        overflow: 'hidden',
        flexShrink: 0,
        boxShadow: '0 2px 8px rgba(0, 0, 0, 0.35)',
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
          display: 'block',
        }}
      />
    </span>
  )
}

export default Logo
