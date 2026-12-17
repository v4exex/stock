import { clearSession, getSession } from './routes/session.js'

// 개발(npm run dev): http://localhost:8000의 백엔드로. 빌드한 화면(npm run build, 서버의 web 컨테이너): 같은 주소의 /api/...로
// (서버에서는 nginx가 /api를 api 컨테이너로 넘긴다, frontend/Dockerfile · nginx.conf)
export const SERVER_URL = import.meta.env.PROD ? '' : 'http://localhost:8000'

// 서버 요청은 여기 한 곳에서. 로그인 토큰이 있으면 붙이고, 실패하면 서버의 detail을 오류로 던진다
// 401(로그인 필요 · 만료)이면 저장된 로그인을 지우고 로그인 화면으로 보낸다
export async function api(path, options = {}) {
    const session = getSession()
    const headers = { ...(options.headers || {}), ...(session ? { Authorization: `Bearer ${session.token}` } : {}) }
    const res = await fetch(`${SERVER_URL}${path}`, { ...options, headers })

    if (!res.ok) {
        const data = await res.json().catch(() => ({}))

        if (res.status == 401 && session) {
            clearSession()
            if (window.location.pathname !== '/login') window.location.assign('/login')
        }

        const error = new Error(data.detail || `서버 오류 (${res.status})`)
        error.status = res.status
        throw error
    }

    if (res.status == 204) return null

    return await res.json()
}
