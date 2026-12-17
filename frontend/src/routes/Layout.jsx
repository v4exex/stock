import { useState } from 'react'
import { NavLink, Outlet } from 'react-router'
import Logo from './Logo.jsx'
import { MENU } from './menu.js'

// 상단 고정 메뉴 + 본문. 메뉴는 아이폰 탭바처럼 아이콘 위 · 작은 글씨 아래, 지금 메뉴는 꽉 찬 아이콘
// 휴대폰에서는 메뉴 버튼으로 펼친다 (Bootstrap JS 없이 React 상태로)
function MenuLinks({ onPick }) {
  return MENU.map((item) => (
    <li className="nav-item" key={item.path}>
      <NavLink to={item.path} end={item.path === '/'} className="nav-link tab" onClick={onPick}>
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
        <div className="container-fluid wide">
          <NavLink to="/" className="navbar-brand brand" onClick={() => setOpen(false)}>
            <Logo />
          </NavLink>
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
      <main className="container-fluid wide page">
        <Outlet />
      </main>
    </>
  )
}

export default Layout
