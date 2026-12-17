import MarketPanel from './dashboard/MarketPanel.jsx'

// 대시보드 (첫 화면). 위: 시장 지수(spec/02). 아래는 우리 것으로 채워 나간다
function Home() {
  return (
    <div className="dashboard">
      <MarketPanel />
    </div>
  )
}

export default Home
