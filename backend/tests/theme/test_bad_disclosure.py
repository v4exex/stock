# 악재 공시 고르기: 처음 결정 공시만, 다시 알리는 공시 · 다른 회사 · 좋은 소식은 뺀다
from theme.bad_disclosure import bad_label

def test_first_decisions_are_bad():
  assert bad_label('(주)엘앤에프 유상증자결정(제3자배정)') == '유상증자'
  assert bad_label('롯데관광개발(주) 전환사채권발행결정') == 'CB·BW·EB'
  assert bad_label('(주)STX 감자결정') == '감자'
  assert bad_label('현대건설(주) 단일판매ㆍ공급계약 해지') == '계약 해지'
  assert bad_label('앱클론(주) 관리종목지정(매출액 30억원 미달)') == '관리종목'
  assert bad_label('(주)녹십자 불성실공시법인지정') == '불성실공시'
  assert bad_label('조회공시요구(현저한시황변동)에대한답변(중요정보 없음)') == '조회공시 답변'
  assert bad_label('(주)에스엠엔터테인먼트 풍문 또는 보도에 대한 해명(미확정)') == '조회공시 답변'
  assert bad_label('회생절차개시결정') == '회생절차'

def test_repeats_other_companies_and_good_news_are_skipped():
  for title in ('(주)나노신소재 (정정)유상증자결정(제3자배정)', '엘지디스플레이(주) 유상증자 또는 주식관련사채 등의 청약결과(자율공시)',
                '(주)빛과전자 추가상장(유상증자(제3자배정))', '(주)케이씨씨 유상증자결정(종속회사의 주요경영사항)',
                '삼성전자(주) 해외증권시장주권등상장폐지', '미래에셋증권(주) 상장지수증권 상장폐지(미래에셋 에너지화학 Core5 ETN)',
                '(주)삼양홀딩스 투자유의안내(삼양홀딩스1우선주 관리종목지정 우려예고)', '회생절차 종결결정',
                '(주)신도리코 자기주식취득 신탁계약 해지 결정', '(주)금양 관리종목지정사유변경', '삼성전자(주) 단일판매ㆍ공급계약체결'):
    assert bad_label(title) is None, title
