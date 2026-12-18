import { useState } from 'react'
import { canSeeAdmin } from '../session.js'

// 대시보드 아래 탭 (spec/01-화면뼈대.md). 지금은 틀만: 탭마다 무엇이 들어올지 설명
// 원칙: 증권사 앱에서 볼 수 있는 것은 뒤로, 우리 시스템에만 있는 것 위주. adminOnly 탭은 guest에게 보이지 않는다
const TABS = [
  {
    key: 'watch',
    label: '관심종목',
    icon: 'bi-star',
    adminOnly: true,
    lines: ['한투에 등록한 관심종목을 가져와 보여 줍니다.', '종목마다 우리 기법 관점(RN 후보 여부 · 매수가까지 거리)을 함께 붙입니다.'],
  },
  {
    key: 'picks',
    label: '오늘의 추천',
    icon: 'bi-lightbulb',
    lines: ['매일 정한 조건(거래대금 · 상승률 등)으로 거른 종목에, 뉴스 제목에서 AI가 묶은 테마 · 재료를 더해 추천합니다.', '조건은 정하는 대로 채웁니다.'],
  },
  {
    key: 'rn',
    label: '오늘 RN 후보',
    icon: 'bi-bullseye',
    lines: ['텔레그램으로 보내는 RN 후보를 한 표로 봅니다: RN선 · 예약 매수가 · 거리 · 엔벨로프 근접 · 수급 · 악재 공시.'],
  },
]

// 지금 로그인한 사람에게 보일 탭 (guest는 adminOnly 탭을 뺀다)
const visibleTabs = () => TABS.filter((t) => !t.adminOnly || canSeeAdmin())

function TabBar({ tabs, active, onPick }) {
  return (
    <div className="tabs" role="tablist" aria-label="대시보드 목록">
      {tabs.map((t) => (
        <button key={t.key} type="button" role="tab" id={`tab-${t.key}`} aria-selected={active === t.key} aria-controls={`panel-${t.key}`}
          className={`tabs-item ${active === t.key ? 'is-active' : ''}`} onClick={() => onPick(t.key)}>
          <i className={`bi ${t.icon}`} aria-hidden="true" />
          {t.label}
        </button>
      ))}
    </div>
  )
}

function TabPanel({ tab }) {
  return (
    <div className="tabs-panel" role="tabpanel" id={`panel-${tab.key}`} aria-labelledby={`tab-${tab.key}`}>
      {tab.lines.map((line) => <p key={line} className="tabs-note">{line}</p>)}
      <p className="tabs-status">아직 만들지 않았습니다.</p>
    </div>
  )
}

function BottomTabs() {
  const tabs = visibleTabs()
  const [active, setActive] = useState(tabs[0].key)
  return (
    <section className="panel">
      <TabBar tabs={tabs} active={active} onPick={setActive} />
      <TabPanel tab={tabs.find((t) => t.key === active) ?? tabs[0]} />
    </section>
  )
}

export default BottomTabs
