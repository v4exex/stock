# 악재 공시 고르기 (spec/06 "차트에 어떻게 그리나": 악재 공시 ✕ 마커). 공시 제목 규칙만 쓴다 (LLM 없음)
# 같은 사건을 다시 알리는 공시(정정 · 청약/발행 결과 · 추가/변경상장 · 종속회사)는 빼고 처음 결정 공시만 고른다
import re
from typing import NamedTuple

class Rule(NamedTuple):
  label: str     # 화면에 보일 짧은 이름
  pattern: str   # 공시 제목에서 찾을 정규식

RULES = (
  Rule('유상증자', r'유상증자\s*결정'),
  Rule('CB·BW·EB', r'(전환사채|신주인수권부사채|교환사채)권?\s*발행\s*결정'),
  Rule('감자', r'감자\s*결정'),
  Rule('계약 해지', r'공급\s*계약\s*해지'),
  Rule('관리종목', r'관리종목\s*지정'),
  Rule('불성실공시', r'불성실\s*공시\s*법인\s*지정'),
  Rule('조회공시 답변', r'(중요\s*정보\s*없음|풍문\s*또는\s*보도에\s*대한\s*해명\(미확정\))'),
  Rule('감사의견', r'감사의견\s*(거절|부적정|한정)'),
  Rule('상장폐지', r'상장\s*폐지|상장적격성'),
  Rule('회생절차', r'회생\s*절차'),
)
SKIP = re.compile(r'\(정정\)|종속회사|자회사|우선주|상장지수|신주인수권증권|ETN|ETF|우려|해외|WR|피보증|출자법인|사유\s*변경|종결|해소|청약\s*결과|발행\s*결과|추가\s*상장|변경\s*상장|기준\s*가격|자율공시|철회|해제')
COMPILED = tuple((rule.label, re.compile(rule.pattern)) for rule in RULES)

def bad_label(title: str) -> str | None:
  # 악재 공시면 짧은 이름, 아니면 None
  if SKIP.search(title):
    return None
  return next((label for label, pattern in COMPILED if pattern.search(title)), None)
