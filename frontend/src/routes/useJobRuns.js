import { useEffect, useState } from 'react'
import { api } from '../api.js'

const REFRESH_MS = 60_000

// 오늘 작업 기록(GET /api/jobs, spec/03-작업기록.md)을 불러오고 1분마다 다시 부른다. { runs, names(작업 이름 → 화면 이름), error, loading }
export function useJobRuns() {
  const [state, setState] = useState({ runs: [], names: {}, error: null, loading: true })
  useEffect(() => {
    let alive = true
    const load = () =>
      api('/api/jobs')
        .then((data) => alive && setState({ runs: data.runs, names: data.jobs, error: null, loading: false }))
        .catch((error) => alive && setState((prev) => ({ ...prev, error: error.status ? error.message : '서버에 연결하지 못했습니다', loading: false })))
    load()
    const id = setInterval(load, REFRESH_MS)
    return () => {
      alive = false
      clearInterval(id)
    }
  }, [])
  return state
}
