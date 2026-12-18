import { useEffect, useState } from 'react'
import { SEEN_EVENT, getSeenId, unreadCount } from './alertsSeen.js'
import { useAlerts } from './useAlerts.js'

// 상단 '알림' 메뉴의 숫자: 마지막으로 본 뒤 새로 온 알림 개수 (admin만)
export function useUnread(enabled) {
  const { alerts } = useAlerts(enabled)
  const [seenId, setSeenId] = useState(getSeenId)
  useEffect(() => {
    const refresh = () => setSeenId(getSeenId())
    window.addEventListener(SEEN_EVENT, refresh)
    return () => window.removeEventListener(SEEN_EVENT, refresh)
  }, [])
  return enabled ? unreadCount(alerts, seenId) : 0
}
