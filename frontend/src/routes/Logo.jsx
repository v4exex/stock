import { useId } from 'react'

// 사이트 로고 (이름은 아직 정하지 않음): 가격(흰 선)이 기준선에 닿고 튀어 오르는 자리를 과녁(◎)으로 = 매수 타점
// 앱 아이콘처럼: 위가 조금 밝은 빨강 바탕 + 얇은 테두리 빛. 같은 그림이 브라우저 탭 아이콘(public/favicon.svg)에도 있다
function Logo({ size = 38 }) {
  const id = useId()
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" role="img" aria-label="홈">
      <defs>
        <linearGradient id={`${id}-bg`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#ff5f6b" />
          <stop offset="1" stopColor="#d92a3a" />
        </linearGradient>
      </defs>
      <rect width="40" height="40" rx="11" fill={`url(#${id}-bg)`} />
      <rect x="0.75" y="0.75" width="38.5" height="38.5" rx="10.25" fill="none" stroke="#ffffff" strokeOpacity="0.18" strokeWidth="1.5" />
      <path d="M6 28.5h28" stroke="#ffffff" strokeOpacity="0.45" strokeWidth="1.8" strokeLinecap="round" />
      <path d="M7.5 9.5 L13.5 16 L16.5 14 L21.5 28.5 L32 10" fill="none" stroke="#ffffff" strokeWidth="3.4"
        strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="21.5" cy="28.5" r="5.2" fill="none" stroke="#ffffff" strokeOpacity="0.55" strokeWidth="1.4" />
      <circle cx="21.5" cy="28.5" r="2.9" fill="#ffffff" />
    </svg>
  )
}

export default Logo
