// 차트 오른쪽 위: 매매 판단 (기법 해당 · 수급 필터 · 엔벨로프 근접 · 악재 공시 주의)
// 지금은 자리만 잡은 예시 값이다. 실제 값은 DB 규칙으로 계산한다(LLM 없음): 아침 후보 알림과 같은 계산(screen_stock · 수급 필터 · Envelope) + 최근 10일 악재 공시
const SAMPLE = [
  { label: 'RN 기법', value: '해당 · 200,000선', tone: 'good' },
  { label: '수급 필터', value: '통과 · 10일 양매수', tone: 'good' },
  { label: '엔벨로프 하단', value: '근접 +3.2%', tone: 'warn' },
  { label: '악재 공시', value: '최근 10일 없음', tone: 'muted' },
]

function SignalRow({ item }) {
  return (
    <li className="signal-row">
      <span className="signal-label">{item.label}</span>
      <span className={`signal-value is-${item.tone}`}>{item.value}</span>
    </li>
  )
}

function SignalCard() {
  return (
    <section className="side-card">
      <h2 className="side-title">매매 판단 <span className="side-sample">예시</span></h2>
      <ul className="signal-list">
        {SAMPLE.map((item) => <SignalRow key={item.label} item={item} />)}
      </ul>
    </section>
  )
}

export default SignalCard
