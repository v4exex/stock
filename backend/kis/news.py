# KIS 종합 시황/공시(제목) → 뉴스 기사 제목. 공시와 같은 API(kis.disclosure)를 뉴스 제공 업체 코드를 비워 부르면 모든 제공처의 기사와 공시가 섞여 온다
# 공시(F · G)는 disclosures가 따로 맡으므로 기사만 남긴다. 페이징(최신순 40건, 날짜 · 시각 커서)은 공시와 같다
from kis.disclosure import DISCLOSURE_CODES, fetch_range, page_fetcher

ALL_PROVIDERS = ''   # 제공 업체 코드를 비우면 한국경제 · 이데일리 · 연합뉴스 등 모든 제공처가 온다

def news_fetcher():
  # 제공처를 고정하지 않은 (code, day, time) 조회 함수. collect.universe.with_throttle_and_retry가 이 모양을 받는다
  return page_fetcher(ALL_PROVIDERS)

def only_news(rows: list[dict]) -> list[dict]:
  # 공시 줄을 뺀다 (공시는 disclosures에 이미 있다)
  return [r for r in rows if r['news_ofer_entp_code'] not in DISCLOSURE_CODES]

def fetch_news(code: str, start, fetch=None) -> list[dict]:
  # start 이후의 기사 제목을 모두 받는다 (공시 제외)
  return only_news(fetch_range(code, start, fetch=fetch or news_fetcher()))
