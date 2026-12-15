# 네트워크 없이: 뉴스는 공시와 같은 API를 제공처 없이 부르고, 공시 줄만 뺀다
from datetime import date, timedelta

from kis.disclosure import PAGE_SIZE
from kis.news import ALL_PROVIDERS, fetch_news, news_fetcher, only_news

def row(srno: str, entp: str, day: date = date(2026, 12, 14)) -> dict:
  return {'cntt_usiq_srno': srno, 'news_ofer_entp_code': entp, 'iscd1': 'X', 'data_dt': day, 'data_tm': '090000'}

def test_only_news_drops_all_disclosure_codes():
  rows = [row('1', '4'), row('2', 'F'), row('3', 'G'), row('4', 'A'), row('5', '2'), row('6', 'I'), row('7', 'N'), row('8', 'H')]
  assert [r['cntt_usiq_srno'] for r in only_news(rows)] == ['1', '4', '5']

def test_news_fetcher_leaves_provider_code_blank(monkeypatch):
  seen = []
  monkeypatch.setattr('kis.disclosure.kis_get', lambda path, tr, params: seen.append(params['FID_NEWS_OFER_ENTP_CODE']) or {'output': []})
  news_fetcher()('005930', None, '')
  assert seen == [ALL_PROVIDERS] == ['']

def test_fetch_news_pages_back_and_removes_disclosures_after_paging():
  # 공시가 섞인 100건을 커서로 끝까지 받아도 기사만 남는다 (공시도 한 페이지 자리를 차지하므로 걸러내기는 받은 뒤에 한다)
  base = date(2026, 12, 14)
  rows = [{**row(str(i), 'F' if i % 4 == 0 else '5', base - timedelta(days=i))} for i in range(100)]
  def fetch(code, day, time):
    pool = rows if day is None else [r for r in rows if (r['data_dt'], r['data_tm']) <= (day, time)]
    return pool[:PAGE_SIZE]
  got = fetch_news('X', date(2000, 1, 1), fetch=fetch)
  assert len(got) == 75 and all(r['news_ofer_entp_code'] == '5' for r in got)
