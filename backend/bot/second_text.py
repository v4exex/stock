# 2차 예약 · 예약 취소 결과 알림 글 (rn기법.md 12절)
MOCK_NOTE = 'ℹ️ 2차 예약은 모의 서버가 지원하지 않아 걸지 않았습니다'

STATUS_TEXT = {
  'accepted': '✅ 접수 (예약순번 {detail})',
  'rejected': '❌ 거절: {detail} · 다음 확인 때 다시 시도합니다',
  'unknown': '⚠️ 접수됐는지 모릅니다 ({detail}). 한투 앱에서 확인해 주세요. 봇은 다시 보내지 않습니다',
  'unsaved': '⚠️ 접수됐지만 예약순번 저장에 실패했습니다 (예약순번 {detail}). 봇은 다시 보내지 않습니다',
  'blocked': '⛔ 보내지 않았습니다: {detail}',
}

def result_line(row: dict, status: str, detail: str) -> str:
  return f"· -{row['drop_pct']}% {row['ord_rsvn_unpr']:,}원 {row['ord_rsvn_qty']:,}주 {STATUS_TEXT[status].format(detail=detail)}"

def second_text(label: str, entry: dict, name: str, results: list[tuple[dict, str, str]]) -> str:
  # results: (예약 행, 상태, 순번 또는 사유)
  head = f"📌 [{label}] 2차 예약 — {name} ({entry['pdno']})\n1차 체결 {entry['filled_dt']} · 예약 종료 {results[0][0]['rsvn_end_dt']}"
  return '\n'.join([head] + [result_line(*r) for r in results])

def check_failed_text(label: str, error: Exception) -> str:
  return f'⚠️ [{label}] 2차 예약 확인 중 오류가 났습니다 ({error}). 일부만 처리됐을 수 있으니 한투 앱에서 예약 내역을 확인해 주세요'

CANCEL_TEXT = {
  'cancelled': '✅ 취소',
  'failed': '❌ 취소 실패: {detail} · 다음 확인 때 다시 시도합니다. 급하면 한투 앱에서 취소해 주세요',
  'missing': '⚠️ 한투 예약 목록에서 찾지 못했습니다. 한투 앱에서 남은 예약이 없는지 확인해 주세요',
  'unsaved': '⚠️ 취소했지만 기록 저장에 실패했습니다 ({detail})',
}

def cancel_text(label: str, code: str, results: list[tuple[dict, str, str]]) -> str:
  # results: (예약 행, 상태, 사유)
  lines = [f"· -{row['drop_pct']}% {row['ord_rsvn_unpr']:,}원 {row['ord_rsvn_qty']:,}주 {CANCEL_TEXT[status].format(detail=detail)}"
           for row, status, detail in results]
  return '\n'.join([f'🧹 [{label}] 2차 예약 취소 — {code}\n보유 수량이 없어(전부 매도) 남은 예약을 정리합니다'] + lines)

def cancel_failed_text(label: str, error: Exception) -> str:
  return f'⚠️ [{label}] 2차 예약 취소 확인 중 오류가 났습니다 ({error}). 전부 판 종목이 있으면 한투 앱에서 남은 예약을 확인해 주세요'
