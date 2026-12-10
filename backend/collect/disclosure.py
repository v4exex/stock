# 종목별 거래소 공시 제목을 받아 DB에 저장한다 (같은 공시는 덮어쓴다). 처음 받기와 이어 받기를 같은 명령으로 한다
# 사용: uv run python -m collect.disclosure           → 종목마다 마지막 저장일부터(없으면 2020-01-01부터)
#       uv run python -m collect.disclosure 20200101  → 시작일을 지정 / 005930 같은 종목코드를 뒤에 주면 그 종목만
# 대상 종목은 daily_prices에 일봉이 있는 종목이다
import sys
from datetime import date, datetime

from sqlalchemy import distinct, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from collect.universe import with_throttle_and_retry
from database import engine
from kis.disclosure import DISCLOSURE_CODES, fetch_range, page_fetcher
from models import DailyPrice, Disclosure

DEFAULT_START = date(2020, 1, 1)

CHUNK_SIZE = 2000  # 한 번에 넣는 행 수. 8컬럼 × 행 수가 PostgreSQL 파라미터 한도(65,535)를 넘으면 안 된다

def chunks(rows: list[dict], size: int = CHUNK_SIZE) -> list[list[dict]]:
  return [rows[i:i + size] for i in range(0, len(rows), size)]

def upsert_chunk(session: Session, rows: list[dict]) -> None:
  stmt = insert(Disclosure).values(rows)
  updates = {c.name: stmt.excluded[c.name] for c in Disclosure.__table__.columns if not c.primary_key}
  session.execute(stmt.on_conflict_do_update(index_elements=['cntt_usiq_srno', 'iscd1'], set_=updates))

def upsert_rows(session: Session, rows: list[dict]) -> int:
  for part in chunks(rows):
    upsert_chunk(session, part)
  return len(rows)

def start_of(last_saved: date | None, override: date | None, default: date = DEFAULT_START) -> date:
  # 받기 시작일. 지정한 날짜 > 마지막 저장일(그날 늦게 올라온 공시까지 받으려고 당일 포함) > 기본 시작일
  return override or last_saved or default

def target_codes(session: Session) -> list[str]:
  return sorted(session.scalars(select(distinct(DailyPrice.stck_shrn_iscd))))

def last_saved_dates(session: Session) -> dict[tuple[str, str], date]:
  # (종목코드, 제공처 코드)별 마지막 저장일. 제공처마다 따로 이어 받아야 코스닥 공시가 빠지지 않는다
  query = select(Disclosure.iscd1, Disclosure.news_ofer_entp_code, func.max(Disclosure.data_dt)).group_by(Disclosure.iscd1, Disclosure.news_ofer_entp_code)
  return {(code, entp): last for code, entp, last in session.execute(query).all()}

def collect(code: str, start: date, fetch) -> int:
  rows = fetch_range(code, start, fetch=fetch)
  with Session(engine) as session, session.begin():
    return upsert_rows(session, rows)

def parse_args(args: list[str]) -> tuple[date | None, list[str]]:
  # 8자리 숫자는 시작일, 6자리는 종목코드
  dates = [datetime.strptime(a, '%Y%m%d').date() for a in args if len(a) == 8 and a.isdigit()]
  return (dates[0] if dates else None), [a for a in args if len(a) == 6]

if __name__ == '__main__':
  override, only = parse_args(sys.argv[1:])
  with Session(engine) as session:
    codes, saved = only or target_codes(session), last_saved_dates(session)
  fetchers = {entp: with_throttle_and_retry(page_fetcher(entp)) for entp in DISCLOSURE_CODES}
  for i, code in enumerate(codes, 1):
    counts = {entp: collect(code, start_of(saved.get((code, entp)), override), fetch=f) for entp, f in fetchers.items()}
    print(f'[{i}/{len(codes)}] {code}: ' + ' '.join(f'{e}={n}건' for e, n in counts.items()), flush=True)
