# DB 없이: 제목 키워드 판정과 날짜 창 계산만 확인한다
from datetime import date

from screening.bad_news import bad_dates, first_between, kinds_of, recent_bad_news, recent_before

def test_rights_offering_decision_is_bad_but_results_and_subsidiary_are_not():
  assert kinds_of('삼천당제약(주) 유상증자결정') == ['유상증자']
  assert kinds_of('(정정)유상증자결정') == ['유상증자']
  assert kinds_of('유상증자결정(종속회사의 주요경영사항)') == []
  assert kinds_of('(주)아이엠금융지주 유상증자결정(자회사의 주요경영사항)') == []
  assert kinds_of('유상증자 또는 주식관련사채 등의 발행결과(자율공시)') == []
  assert kinds_of('추가상장(유상증자(제1자배정))') == []

def test_liquidity_crisis_keywords_skip_release_and_warning():
  assert kinds_of('회생절차개시신청') == ['유동성위기']
  assert kinds_of('관리종목지정') == ['유동성위기']
  assert kinds_of('관리종목지정해제') == []
  assert kinds_of('투자유의안내(우선주 관리종목지정 우려예고)') == []

def test_embezzlement_and_unrelated_titles():
  assert kinds_of('횡령ㆍ배임사실확인') == ['횡령배임']
  assert kinds_of('주권매매거래정지(무상증자)') == []
  assert kinds_of('상장폐지결정', ('유상증자',)) == []

def test_kinds_filter_limits_which_rules_apply():
  assert kinds_of('횡령ㆍ배임사실확인', ('유상증자',)) == []

def test_bad_dates_groups_by_code_sorted_unique():
  rows = [('A', date(2024, 3, 2), '유상증자결정'), ('A', date(2024, 1, 5), '(정정)유상증자결정'),
          ('A', date(2024, 3, 2), '유상증자결정'), ('B', date(2024, 1, 1), '정기주주총회결과'), ('B', date(2024, 2, 1), '횡령ㆍ배임사실확인')]
  assert bad_dates(rows, ('유상증자',)) == {'A': [date(2024, 1, 5), date(2024, 3, 2)]}

def test_recent_before_includes_signal_day_and_window_edge_only():
  dates = [date(2024, 1, 10)]
  assert recent_before(dates, date(2024, 1, 10), 10)       # 당일
  assert recent_before(dates, date(2024, 1, 20), 10)       # 10일 전까지
  assert not recent_before(dates, date(2024, 1, 21), 10)
  assert not recent_before(dates, date(2024, 1, 9), 10)    # 아직 안 나온 공시는 보지 않는다
  assert not recent_before([], date(2024, 1, 9), 10)

def test_first_between_is_after_entry_through_end():
  dates = [date(2024, 1, 10), date(2024, 2, 1), date(2024, 5, 1)]
  assert first_between(dates, date(2024, 1, 10), date(2024, 3, 1)) == date(2024, 2, 1)   # 매수일 당일 공시는 제외
  assert first_between(dates, date(2024, 2, 1), date(2024, 3, 1)) is None

# ── 알림용 최근 악재 목록 ──

from screening.bad_news import BadNews

def test_recent_bad_news_keeps_window_sorted_newest_first():
  titles = [(date(2024, 3, 1), '유상증자결정'), (date(2024, 3, 8), '횡령ㆍ배임사실확인'), (date(2024, 2, 1), '유상증자결정'),
            (date(2024, 3, 9), '정기주주총회결과'), (date(2024, 3, 11), '회생절차개시신청')]
  got = recent_bad_news(titles, date(2024, 3, 10), 10)
  assert got == [BadNews(date(2024, 3, 8), '횡령배임', '횡령ㆍ배임사실확인'), BadNews(date(2024, 3, 1), '유상증자', '유상증자결정')]

def test_recent_bad_news_empty_when_nothing_matches():
  assert recent_bad_news([], date(2024, 3, 10), 10) == []
  assert recent_bad_news([(date(2024, 3, 9), '관리종목지정해제')], date(2024, 3, 10), 10) == []
