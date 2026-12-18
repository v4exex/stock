// 로그인 상태 (spec/04-로그인.md): 토큰과 역할(admin · guest)을 브라우저에 저장한다
const TOKEN_KEY = 'auth_token'
const ROLE_KEY = 'auth_role'

export const getSession = () => {
  const token = localStorage.getItem(TOKEN_KEY)
  return token ? { token, role: localStorage.getItem(ROLE_KEY) } : null
}

export const saveSession = ({ access_token, role }) => {
  localStorage.setItem(TOKEN_KEY, access_token)
  localStorage.setItem(ROLE_KEY, role)
}

export const clearSession = () => {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(ROLE_KEY)
}

export const isAdmin = () => getSession()?.role === 'admin'

// true면 guest도 admin 전용 메뉴 · 화면을 모두 본다 (포트폴리오 시연용). 나중에 false로 닫는다. 서버는 backend/.env의 GUEST_FULL_ACCESS
export const GUEST_FULL_ACCESS = true
export const canSeeAdmin = () => GUEST_FULL_ACCESS || isAdmin()

export const ROLE_LABEL = { admin: '관리자', guest: '손님' }
