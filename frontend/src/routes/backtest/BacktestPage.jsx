import { useState } from 'react'
import { MetricsPanel, SettingsPanel, StrategySelect, TodoPanel } from './BacktestParts.jsx'
import { STRATEGIES, strategyOf } from './strategies.js'

// 백테스트 (spec/07-백테스트.md). 지금은 틀만: 기법을 고르면 그 기법의 설정 · 성과 · 자산 곡선 · 월별 수익이 들어올 자리를 보여 준다
function BacktestPage() {
  const [key, setKey] = useState(STRATEGIES[0].key)
  const strategy = strategyOf(key)
  return (
    <div className="dashboard">
      <div className="bt-head">
        <h1 className="page-title m-0">백테스트</h1>
        <StrategySelect value={key} onChange={setKey} />
      </div>
      <SettingsPanel strategy={strategy} />
      <MetricsPanel />
      <TodoPanel title="자산 곡선" note="날짜별 자산과 최대 낙폭 구간을 그립니다." />
      <TodoPanel title="월별 수익률" note="연 · 월 표로 월마다 수익률을 색으로 봅니다 (QuantStats 월별 히트맵)." />
    </div>
  )
}

export default BacktestPage
