import { useState } from 'react'
import { useNavigate } from 'react-router'
import { useStockSearch } from './useStockSearch.js'

// 종목 찾기 칸: 종목명 일부를 치면 아래에 추천(일봉 있는 종목만), 고르면 /chart/종목코드로 간다
// Enter는 고른 줄(기본 첫 줄), ↑ ↓로 고르기, Esc로 닫기
function SearchItem({ stock, active, onPick }) {
  return (
    <li>
      <button type="button" className={`stock-search-item${active ? ' is-active' : ''}`} onMouseDown={(e) => e.preventDefault()} onClick={() => onPick(stock)}>
        <span className="stock-search-name">{stock.name}</span>
        <span className="stock-search-meta">{stock.market} · {stock.code}</span>
      </button>
    </li>
  )
}

function StockSearch() {
  const navigate = useNavigate()
  const [text, setText] = useState('')
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(0)
  const { results, error } = useStockSearch(text)
  const pick = (stock) => {
    setText('')
    setOpen(false)
    navigate(`/chart/${stock.code}`)
  }
  const onKeyDown = (event) => {
    if (event.key === 'ArrowDown') setActive((i) => Math.min(i + 1, results.length - 1))
    else if (event.key === 'ArrowUp') setActive((i) => Math.max(i - 1, 0))
    else if (event.key === 'Escape') setOpen(false)
    else return
    event.preventDefault()
  }
  const submit = (event) => {
    event.preventDefault()
    if (results[active]) pick(results[active])
  }
  const typed = text.trim() !== ''
  return (
    <form className="chart-form stock-search" onSubmit={submit}>
      <input className="form-control chart-input" placeholder="종목명 (예: 삼성전기)" aria-label="종목명" value={text} autoComplete="off"
        onChange={(e) => { setText(e.target.value); setActive(0); setOpen(true) }}
        onFocus={() => setOpen(true)} onBlur={() => setOpen(false)} onKeyDown={onKeyDown} />
      <button type="submit" className="btn chart-go" disabled={!results.length}>보기</button>
      {open && typed && (
        <ul className="stock-search-list">
          {results.map((stock, i) => <SearchItem key={stock.code} stock={stock} active={i === active} onPick={pick} />)}
          {!results.length && <li className="stock-search-empty">{error || '맞는 종목이 없습니다 (일봉이 있는 종목만 찾습니다)'}</li>}
        </ul>
      )}
    </form>
  )
}

export default StockSearch
