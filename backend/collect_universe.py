# 유니버스 후보 종목의 일봉을 2020-01-01부터 받는다. 이미 받은 종목은 건너뛰어 끊겨도 다시 돌리면 이어진다
# 사용: uv run python collect_universe.py
import time
from datetime import date
from typing import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from collect_daily import collect
from database import engine
from kis_daily import fetch_page
from kis_universe import load_candidates
from models import DailyPrice

START = date(2020, 1, 1)
CALL_INTERVAL = 0.12  # 호출 사이 쉬는 초 (KIS 초당 호출 제한 여유)
RETRIES = 3
RETRY_WAIT = 2.0

def with_throttle_and_retry(
  fetch: Callable = fetch_page,
  sleep: Callable[[float], None] = time.sleep,
) -> Callable:
  # 호출마다 잠깐 쉬고, 실패하면 간격을 늘려 다시 시도한다 (마지막 시도도 실패하면 오류를 던진다)
  def wrapped(code, start, end):
    for attempt in range(RETRIES):
      sleep(CALL_INTERVAL)
      try:
        return fetch(code, start, end)
      except Exception:
        if attempt == RETRIES - 1:
          raise
        sleep(RETRY_WAIT * (attempt + 1))
  return wrapped

def collected_codes() -> set[str]:
  with Session(engine) as session:
    return set(session.scalars(select(DailyPrice.stck_shrn_iscd).distinct()))

def run(codes: list[str], collect_one: Callable[[str], int]) -> list[str]:
  # 종목마다 받고, 실패한 종목 코드를 모아 돌려준다 (한 종목이 실패해도 계속 진행)
  failed = []
  for i, code in enumerate(codes, 1):
    try:
      print(f'[{i}/{len(codes)}] {code} {collect_one(code)}건', flush=True)
    except Exception as e:
      failed.append(code)
      print(f'[{i}/{len(codes)}] {code} 실패: {e}', flush=True)
  return failed

if __name__ == '__main__':
  done = collected_codes()
  codes = [s['code'] for s in load_candidates(exclude=done)]
  print(f'받을 종목 {len(codes)}개 (이미 받은 {len(done)}개 제외)')
  fetch = with_throttle_and_retry()
  failed = run(codes, lambda c: collect(c, START, date.today(), fetch=fetch))
  print(f'끝. 실패 {len(failed)}개: {failed}')
