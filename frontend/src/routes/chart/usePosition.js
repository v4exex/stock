import { useEffect, useState } from 'react'
import { api } from '../../api.js'

// 종목 하나의 내 포지션(GET /api/chart/{code}/position). admin일 때만 부른다 (guest는 403). { position, error }
export function usePosition(code, enabled) {
  const [result, setResult] = useState({ code: null, position: null, error: null })
  useEffect(() => {
    if (!code || !enabled) return undefined
    let alive = true
    api(`/api/chart/${code}/position`)
      .then((position) => alive && setResult({ code, position, error: null }))
      .catch((error) => alive && setResult({ code, position: null, error: error.status ? error.message : '서버에 연결하지 못했습니다' }))
    return () => {
      alive = false
    }
  }, [code, enabled])
  const mine = result.code === code
  return { position: mine ? result.position : null, error: mine ? result.error : null }
}
