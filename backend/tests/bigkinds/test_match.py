# 제목에서 국내 종목 찾기: 긴 이름 먼저 · 단어 안의 이름 버리기 · 짧은 이름은 기관 열 확인 · 줄임말
from bigkinds.match import by_length, find_codes, listed_names, orgs_of

STOCKS = [
  {'code': '000660', 'name': 'SK하이닉스', 'group': 'ST'}, {'code': '034730', 'name': 'SK', 'group': 'ST'},
  {'code': '005930', 'name': '삼성전자', 'group': 'ST'}, {'code': '005935', 'name': '삼성전자우', 'group': 'ST'},
  {'code': '049080', 'name': '이닉스', 'group': 'ST'}, {'code': '001680', 'name': '대상', 'group': 'ST'},
  {'code': '010690', 'name': '화신', 'group': 'ST'}, {'code': '030200', 'name': 'KT', 'group': 'ST'},
  {'code': '069500', 'name': 'KODEX 200', 'group': 'EF'}, {'code': '445970', 'name': '엔에이치스팩30호', 'group': 'ST'},
]
NAMES = listed_names(STOCKS)
ORDERED = by_length(NAMES)

def codes(title: str, orgs: str = '') -> list[str]:
  return find_codes(title, ORDERED, orgs_of(orgs))

def test_listed_names_keeps_common_stocks_and_adds_aliases():
  assert '삼성전자우' not in NAMES and 'KODEX 200' not in NAMES and '엔에이치스팩30호' not in NAMES
  assert NAMES['삼전'] == '005930' and NAMES['하이닉스'] == '000660'

def test_longer_name_first_and_no_inner_match():
  assert codes('[특징주] SK하이닉스 신고가') == ['000660']           # 'SK'가 다시 걸리지 않는다
  assert codes('하이닉스 강세') == ['000660']                         # '이닉스'가 아니다
  assert codes('[특징주] 이닉스, 수주에 급등') == ['049080']

def test_short_name_needs_org_and_clean_tail():
  assert codes('대상 수상자 발표') == []                              # 기관 열에 없으면 버린다
  assert codes('대상, 실적 개선에 강세', '대상,한국거래소') == ['001680']
  assert codes('대상은 오늘 강세', '대상') == ['001680']             # 조사는 괜찮다
  assert codes('中 화신건자재 인수', '화신') == []                    # 더 긴 단어의 앞부분

def test_ascii_name_checks_tail():
  assert codes('KTX 증편', 'KT') == [] and codes('KT, 배당 확대', 'KT') == ['030200']   # 두 글자라 기관 열도 필요

def test_aliases_skip_short_name_rules():
  assert codes('[특징주] 삼전닉스 동반 강세') == ['005930', '000660']
  assert codes('SK 자사주 소각', 'SK') == ['034730']
