import BottomTabs from './dashboard/BottomTabs.jsx'
import MarketPanel from './dashboard/MarketPanel.jsx'

// 대시보드 (첫 화면). 위: 시장 판(spec/02). 아래: 탭 [관심종목 · 오늘의 추천 · 오늘 RN 후보] (지금은 틀만)
function Home() {
  return (
    <div className="dashboard">
      <MarketPanel />
      <BottomTabs />
    </div>
  )
}

export default Home
