import { useEffect, useState } from 'react'
import { api } from '../../api.js'

// 종목 하나의 악재 공시(GET /api/chart/{code}/disclosures). admin일 때만 부른다. 실패하면 빈 목록 (차트는 그대로 보인다)
export function useDisclosures(code, enabled) {
  const [result, setResult] = useState({ code: null, list: [] })
  useEffect(() => {
    if (!code || !enabled) return undefined
    let alive = true
    api(`/api/chart/${code}/disclosures`)
      .then((list) => alive && setResult({ code, list }))
      .catch(() => alive && setResult({ code, list: [] }))
    return () => {
      alive = false
    }
  }, [code, enabled])
  return result.code === code ? result.list : []
}
