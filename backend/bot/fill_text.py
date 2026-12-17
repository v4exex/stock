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

def holding_line(code: str, holdings: dict[str, dict] | None, live: bool) -> str:
  # 체결 알림 아래 '지금 보유' 한 줄. 같은 날 사고 판 종목이 보유 중처럼 읽히지 않게 한다
  # holdings: 종목코드 → 한투 잔고 한 줄(hldg_qty · pchs_avg_pric). None이면 잔고 조회 실패. 2차 예약은 실전에서만 건다
  if holdings is None:
    return '지금 보유: 확인하지 못함 (한투 앱에서 확인해 주세요)'
  held = holdings.get(code)
  if not held:
    return '지금 보유: 없음 (전량 매도)' + (' — 2차 예약은 걸지 않습니다' if live else '')
  qty, avg = int(held.get('hldg_qty', 0)), float(held.get('pchs_avg_pric', 0))
  return f'지금 보유: {qty:,}주 · 평단 {avg:,.0f}원' + (' — 16:00에 2차 예약' if live else '')

def fill_text(label: str, entry: dict, holding: str | None = None) -> str:
  qty, amt = entry['tot_ccld_qty'], entry['tot_ccld_amt']
  text = (f"✅ [{label}] 1차 체결\n{entry['prdt_name']} ({entry['pdno']}) {qty:,}주 @{amt // qty:,}원 (금액 {amt:,}원)\n"
          f"주문 {entry['ord_qty']:,}주 @{entry['ord_unpr']:,}원 · 주문일 {entry['ord_dt']} · 주문번호 {entry['odno']}")
  return f'{text}\n{holding}' if holding else text

def failure_text(label: str, failed: list[tuple[dict, Exception]]) -> str:
  lines = [f"· {e['pdno']} 주문번호 {e['odno']} ({error})" for e, error in failed]
  return '\n'.join([f'⚠️ [{label}] 1차 체결을 확인하지 못했습니다. 다음 확인 때 다시 시도합니다:'] + lines)
