import { useState } from 'react'
import { ChipGroup, KeywordChips, ResultPanel, SearchBox } from './SearchParts.jsx'
import { DEFAULT_FILTER, KEYWORDS, KINDS, PERIODS } from './searchOptions.js'

// 뉴스 · 공시 검색 (spec/08-뉴스공시검색.md, admin 전용). 지금은 틀만: 검색어 · 종류 · 기간을 고르는 자리와 결과 자리
function SearchPage() {
  const [text, setText] = useState('')
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState(DEFAULT_FILTER)
  const pick = (field) => (key) => setFilter((f) => ({ ...f, [field]: key }))
  const searchWord = (word) => {
    setText(word)
    setQuery(word)
  }
  return (
    <div className="dashboard">
      <h1 className="page-title m-0">뉴스 · 공시 검색</h1>
      <section className="panel search-panel">
        <SearchBox value={text} onChange={setText} onSubmit={setQuery} />
        <KeywordChips words={KEYWORDS} onPick={searchWord} />
        <div className="search-filters">
          <ChipGroup label="종류" options={KINDS} value={filter.kind} onPick={pick('kind')} />
          <ChipGroup label="기간" options={PERIODS} value={filter.period} onPick={pick('period')} />
        </div>
      </section>
      <ResultPanel query={query} />
    </div>
  )
}

export default SearchPage
