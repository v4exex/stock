// 뉴스 · 공시 검색 화면 조각들. 지금은 틀만

export function SearchBox({ value, onChange, onSubmit }) {
  const submit = (e) => {
    e.preventDefault()
    onSubmit(value.trim())
  }
  return (
    <form className="chart-form search-form" onSubmit={submit} role="search">
      <input className="form-control chart-input" type="search" placeholder="종목명 또는 유상증자처럼 검색" aria-label="검색어"
        value={value} onChange={(e) => onChange(e.target.value)} />
      <button type="submit" className="btn chart-go" disabled={!value.trim()}>검색</button>
    </form>
  )
}

// 하나만 고르는 칩 묶음 (종류 · 기간)
export function ChipGroup({ label, options, value, onPick }) {
  return (
    <div className="chip-group" role="radiogroup" aria-label={label}>
      {options.map((o) => (
        <button key={o.key} type="button" role="radio" aria-checked={value === o.key}
          className={`chip ${value === o.key ? 'is-active' : ''}`} onClick={() => onPick(o.key)}>
          {o.label}
        </button>
      ))}
    </div>
  )
}

// 누르면 검색어가 되는 칩
export function KeywordChips({ words, onPick }) {
  return (
    <div className="chip-group" aria-label="자주 찾는 검색어">
      {words.map((w) => <button key={w} type="button" className="chip" onClick={() => onPick(w)}># {w}</button>)}
    </div>
  )
}

export function ResultPanel({ query }) {
  return (
    <section className="panel">
      <div className="panel-head">
        <h2 className="panel-title">검색 결과</h2>
        {query && <p className="panel-meta">'{query}'</p>}
      </div>
      <p className="tabs-note">줄마다 날짜 · 종목명 · 뉴스/공시 구분 · 제목을 보여 줍니다. 종목명을 누르면 종목 화면, 제목을 누르면 원문(링크가 있을 때)으로 갑니다.</p>
      <p className="tabs-note">악재 공시 규칙에 걸리는 공시에는 '악재' 표시를 붙입니다.</p>
      <p className="tabs-status">아직 서버와 연결하지 않았습니다.</p>
    </section>
  )
}
