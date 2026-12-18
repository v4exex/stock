# 종목별 뉴스 기사 제목을 받아 news(출처 kis)에 저장한다 (같은 기사는 덮어쓴다). 처음 받기와 이어 받기를 같은 명령으로 한다
# 12-18부터 news_titles 대신 news에 쓴다 (spec/06 "뉴스 테이블 합치기")
# 사용: uv run python -m collect.news           → 종목마다 마지막 저장일부터(없으면 최근 30일)
#       uv run python -m collect.news 20260901  → 시작일을 지정 / 005930 같은 종목코드를 뒤에 주면 그 종목만
# 대상 종목은 daily_prices에 일봉이 있는 종목이다. 뉴스는 과거를 나중에 못 받을 수 있어 매일 쌓아 두는 것이 목적이다
import sys
from datetime import date, timedelta

from sqlalchemy.orm import Session

from collect.disclosure import parse_args, start_of, target_codes
from collect.news_store import last_saved_dates, save_news
from collect.universe import with_throttle_and_retry
from database import engine
from kis.market_hours import now_kst
from kis.news import fetch_news, news_fetcher

DEFAULT_DAYS = 30   # 저장된 기사가 없는 종목은 오늘부터 이만큼 과거까지 받는다. 더 깊이 받으려면 시작일(8자리)을 준다

def default_start(today: date, days: int = DEFAULT_DAYS) -> date:
  return today - timedelta(days=days)

def to_news_row(row: dict) -> dict:
  # 한투 응답 행(kis.disclosure.to_row 모양) → news_store가 받는 모양. 순수 함수
  return {
    'source': 'kis', 'source_id': row['cntt_usiq_srno'], 'stck_shrn_iscd': row['iscd1'],
    'data_dt': row['data_dt'], 'data_tm': row.get('data_tm'), 'title': row['hts_pbnt_titl_cntt'],
    'provider_name': row.get('dorg'), 'kis_code': row.get('news_ofer_entp_code'),
  }

def collect(code: str, start: date, fetch) -> int:
  rows = [to_news_row(r) for r in fetch_news(code, start, fetch=fetch)]
  with Session(engine) as session, session.begin():
    return save_news(session, rows)

if __name__ == '__main__':
  override, only = parse_args(sys.argv[1:])
  fallback = default_start(now_kst().date())
  with Session(engine) as session:
    codes, saved = only or target_codes(session), last_saved_dates(session, 'kis')
  fetch = with_throttle_and_retry(news_fetcher())
  failed = []
  for i, code in enumerate(codes, 1):
    try:
      count = collect(code, start_of(saved.get(code), override, fallback), fetch=fetch)
      print(f'[{i}/{len(codes)}] {code}: {count}건', flush=True)
    except Exception as error:   # 한 종목이 실패해도 계속 받는다. 다시 실행하면 마지막 저장일부터 이어 받는다
      failed.append(code)
      print(f'[{i}/{len(codes)}] {code}: 실패 ({error})', flush=True)
  print('끝. 실패 종목: ' + (' '.join(failed) if failed else '없음'))
  sys.exit(1 if failed else 0)
