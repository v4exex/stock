import { useEffect, useState } from 'react'
import { api } from '../../api.js'

// 종목 수급(GET /api/chart/{code}/investors): 최근 20일 줄 + 5 · 10 · 20일 합계. { data, error }
export function useInvestors(code) {
  const [result, setResult] = useState({ code: null, data: null, error: null })
  useEffect(() => {
    if (!code) return undefined
    let alive = true
    api(`/api/chart/${code}/investors`)
      .then((data) => alive && setResult({ code, data, error: null }))
      .catch((error) => alive && setResult({ code, data: null, error: error.status ? error.message : '서버에 연결하지 못했습니다' }))
    return () => {
      alive = false
    }
  }, [code])
  const mine = result.code === code
  return { data: mine ? result.data : null, error: mine ? result.error : null }
}
