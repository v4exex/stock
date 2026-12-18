# 빅카인즈에서 받은 엑셀(.xlsx) 읽기. 표준 라이브러리(zipfile + xml)만 쓴다 (openpyxl 필요 없음)
# 첫 줄을 열 이름으로 보고, 줄마다 {열 이름: 값} dict를 돌려준다. 값은 모두 글자
import re
import zipfile
import xml.etree.ElementTree as ET

NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
SHEET = 'xl/worksheets/sheet1.xml'
STRINGS = 'xl/sharedStrings.xml'

def _text(node) -> str:
  return ''.join(t.text or '' for t in node.iter(f'{{{NS["m"]}}}t'))

def shared_strings(z: zipfile.ZipFile) -> list[str]:
  if STRINGS not in z.namelist():
    return []
  return [_text(si) for si in ET.fromstring(z.read(STRINGS)).findall('m:si', NS)]

def cell_value(cell, strings: list[str]) -> str:
  # t="s"는 공유 문자열 번호, t="inlineStr"는 셀 안의 글자, 그 밖은 <v> 값 그대로
  if cell.get('t') == 'inlineStr':
    return _text(cell)
  v = cell.find('m:v', NS)
  if v is None or v.text is None:
    return ''
  return strings[int(v.text)] if cell.get('t') == 's' else v.text

def column_of(ref: str) -> str:
  # 'AB12' → 'AB'
  return re.sub(r'\d', '', ref)

def sheet_rows(z: zipfile.ZipFile) -> list[dict[str, str]]:
  # 줄마다 {열 글자: 값}
  strings = shared_strings(z)
  data = ET.fromstring(z.read(SHEET)).find('m:sheetData', NS)
  return [{column_of(c.get('r')): cell_value(c, strings) for c in row.findall('m:c', NS)} for row in data.findall('m:row', NS)]

def read_xlsx(path) -> list[dict[str, str]]:
  # 첫 줄 = 열 이름. 빈 칸은 '' 로 채운다
  with zipfile.ZipFile(path) as z:
    rows = sheet_rows(z)
  if not rows:
    return []
  header = rows[0]
  return [{name: row.get(col, '') for col, name in header.items()} for row in rows[1:]]
