import { Routes, Route } from 'react-router'
import Home from './routes/Home.jsx'

function App() {
  return (
    <div className="container">
      <main className="py-4">
        <Routes>
          <Route path="/" element={<Home />} />
        </Routes>
      </main>
    </div>
  )
}

export default App
