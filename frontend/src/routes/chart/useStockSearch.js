import { useEffect, useState } from 'react'
import { api } from '../../api.js'

const DELAY_MS = 200   // 글자를 칠 때마다 부르지 않고 잠깐 멈췄을 때 부른다

// 종목 찾기(GET /api/stocks/search?q=). 입력이 비면 빈 목록. { results, error }
export function useStockSearch(text) {
  const [state, setState] = useState({ query: '', results: [], error: null })
  const query = text.trim()
  useEffect(() => {
    if (!query) return undefined
    let alive = true
    const id = setTimeout(() => {
      api(`/api/stocks/search?q=${encodeURIComponent(query)}`)
        .then((results) => alive && setState({ query, results, error: null }))
        .catch((error) => alive && setState({ query, results: [], error: error.status ? error.message : '서버에 연결하지 못했습니다' }))
    }, DELAY_MS)
    return () => {
      alive = false
      clearTimeout(id)
    }
  }, [query])
  return query && state.query === query ? state : { results: [], error: null }
}
