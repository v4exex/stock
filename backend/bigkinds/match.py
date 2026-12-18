# 기사 제목에서 국내 종목 찾기 (spec/06 "빅카인즈 임포터"). 순수 함수
# - 긴 이름부터 맞추고, 맞춘 자리만 지워서 짧은 이름이 그 안에서 다시 걸리지 않게 한다 ('SK하이닉스' 뒤에 'SK'가 걸리지 않게)
# - 이름 바로 앞이 한글 · 영문 · 숫자면 더 긴 단어의 일부로 본다('하이닉스' 안의 '이닉스'). 조사는 뒤에 붙으니 앞만 본다
#   영문 · 숫자로 끝나는 이름은 뒤 글자도 본다('KT' ≠ 'KTX')
# - 두 글자 이하 이름(대상 · 남성 · 동양 · 전방 …)은 일반 단어와 겹치므로 빅카인즈 '기관' 열에도 그 이름이 있고,
#   바로 뒤가 한글이 아니거나 조사일 때만 인정한다('中 화신건자재'의 '화신'은 버린다)
import re

MASK = '\x00'
SHORT_NAME = 2   # 이 길이 이하는 기관 열 확인이 필요하다
WORD = '가-힣A-Za-z0-9'
PARTICLES = '은는이가의도와과를을로에만도'   # 짧은 이름 바로 뒤에 와도 되는 조사 첫 글자
# 기사에서 쓰는 이름 → 한투 마스터의 정식 종목명 (빠지는 게 보이면 여기에 더한다)
ALIASES = {
  '하이닉스': 'SK하이닉스', 'SK하닉': 'SK하이닉스', '하닉': 'SK하이닉스', '닉스': 'SK하이닉스',
  '삼전': '삼성전자', '삼성SDS': '삼성에스디에스', '네이버': 'NAVER', '엔씨소프트': 'NC', 'LG엔솔': 'LG에너지솔루션',
}

def listed_names(stocks: list[dict]) -> dict[str, str]:
  # 한투 마스터 파일 종목(kis.universe.parse_master) → {종목명: 종목코드}. 보통주만(ST, 코드 끝 0), 스팩 제외
  names = {s['name']: s['code'] for s in stocks if s['group'] == 'ST' and s['code'].endswith('0') and '스팩' not in s['name']}
  return {**names, **{alias: names[full] for alias, full in ALIASES.items() if full in names}}

def by_length(names: dict[str, str], aliases=ALIASES) -> list[tuple[str, str, re.Pattern, bool]]:
  # 긴 이름 먼저. 이름마다 '앞(필요하면 뒤)이 단어 글자가 아닌 자리'를 찾는 정규식을 미리 만든다
  # 줄임말은 일부러 넣은 이름이라 짧아도 기관 확인 · 뒤 글자 규칙 없이 인정한다('삼전닉스'의 '삼전')
  def pattern(name: str) -> re.Pattern:
    if name in aliases:
      return re.compile(f'(?<![{WORD}]){re.escape(name)}')
    if re.search(r'[A-Za-z0-9]$', name):
      tail = '(?![A-Za-z0-9])'
    elif len(name) <= SHORT_NAME:
      tail = f'(?![가-힣])|(?=[{PARTICLES}])'
      return re.compile(f'(?<![{WORD}]){re.escape(name)}(?:{tail})')
    else:
      tail = ''
    return re.compile(f'(?<![{WORD}]){re.escape(name)}{tail}')
  return [(name, code, pattern(name), name in aliases) for name, code in sorted(names.items(), key=lambda kv: -len(kv[0]))]

def orgs_of(text: str) -> set[str]:
  # 기관 열 '한국거래소,한샘,KB증권' → {'한국거래소', '한샘', 'KB증권'}
  return {o.strip() for o in (text or '').split(',') if o.strip()}

def scan(rest: str, ordered: list[tuple[str, str, re.Pattern, bool]], orgs: set[str]) -> tuple[str, list[str]]:
  # 한 번 훑기: 맞은 자리를 지운 글자와 인정한 종목코드
  found = []
  for name, code, pat, alias in ordered:
    if name not in rest:
      continue   # 정규식은 이름이 들어 있을 때만 돌린다 (빠르게)
    if not pat.search(rest):
      continue   # 단어 안에 들어 있는 경우: 지우지 않는다 (같은 길이의 다른 이름이 그 자리를 쓸 수 있다)
    rest = pat.sub(MASK, rest)
    if alias or len(name) > SHORT_NAME or name in orgs:
      found.append(code)
  return rest, found

def find_codes(title: str, ordered: list[tuple[str, str, re.Pattern, bool]], orgs: set[str] = frozenset()) -> list[str]:
  # 제목에 나온 종목코드(긴 이름순, 중복 없음). 지운 자리 때문에 새로 맞는 이름이 생기면 한 번 더 훑는다('삼전닉스': '삼전'을 지우면 '닉스'가 맞는다)
  rest, found = title, []
  for _ in range(3):
    rest, more = scan(rest, ordered, orgs)
    if not more:
      break
    found += [c for c in dict.fromkeys(more) if c not in found]
  return found
