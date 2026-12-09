# DB 일봉 + 마스터 파일로 최종 유니버스를 구해 요약을 출력한다 (읽기만 함). 사용: uv run python -m screening.screening/select_universe
from datetime import date

from sqlalchemy.orm import Session

from backtest.check_splits import load_rows
from database import engine
from kis.universe import load_candidates
from screening.universe_filter import select_universe

if __name__ == '__main__':
  with Session(engine) as session:
    rows_by_code = load_rows(session)
  candidates = load_candidates()
  universe = select_universe(candidates, rows_by_code, date.today())
  large = [s for s in universe if s['tier'] == 'large']
  print(f'마스터 후보 {len(candidates)}개 중 일봉 보유 {sum(s["code"] in rows_by_code for s in candidates)}개')
  print(f'유니버스 {len(universe)}개 (대형 {len(large)} · 중소형 {len(universe) - len(large)})')
  for s in universe[:10]:
    print(f'  {s["code"]} {s["name"]} 시총 {s["market_cap"]}억 {s["tier"]} 1,500억 출현 {s["big_volume_days"]}회')
