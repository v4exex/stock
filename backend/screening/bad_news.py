# 악재 공시 판정 (제목 키워드, 순수 함수). 악재를 늘리려면 BAD_NEWS에 규칙 하나를 추가한다
# 판정은 disclosures.hts_pbnt_titl_cntt(제목)만 본다. 제목에 드러나지 않는 악재(실적 악화 · MSCI 편출)는 못 잡는다
from bisect import bisect_left, bisect_right
from datetime import date, timedelta
from typing import NamedTuple

class Rule(NamedTuple):
  include: tuple[str, ...]            # 하나라도 제목에 있으면 후보
  exclude: tuple[str, ...] = ()       # 하나라도 있으면 악재가 아니다 (정정 · 결과 · 해제 같은 오탐)

BAD_NEWS: dict[str, Rule] = {
  '유상증자': Rule(('유상증자결정',), ('종속회사', '자회사', '발행결과', '청약결과', '추가상장', '철회')),
  '유동성위기': Rule(('회생절차개시', '부도발생', '관리종목지정', '의견거절', '부적정', '자본잠식'), ('해제', '해소', '우려', '예고')),
  '횡령배임': Rule(('횡령', '배임'), ('혐의없음',)),
}

def matches(rule: Rule, title: str) -> bool:
  return any(k in title for k in rule.include) and not any(k in title for k in rule.exclude)

def kinds_of(title: str, kinds: tuple[str, ...] | None = None) -> list[str]:
  # 제목이 해당하는 악재 이름들. kinds를 주면 그 악재만 본다
  return [name for name, rule in BAD_NEWS.items() if (kinds is None or name in kinds) and matches(rule, title)]

def bad_dates(rows: list[tuple[str, date, str]], kinds: tuple[str, ...]) -> dict[str, list[date]]:
  # (종목코드, 작성 일자, 제목) 목록에서 종목별 악재 공시 날짜(오름차순, 중복 제거)
  found: dict[str, set[date]] = {}
  for code, day, title in rows:
    if kinds_of(title, kinds):
      found.setdefault(code, set()).add(day)
  return {code: sorted(days) for code, days in found.items()}

def recent_before(dates: list[date], day: date, window: int) -> bool:
  # day 당일을 포함해 직전 window일 안에 악재 공시가 있었나 (매수 제외 판정)
  i = bisect_left(dates, day - timedelta(days=window))
  return i < len(dates) and dates[i] <= day

class BadNews(NamedTuple):
  day: date
  kind: str
  title: str

def recent_bad_news(titles: list[tuple[date, str]], as_of: date, window: int) -> list[BadNews]:
  # (작성 일자, 제목) 중 as_of 당일을 포함해 직전 window일 안의 악재 공시. 최신순, 한 공시가 여러 악재면 첫 악재 이름만
  since = as_of - timedelta(days=window)
  found = [BadNews(day, kinds[0], title) for day, title in titles if since <= day <= as_of and (kinds := kinds_of(title))]
  return sorted(found, key=lambda b: b.day, reverse=True)

def first_between(dates: list[date], after: date, until: date) -> date | None:
  # after 다음 날부터 until(포함)까지 처음 나온 악재 공시 날짜 (보유 중 정리 판정)
  i = bisect_right(dates, after)
  return dates[i] if i < len(dates) and dates[i] <= until else None
