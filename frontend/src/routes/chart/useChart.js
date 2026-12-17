import { useEffect, useState } from 'react'
import { api } from '../../api.js'

// 종목 하나의 차트 데이터(GET /api/chart/{code}). { data, error, loading }
// 결과에 어느 종목의 것인지(code)를 함께 두고, 지금 종목의 결과가 아직 없으면 불러오는 중으로 본다
export function useChart(code) {
  const [result, setResult] = useState({ code: null, data: null, error: null })
  useEffect(() => {
    if (!code) return undefined
    let alive = true
    api(`/api/chart/${code}`)
      .then((data) => alive && setResult({ code, data, error: null }))
      .catch((error) => alive && setResult({ code, data: null, error: error.status ? error.message : '서버에 연결하지 못했습니다' }))
    return () => {
      alive = false
    }
  }, [code])
  const mine = result.code === code
  return { data: mine ? result.data : null, error: mine ? result.error : null, loading: Boolean(code) && !mine }
}
