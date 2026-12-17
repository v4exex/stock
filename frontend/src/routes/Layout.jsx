import { useState } from 'react'
import { Navigate, NavLink, Outlet, useNavigate } from 'react-router'
import Logo from './Logo.jsx'
import { MENU } from './menu.js'
import { ROLE_LABEL, clearSession, getSession } from './session.js'

// 상단 고정 메뉴 + 본문. 메뉴는 아이폰 탭바처럼 아이콘 위 · 작은 글씨 아래, 지금 메뉴는 꽉 찬 아이콘
// 휴대폰에서는 메뉴 버튼으로 펼친다 (Bootstrap JS 없이 React 상태로)
// 로그인하지 않았으면 로그인 화면으로 보낸다. adminOnly 메뉴는 admin에게만 보인다 (spec/04-로그인.md)
function MenuLinks({ role, onPick }) {
  return MENU.filter((item) => !item.adminOnly || role === 'admin').map((item) => (
    <li className="nav-item" key={item.path}>
      <NavLink to={item.path} className="nav-link tab" onClick={onPick}>
        {({ isActive }) => (
          <>
            <i className={`bi ${isActive ? item.iconActive : item.icon} tab-icon`} aria-hidden="true" />
            <span className="tab-label">{item.label}</span>
          </>
        )}
      </NavLink>
    </li>
  ))
}

function LoginSlot({ role }) {
  const navigate = useNavigate()
  const logout = () => {
    clearSession()
    navigate('/login', { replace: true })
  }
  return (
    <div className="login-slot">
      <span>
        <i className="bi bi-person-circle me-1" aria-hidden="true" />
        {ROLE_LABEL[role] ?? role}
      </span>
      <button type="button" className="logout" onClick={logout}>로그아웃</button>
    </div>
  )
}

function Layout() {
  const [open, setOpen] = useState(false)
  const session = getSession()
  if (!session) return <Navigate to="/login" replace />
  return (
    <>
      <header className="topbar navbar navbar-expand-lg fixed-top">
        <div className="container-fluid wide">
          <NavLink to="/" className="navbar-brand brand" onClick={() => setOpen(false)}>
            <Logo />
          </NavLink>
          <button className="navbar-toggler" type="button" aria-label="메뉴 열기" aria-expanded={open} onClick={() => setOpen(!open)}>
            <i className={`bi ${open ? 'bi-x-lg' : 'bi-list'}`} aria-hidden="true" />
          </button>
          <nav className={`collapse navbar-collapse ${open ? 'show' : ''}`}>
            <ul className="navbar-nav me-auto">
              <MenuLinks role={session.role} onPick={() => setOpen(false)} />
            </ul>
            <LoginSlot role={session.role} />
          </nav>
        </div>
      </header>
      <main className="container-fluid wide page">
        <Outlet />
      </main>
    </>
  )
}

export default Layout
