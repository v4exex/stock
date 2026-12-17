import { Routes, Route } from 'react-router'
import Layout from './routes/Layout.jsx'
import Home from './routes/Home.jsx'
import Jobs from './routes/Jobs.jsx'
import Placeholder from './routes/Placeholder.jsx'
import { MENU } from './routes/menu.js'

// 화면 주소는 spec/01-화면뼈대.md를 따른다. 만든 화면은 PAGES에, 아직 만들지 않은 메뉴는 Placeholder
const PAGES = { '/': Home, '/jobs': Jobs }

function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        {MENU.map(({ path }) => {
          const Page = PAGES[path]
          return <Route key={path} path={path} element={Page ? <Page /> : <Placeholder path={path} />} />
        })}
        {/* 종목 차트: 후보 · 추천 목록에서 종목을 누르면 온다 (차트를 만들 때 Placeholder를 바꾼다) */}
        <Route path="/chart/:code" element={<Placeholder path="/chart" />} />
      </Route>
    </Routes>
  )
}

export default App
