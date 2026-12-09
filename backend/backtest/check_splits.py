# DB 일봉에서 분할 의심일을 찾아 보여 준다 (읽기만 함). 오탐(수집 누락 등) 확인용
# 사용: uv run python -m backtest.backtest/check_splits
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from screening.daily_clean import is_split_day
from database import engine
from models import DailyPrice

def load_rows(session: Session) -> dict[str, list[dict]]:
  # 종목별 날짜 오름차순 일봉
  by_code = defaultdict(list)
  query = select(DailyPrice).order_by(DailyPrice.stck_shrn_iscd, DailyPrice.stck_bsop_date)
  for r in session.scalars(query):
    by_code[r.stck_shrn_iscd].append({c.name: getattr(r, c.name) for c in DailyPrice.__table__.columns})
  return by_code

def suspects(rows: list[dict]) -> list[dict]:
  # 의심일마다 판단에 쓸 값을 모은다. gap_days가 길면 수집 누락, API의 prtt_rate · flng_cls_code · mod_yn이 있으면 진짜 분할일 가능성이 크다
  return [
    {
      'date': row['stck_bsop_date'], 'prev_close': prev['stck_clpr'], 'close': row['stck_clpr'],
      'prdy_vrss': row['prdy_vrss'], 'gap_days': (row['stck_bsop_date'] - prev['stck_bsop_date']).days,
      'flng': row['flng_cls_code'], 'prtt': row['prtt_rate'], 'mod': row['mod_yn'],
    }
    for prev, row in zip(rows, rows[1:]) if is_split_day(prev, row)
  ]

if __name__ == '__main__':
  with Session(engine) as session:
    data = load_rows(session)
  hits = {code: suspects(rows) for code, rows in data.items()}
  hits = {code: s for code, s in hits.items() if s}
  for code, items in hits.items():
    for s in items:
      print(code, s)
  print(f'종목 {len(data)}개 중 분할 의심 {len(hits)}개 (의심일 {sum(map(len, hits.values()))}건)')
