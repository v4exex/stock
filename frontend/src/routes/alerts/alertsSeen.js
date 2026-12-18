// 알림을 어디까지 봤는지: 마지막으로 본 알림 id를 브라우저에 저장한다 (admin 한 명이라 서버에 읽음을 두지 않는다, spec/01 "/alerts")
// 알림 화면을 열면 갱신하고, 상단 숫자가 바로 바뀌도록 이벤트를 보낸다
const SEEN_KEY = 'alerts_seen_id'
export const SEEN_EVENT = 'alerts-seen'

export const getSeenId = () => Number(localStorage.getItem(SEEN_KEY) || 0)

export function markSeen(alerts) {
  const top = Math.max(getSeenId(), ...alerts.map((a) => a.id))
  localStorage.setItem(SEEN_KEY, String(top))
  window.dispatchEvent(new Event(SEEN_EVENT))
}

export const unreadCount = (alerts, seenId) => alerts.filter((a) => a.id > seenId).length
