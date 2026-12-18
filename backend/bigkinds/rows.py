# 빅카인즈 엑셀 한 줄 → news 행 (collect/news_store.py가 받는 모양). 순수 함수
# 엑셀 열 이름은 빅카인즈가 준 그대로: 뉴스 식별자 · 일자 · 언론사 · 기고자 · 제목 · 기관 · URL (나머지 열은 쓰지 않는다)
from datetime import date, datetime

BYLINE_MAX = 200

def parse_day(text: str) -> date | None:
  try:
    return datetime.strptime(text.strip(), '%Y%m%d').date()
  except ValueError:
    return None

def time_of(news_id: str) -> str | None:
  # '02100851.20261218105207001' → '105207' (가운데 14자리가 작성 일시)
  stamp = news_id.split('.')[1] if '.' in news_id else ''
  return stamp[8:14] if len(stamp) >= 14 and stamp[8:14].isdigit() else None

def to_news_rows(item: dict[str, str], codes: list[str]) -> list[dict]:
  # 찾은 종목마다 한 줄. 식별자 · 제목 · 날짜가 없으면 버린다
  news_id, title, day = item.get('뉴스 식별자', ''), item.get('제목', '').strip(), parse_day(item.get('일자', ''))
  if not (news_id and title and day):
    return []
  base = {
    'source': 'bigkinds', 'source_id': news_id, 'data_dt': day, 'data_tm': time_of(news_id), 'title': title,
    'byline': (item.get('기고자') or None) and item['기고자'][:BYLINE_MAX], 'url': item.get('URL') or None,
    'provider_name': item.get('언론사') or None, 'kis_code': None,
  }
  return [{**base, 'stck_shrn_iscd': code} for code in codes]
