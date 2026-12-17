# 1차가 체결된 종목에 2차 기간예약 매수(-17 · -20 · -23%)를 건다 (rn기법.md 12절). 버튼 없이 봇이 내는 유일한 매수 주문이다
# 순서: 기록 저장 → 전송 → 순번 기록. 먼저 저장해서 중간에 꺼져도 같은 예약을 두 번 보내지 않는다
# 실전(TRADING_MODE=live)에서만 돈다. 이미 전부 판 종목(잔고에 없음)에는 걸지 않는다
from datetime import date, datetime, time, timedelta
from typing import Callable, NamedTuple

from sqlalchemy.orm import Session

from bot.open_positions import fetch_holdings
from bot.second_store import delete_second, load_filled_entries, load_reserved_keys, mark_second_seq, save_second
from bot.second_text import check_failed_text, second_text
from database import engine
from kis.account import parse_account
from kis.market_hours import KST, RESV_OPEN, is_resv_open, now_kst
from kis.order_resv import MAX_RESV_DAYS, place_resv_buy, refusal
from kis.session import trading_session
from rn.order_plan import second_buy_deadline
from rn.second_split import plan_second_split

SECOND_AT = time(16, 0)   # 한투 기간예약 배치(약 15:35~15:55)가 끝난 뒤

Result = tuple[dict, str, str]   # (예약 행, 상태, 순번 또는 사유)

class Io(NamedTuple):
  # 바깥과 닿는 일들. 테스트에서는 가짜로 바꾼다
  refuse: Callable[[str, int, int, date], str | None]   # (종목, 수량, 가격, 종료일) → 막는 사유
  save: Callable[[dict], None]
  place: Callable[[str, int, int, date], str]           # → 예약순번
  mark: Callable[[dict, str], None]
  remove: Callable[[dict], None]

def is_ready(now: datetime) -> bool:
  # 예약을 걸어도 되는 시각. 접수 시간이라도 배치가 도는 15:40~16:00은 피한다
  return is_resv_open(now) and not RESV_OPEN <= now.astimezone(KST).time() < SECOND_AT

def first_fill_price(entry: dict) -> int:
  # 2차 가격의 기준 = 1차의 실제 평균 체결가 (체결금액 ÷ 체결수량, 내림). 예약가(zone_price)와 다르게 체결돼도 1차 대비 -17 · -20 · -23%
  return entry['tot_ccld_amt'] // entry['tot_ccld_qty']

def second_rows(entry: dict, reserved: set[tuple[date, str, int]], today: date) -> list[dict]:
  # 이 1차 체결에 아직 걸지 않은 예약 행들. 허용 기간(체결일 + 보유일/2)이 지났으면 없다
  end = min(second_buy_deadline(entry['filled_dt'], entry['hold_days']), today + timedelta(days=MAX_RESV_DAYS))
  if end <= today:
    return []
  return [{'ord_dt': entry['ord_dt'], 'odno': entry['odno'], 'drop_pct': o.drop_pct, 'ord_rsvn_qty': o.quantity, 'ord_rsvn_unpr': o.price,
           'rsvn_end_dt': end, 'rsvn_ord_rcit_dt': today}
          for o in plan_second_split(first_fill_price(entry), entry['tot_ccld_amt']) if (entry['ord_dt'], entry['odno'], o.drop_pct) not in reserved]

def reserve(code: str, row: dict, io: Io) -> Result:
  order = (code, row['ord_rsvn_qty'], row['ord_rsvn_unpr'], row['rsvn_end_dt'])
  reason = io.refuse(*order)
  if reason:
    return row, 'blocked', reason
  try:
    io.save(row)
  except Exception as error:      # 기록하지 못하면 보내지 않는다
    return row, 'blocked', f'기록 저장 실패 ({error})'
  try:
    seq = io.place(*order)
  except RuntimeError as error:   # KIS가 거절 메시지를 준 경우: 접수되지 않았다
    io.remove(row)
    return row, 'rejected', str(error)
  except Exception as error:      # 네트워크 끊김 등: 접수됐는지 모른다. 기록을 남겨 다시 보내지 않는다
    return row, 'unknown', str(error)
  try:
    io.mark(row, seq)
  except Exception:
    return row, 'unsaved', seq
  return row, 'accepted', seq

def latest_per_code(entries: list[dict]) -> list[dict]:
  # 같은 종목에 1차 기록이 여럿이면(팔고 다시 산 경우) 가장 나중에 체결된 하나만 쓴다. 이전 기록으로 2차를 또 걸면 같은 종목에 예약이 겹친다
  latest: dict[str, dict] = {}
  for entry in sorted(entries, key=lambda e: (e['filled_dt'], e['ord_dt'], e['odno'])):
    latest[entry['pdno']] = entry
  return list(latest.values())

def reserve_all(label: str, entries: list[dict], reserved: set, names: dict[str, str], today: date, io: Io) -> list[str]:
  # names: 지금 보유한 종목 {코드: 이름}. 종목마다 알림 글 하나. 새로 걸 것이 없으면 글도 없다
  held = [(e, second_rows(e, reserved, today)) for e in latest_per_code(entries) if e['pdno'] in names]
  return [second_text(label, e, names[e['pdno']], [reserve(e['pdno'], row, io) for row in rows]) for e, rows in held if rows]

def _in_db(work: Callable, *args) -> None:
  with Session(engine) as db, db.begin():
    work(db, *args)

def run_second_orders() -> str | None:
  # 실제 연결: DB의 체결 기록 + 한투 잔고 → 예약 → 알림 글
  kis, now = trading_session('live'), now_kst()
  account, today = parse_account(kis.account_no), now.date()
  with Session(engine) as db:
    entries, reserved = load_filled_entries(db, today), load_reserved_keys(db)
  if not entries:
    return None
  names = {h['pdno']: h['prdt_name'] for h in fetch_holdings(account, kis)}
  io = Io(refuse=lambda code, qty, price, end: refusal(code, qty, price, end, now_kst()),
          save=lambda row: _in_db(save_second, row),
          place=lambda code, qty, price, end: place_resv_buy(account, code, qty, price, end, kis.post)['rsvn_ord_seq'],
          mark=lambda row, seq: _in_db(mark_second_seq, row, seq),
          remove=lambda row: _in_db(delete_second, row))
  return '\n\n'.join(reserve_all(kis.label, entries, reserved, names, today, io)) or None

def live_second_check(include_today: bool = True) -> str | None:
  # 반복 작업이 부르는 모양. 돈이 나가는 일이라 오류도 조용히 넘기지 않고 글로 알린다
  if not is_ready(now_kst()):
    return None
  try:
    return run_second_orders()
  except Exception as error:
    return check_failed_text('실전', error)
