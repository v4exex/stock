import { METRICS, STRATEGIES } from './strategies.js'

// 백테스트 화면 조각들. 지금은 틀만: 값 자리에는 '—'

export function StrategySelect({ value, onChange }) {
  return (
    <select className="form-select bt-select" aria-label="기법" value={value} onChange={(e) => onChange(e.target.value)}>
      {STRATEGIES.map((s) => <option key={s.key} value={s.key}>{s.label}</option>)}
    </select>
  )
}

function Panel({ title, meta, children }) {
  return (
    <section className="panel">
      <div className="panel-head">
        <h2 className="panel-title">{title}</h2>
        {meta && <p className="panel-meta">{meta}</p>}
      </div>
      {children}
    </section>
  )
}

function Cells({ items }) {
  return (
    <dl className="bt-grid">
      {items.map((item) => (
        <div key={item.label} className="bt-cell">
          <dt className="bt-label">{item.label}</dt>
          <dd className="bt-value">{item.value ?? '—'}</dd>
        </div>
      ))}
    </dl>
  )
}

export function SettingsPanel({ strategy }) {
  return <Panel title="설정" meta="기본값 · 아직 바꿀 수 없습니다"><Cells items={strategy.settings} /></Panel>
}

export function MetricsPanel() {
  return <Panel title="성과 요약" meta="QuantStats로 계산 예정"><Cells items={METRICS} /></Panel>
}

export function TodoPanel({ title, note }) {
  return (
    <Panel title={title}>
      <p className="tabs-note">{note}</p>
      <p className="tabs-status">아직 만들지 않았습니다.</p>
    </Panel>
  )
}
