import { useState } from 'react'
import { NavLink, Outlet } from 'react-router'
import { MENU } from './menu.js'

// 상단 고정 메뉴 + 본문. 휴대폰에서는 메뉴 버튼으로 펼친다 (Bootstrap JS 없이 React 상태로)
function MenuLinks({ onPick }) {
  return MENU.map((item) => (
    <li className="nav-item" key={item.path}>
      <NavLink to={item.path} end={item.path === '/'} className="nav-link" onClick={onPick}>
        <i className={`bi ${item.icon} me-1`} aria-hidden="true" />
        {item.label}
      </NavLink>
    </li>
  ))
}

function LoginSlot() {
  // 로그인(admin · guest)은 다음 단계에서 붙인다. 지금은 자리만
  return (
    <span className="login-slot">
      <i className="bi bi-person-circle me-1" aria-hidden="true" />
      로그인 전
    </span>
  )
}

function Layout() {
  const [open, setOpen] = useState(false)
  return (
    <>
      <header className="topbar navbar navbar-expand-lg fixed-top">
        <div className="container-xl">
          <NavLink to="/" className="navbar-brand" onClick={() => setOpen(false)}>RN존</NavLink>
          <button className="navbar-toggler" type="button" aria-label="메뉴 열기" aria-expanded={open} onClick={() => setOpen(!open)}>
            <i className={`bi ${open ? 'bi-x-lg' : 'bi-list'}`} aria-hidden="true" />
          </button>
          <nav className={`collapse navbar-collapse ${open ? 'show' : ''}`}>
            <ul className="navbar-nav me-auto">
              <MenuLinks onPick={() => setOpen(false)} />
            </ul>
            <LoginSlot />
          </nav>
        </div>
      </header>
      <main className="container-xl page">
        <Outlet />
      </main>
    </>
  )
}

export default Layout
