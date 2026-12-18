# 엑셀 읽기: 공유 문자열 · 셀 안 글자 · 빈 칸 (작은 xlsx를 직접 만들어 확인)
import zipfile

from bigkinds.excel import read_xlsx

SHARED = ('<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
          '<si><t>뉴스 식별자</t></si><si><t>제목</t></si><si><t>URL</t></si><si><t>[특징주] 한샘</t></si></sst>')
SHEET = ('<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
         '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c><c r="C1" t="s"><v>2</v></c></row>'
         '<row r="2"><c r="A2" t="inlineStr"><is><t>02100851.2026</t></is></c><c r="B2" t="s"><v>3</v></c></row>'
         '</sheetData></worksheet>')

def test_read_xlsx(tmp_path):
  path = tmp_path / 'sample.xlsx'
  with zipfile.ZipFile(path, 'w') as z:
    z.writestr('xl/sharedStrings.xml', SHARED)
    z.writestr('xl/worksheets/sheet1.xml', SHEET)
  assert read_xlsx(path) == [{'뉴스 식별자': '02100851.2026', '제목': '[특징주] 한샘', 'URL': ''}]
