import { useEffect, useState } from 'react'
import { api } from '../../api.js'

const REFRESH_MS = 60_000

// 최근 알림(GET /api/alerts, admin)을 불러오고 1분마다 다시 부른다. enabled가 아니면(guest) 부르지 않는다. { alerts, error, loading }
export function useAlerts(enabled = true) {
  const [state, setState] = useState({ alerts: [], error: null, loading: true })
  useEffect(() => {
    if (!enabled) return undefined
    let alive = true
    const load = () =>
      api('/api/alerts')
        .then((alerts) => alive && setState({ alerts, error: null, loading: false }))
        .catch((error) => alive && setState((prev) => ({ ...prev, error: error.status ? error.message : '서버에 연결하지 못했습니다', loading: false })))
    load()
    const id = setInterval(load, REFRESH_MS)
    return () => {
      alive = false
      clearInterval(id)
    }
  }, [enabled])
  return state
}
