# DB 없이: 후보에 최근 악재 공시를 붙이는 순수 함수만 확인한다
from datetime import date

from screening.bad_news import BadNews
from screening.bad_news_alert import attach_bad_news

def test_attach_adds_bad_news_per_code_and_keeps_other_fields():
  found = [{'code': 'A', 'name': '가'}, {'code': 'B', 'name': '나'}]
  titles = {'A': [(date(2024, 3, 8), '유상증자결정'), (date(2024, 1, 1), '유상증자결정')]}
  got = attach_bad_news(found, titles, date(2024, 3, 10), 10)
  assert got[0] == {'code': 'A', 'name': '가', 'bad_news': [BadNews(date(2024, 3, 8), '유상증자', '유상증자결정')]}
  assert got[1]['bad_news'] == [] and found[0].get('bad_news') is None   # 원본은 바꾸지 않는다
