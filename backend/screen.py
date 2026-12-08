# 장 마감 후 일봉이 DB에 반영된 상태에서, 유니버스 전 종목의 "내일 후보"를 출력한다 (읽기만 함). 사용: uv run python screen.py
from sqlalchemy.orm import Session

from check_splits import load_rows
from database import engine
from kis_universe import load_candidates
from screener import screen_all
from universe_filter import select_universe

def latest_date(rows_by_code: dict):
  return max(rows[-1]['stck_bsop_date'] for rows in rows_by_code.values() if rows)

def line(f: dict) -> str:
  c = f['candidate']
  below = ' [이미 매수가 아래]' if c.below else ''
  return (f'{f["code"]} {f["name"]} 종가 {f["close"]:,} · 선 {c.lower:,}(상단 {c.upper:,}) · 예약가 {c.zone_price:,}'
          f' · 거리 {c.distance:.1%} · 시총 {f["market_cap"]:,}억 · 1,500억 {f["big_volume_days"]}회{below}')

if __name__ == '__main__':
  with Session(engine) as session:
    rows_by_code = load_rows(session)
  as_of = latest_date(rows_by_code)
  universe = select_universe(load_candidates(), rows_by_code, as_of)
  found = screen_all(universe, rows_by_code, as_of)
  print(f'기준일 {as_of} · 유니버스 {len(universe)}개 · 후보 {len(found)}개')
  print('이 기법의 조건에 맞는 종목이며, 상승을 보장하지 않습니다')
  for f in found:
    print(' ', line(f))
