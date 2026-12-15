# 1차 체결 알림 글 (rn기법.md 12절). 1차 체결 알림에는 태그를 붙이지 않는다
# deviation_tag: 계획 금액(주문 수량 × 주문 단가) 대비 실제 체결 금액이 ±10%를 벗어날 때만 간단한 태그를 돌려준다. **2차 알림에 붙이려는 것**이라 2차 알림을 만들 때 쓴다
TOLERANCE = 0.10   # 지정가보다 싸게 체결되는 등 조금씩 다른 것은 흔해서 이 안은 말하지 않는다

def planned_amount(entry: dict) -> int:
  return entry['ord_qty'] * entry['ord_unpr']

def deviation(entry: dict) -> float:
  # 계획 금액 대비 체결 금액의 차이 (-0.7이면 계획의 30%만 체결)
  return entry['tot_ccld_amt'] / planned_amount(entry) - 1

def deviation_tag(entry: dict) -> str:
  gap = deviation(entry)
  return '' if abs(gap) <= TOLERANCE else f' ⚠️ 계획 대비 {gap:+.0%}'

def fill_text(label: str, entry: dict) -> str:
  qty, amt = entry['tot_ccld_qty'], entry['tot_ccld_amt']
  return (f"✅ [{label}] 1차 체결\n{entry['prdt_name']} ({entry['pdno']}) {qty:,}주 @{amt // qty:,}원 (금액 {amt:,}원)\n"
          f"주문 {entry['ord_qty']:,}주 @{entry['ord_unpr']:,}원 · 주문일 {entry['ord_dt']} · 주문번호 {entry['odno']}")

def failure_text(label: str, failed: list[tuple[dict, Exception]]) -> str:
  lines = [f"· {e['pdno']} 주문번호 {e['odno']} ({error})" for e, error in failed]
  return '\n'.join([f'⚠️ [{label}] 1차 체결을 확인하지 못했습니다. 다음 확인 때 다시 시도합니다:'] + lines)
