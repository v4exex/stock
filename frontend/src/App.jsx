import { Routes, Route } from 'react-router'
import Layout from './routes/Layout.jsx'
import Home from './routes/Home.jsx'
import Placeholder from './routes/Placeholder.jsx'
import { MENU } from './routes/menu.js'

// 화면 주소는 spec/01-화면뼈대.md를 따른다. 아직 만들지 않은 메뉴는 Placeholder
function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Home />} />
        {MENU.filter((m) => m.path !== '/').map((m) => (
          <Route key={m.path} path={m.path} element={<Placeholder path={m.path} />} />
        ))}
      </Route>
    </Routes>
  )
}

export default App
