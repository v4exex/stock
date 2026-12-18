import { useNavigate } from 'react-router'
import { useCandidates } from './useCandidates.js'

// 기법별 콤보박스 (지금은 RN 하나): 그 기법의 알림 후보 종목만 담고, 고르면 /chart/종목코드로 간다
// 후보는 봇이 마지막 후보 알림(08:40 · 10 · 12 · 14시) 때 저장한 것이다. 보고 있는 종목이 후보면 그 줄이 골라져 있다
const timeText = (iso) => `${iso.slice(5, 10).replace('-', '/')} ${iso.slice(11, 16)}`

function Picker({ strategy, group, current }) {
  const navigate = useNavigate()
  const { label, items, source, computed_at: at } = group
  const picked = items.some((item) => item.code === current) ? current : ''
  const title = at ? `${source} 기준 · ${timeText(at)} · 후보를 새로 구하지 않고 마지막 알림 때 저장한 종목입니다` : '아직 저장된 후보가 없습니다 (다음 후보 알림 뒤에 생깁니다)'
  return (
    <select className="form-select candidate-select" aria-label={`${label} 후보`} title={title} value={picked} disabled={!items.length}
      onChange={(e) => e.target.value && navigate(`/chart/${e.target.value}`)} data-strategy={strategy}>
      <option value="">{items.length ? `${label} 후보 ${items.length}개` : `${label} 후보 없음`}</option>
      {items.map((item) => <option key={item.code} value={item.code}>{item.name} · {item.note}</option>)}
    </select>
  )
}

function CandidatePicker({ current }) {
  const { candidates, error } = useCandidates()
  if (error) return <select className="form-select candidate-select" disabled aria-label="후보" title={error}><option>후보를 불러오지 못했습니다</option></select>
  if (!candidates) return <select className="form-select candidate-select" disabled aria-label="후보"><option>후보 불러오는 중…</option></select>
  return Object.entries(candidates).map(([strategy, group]) => <Picker key={strategy} strategy={strategy} group={group} current={current} />)
}

export default CandidatePicker
