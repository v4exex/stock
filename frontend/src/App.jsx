import { Navigate, Routes, Route } from 'react-router'
import Layout from './routes/Layout.jsx'
import Alerts from './routes/alerts/Alerts.jsx'
import BacktestPage from './routes/backtest/BacktestPage.jsx'
import ChartPage from './routes/chart/ChartPage.jsx'
import Home from './routes/Home.jsx'
import Jobs from './routes/Jobs.jsx'
import Login from './routes/Login.jsx'
import Placeholder from './routes/Placeholder.jsx'
import SearchPage from './routes/search/SearchPage.jsx'
import { MENU } from './routes/menu.js'
import { canSeeAdmin } from './routes/session.js'

// 화면 주소는 spec/01-화면뼈대.md를 따른다. 만든 화면은 PAGES에, 아직 만들지 않은 메뉴는 Placeholder
// 첫 화면(대시보드)은 메뉴 칸이 없고 로고로 간다
const PAGES = { '/alerts': Alerts, '/jobs': Jobs, '/chart': ChartPage, '/backtest': BacktestPage, '/search': SearchPage }

// admin 전용 화면: guest가 주소로 들어오면 대시보드로 돌려보낸다 (서버 API도 admin_only로 막는다)
function AdminOnly({ children }) {
  return canSeeAdmin() ? children : <Navigate to="/" replace />
}

function pageOf({ path, adminOnly }) {
  const Page = PAGES[path]
  const page = Page ? <Page /> : <Placeholder path={path} />
  return adminOnly ? <AdminOnly>{page}</AdminOnly> : page
}

function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<Layout />}>
        <Route path="/" element={<Home />} />
        {MENU.map((item) => <Route key={item.path} path={item.path} element={pageOf(item)} />)}
        {/* 종목 차트: 후보 · 추천 목록에서 종목을 누르면 온다 */}
        <Route path="/chart/:code" element={<ChartPage />} />
      </Route>
    </Routes>
  )
}

export default App
