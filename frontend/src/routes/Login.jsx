import { useState } from 'react'
import { Navigate, useNavigate } from 'react-router'
import { api } from '../api.js'
import Logo from './Logo.jsx'
import { getSession, saveSession } from './session.js'

// 로그인 화면 (spec/04-로그인.md). 계정은 admin · guest 두 개. guest는 비밀번호 없이 들어온다
function Login() {
  const navigate = useNavigate()
  const [username, setUsername] = useState('admin')
  const [password, setPassword] = useState('')
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)

  if (getSession()) return <Navigate to="/" replace />
  const needsPassword = username === 'admin'

  const submit = async (event) => {
    event.preventDefault()
    setBusy(true)
    setError(null)
    try {
      const data = await api('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(needsPassword ? { username, password } : { username }),
      })
      saveSession(data)
      navigate('/', { replace: true })
    } catch (e) {
      setError(e.status ? e.message : '서버에 연결하지 못했습니다')
      setBusy(false)
    }
  }

  return (
    <main className="login">
      <form className="login-card" onSubmit={submit}>
        <Logo size={48} />
        <h1 className="login-title">로그인</h1>
        <div className="login-roles" role="radiogroup" aria-label="계정">
          {['admin', 'guest'].map((name) => (
            <button key={name} type="button" role="radio" aria-checked={username === name}
              className={`login-role ${username === name ? 'is-active' : ''}`} onClick={() => setUsername(name)}>
              {name}
            </button>
          ))}
        </div>
        {needsPassword ? (
          <>
            <label className="login-label" htmlFor="password">비밀번호</label>
            <input id="password" type="password" className="form-control login-input" autoComplete="current-password" autoFocus
              value={password} onChange={(e) => setPassword(e.target.value)} required />
          </>
        ) : (
          <p className="login-guest">비밀번호 없이 둘러봅니다. 알림처럼 관리자 전용 메뉴는 보이지 않습니다.</p>
        )}
        {error && <p className="login-error" role="alert">{error}</p>}
        <button type="submit" className="btn login-submit" disabled={busy || (needsPassword && !password)}>
          {busy ? '확인 중…' : needsPassword ? '로그인' : '손님으로 들어가기'}
        </button>
      </form>
    </main>
  )
}

export default Login
