import { useEffect, useState } from 'react'
import { api } from '../../api.js'

// 기법별 후보 종목(GET /api/stocks/candidates): { rn: { label, as_of, source, computed_at, items: [{ code, name, note }] }, … }
// 봇이 마지막 후보 알림 때 저장한 값이라 바로 온다 (화면에서 후보를 새로 구하지 않는다). { candidates, error }
export function useCandidates() {
  const [state, setState] = useState({ candidates: null, error: null })
  useEffect(() => {
    let alive = true
    api('/api/stocks/candidates')
      .then((candidates) => alive && setState({ candidates, error: null }))
      .catch((error) => alive && setState({ candidates: null, error: error.status ? error.message : '서버에 연결하지 못했습니다' }))
    return () => {
      alive = false
    }
  }, [])
  return state
}
