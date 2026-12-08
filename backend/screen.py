# 유니버스 전 종목의 후보를 출력한다 (DB는 읽기만 함)
#   uv run python screen.py        확정 일봉 기준 "내일 후보" (장 마감 후 일봉을 받은 뒤)
#   uv run python screen.py --now  장중 현재가 기준 후보 (오늘 봉은 저장하지 않고 버린다)
#   --messages 를 붙이면 텔레그램 알림 글자와 버튼을 미리 보여 준다 (보내지는 않는다)
import sys

from sqlalchemy.orm import Session

from check_splits import load_rows
from collect_universe import with_throttle_and_retry
from database import engine
from kis_universe import load_candidates
from live_screen import fetch_live_bars, screen_now
from market_hours import confirmed_rows, last_closed_date, now_kst
from screener import screen_all
from telegram_messages import build_messages
from universe_filter import select_universe

def latest_date(rows_by_code: dict):
  return max(rows[-1]['stck_bsop_date'] for rows in rows_by_code.values() if rows)

def line(f: dict) -> str:
  c = f['candidate']
  below = ' [이미 매수가 아래]' if c.below else ''
  return (f'{f["code"]} {f["name"]} 종가 {f["close"]:,} · 선 {c.lower:,}(상단 {c.upper:,}) · 예약가 {c.zone_price:,}'
          f' · 거리 {c.distance:.1%} · 시총 {f["market_cap"]:,}억 · 1,500억 {f["big_volume_days"]}회 · 상단 터치 {f["days_since_touch"]}일 전{below}')

def show_messages(found: list[dict], as_of, live: bool) -> None:
  for message in build_messages(found, as_of, live):
    print('-' * 40)
    print(message.text)
    for row in message.buttons:
      print('  ' + '  '.join(f'[{b.text}]' for b in row))

def show(title: str, universe: list[dict], found: list[dict], as_of, live: bool = False) -> None:
  if '--messages' in sys.argv:
    return show_messages(found, as_of, live)
  print(f'{title} · 유니버스 {len(universe)}개 · 후보 {len(found)}개')
  print('이 기법의 조건에 맞는 종목이며, 상승을 보장하지 않습니다')
  for f in found:
    print(' ', line(f))

def run_live(universe: list[dict], rows_by_code: dict) -> None:
  # 장중 현재가 기준. 오늘 봉은 받아서 계산만 하고 DB에는 저장하지 않는다
  today = now_kst().date()
  bars, failed = fetch_live_bars([s['code'] for s in universe], today, fetch=with_throttle_and_retry())
  if not bars:
    print(f'{today} 장중 데이터가 없습니다 (휴장이거나 장 시작 전)')
    return
  found = screen_now(universe, rows_by_code, bars, today)
  show(f'장중 현재가 기준 {today} (확정 아님, 받은 종목 {len(bars)}개 · 실패 {len(failed)}개)', universe, found, today, live=True)

if __name__ == '__main__':
  with Session(engine) as session:
    loaded = load_rows(session)
  cutoff = last_closed_date(now_kst())  # 장 마감 전에는 오늘 반쪽 봉을 쓰지 않는다
  rows_by_code = {code: confirmed_rows(rows, cutoff) for code, rows in loaded.items()}
  as_of = latest_date(rows_by_code)
  universe = select_universe(load_candidates(), rows_by_code, as_of)
  if '--now' in sys.argv:
    run_live(universe, rows_by_code)
  else:
    show(f'기준일 {as_of}', universe, screen_all(universe, rows_by_code, as_of), as_of)
