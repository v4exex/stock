import { useEffect, useState } from 'react'
import { api } from '../../api.js'
import { toQuote } from './quote.js'

const REFRESH_MS = 60_000   // 서버도 60초 동안 같은 값을 준다

// 서버가 준 사유(detail)가 있으면 그것, 연결 자체가 안 되면(브라우저 영어 오류) 한국어로
const reason = (error) => (error.status ? error.message : '서버에 연결하지 못했습니다')

// 지수를 불러오고 1분마다 다시 부른다. { quotes, fetchedAt, error, loading }
export function useIndices() {
  const [state, setState] = useState({ quotes: [], fetchedAt: null, error: null, loading: true })
  useEffect(() => {
    let alive = true
    const load = () =>
      api('/api/market/indices')
        .then((data) => alive && setState({ quotes: data.indices.map(toQuote), fetchedAt: data.fetched_at, error: null, loading: false }))
        .catch((error) => alive && setState((prev) => ({ ...prev, error: reason(error), loading: false })))
    load()
    const id = setInterval(load, REFRESH_MS)
    return () => {
      alive = false
      clearInterval(id)
    }
  }, [])
  return state
}
