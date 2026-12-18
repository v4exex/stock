# 빅카인즈 주간 수집기 단위 테스트 (crawl 그룹 · 실제 브라우저 없이 동작 검증)
from datetime import date
from pathlib import Path
import zipfile

import pytest

from collect import bigkinds as importer
from collect.bigkinds_weekly import (
  INBOX,
  BigkindsError,
  commit_download,
  date_window,
  excel_filename,
  load_config,
  run,
  sanitize_error,
)

SHARED = ('<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
          '<si><t>뉴스 식별자</t></si><si><t>제목</t></si><si><t>[특징주] 삼성전자</t></si></sst>')
SHEET_WITH_ROW = ('<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
                  '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>'
                  '<row r="2"><c r="A2" t="inlineStr"><is><t>02100851.2026</t></is></c><c r="B2" t="s"><v>2</v></c></row>'
                  '</sheetData></worksheet>')
SHEET_HEADER_ONLY = ('<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
                     '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>'
                     '</sheetData></worksheet>')

def write_sample_xlsx(dest: Path, sheet: str = SHEET_WITH_ROW) -> None:
  with zipfile.ZipFile(dest, 'w') as z:
    z.writestr('xl/sharedStrings.xml', SHARED)
    z.writestr('xl/worksheets/sheet1.xml', sheet)

def test_inbox_matches_importer():
  assert INBOX == importer.INBOX

def test_date_window_and_filename():
  start, end = date_window(date(2026, 12, 18))
  assert (start, end) == (date(2026, 12, 9), date(2026, 12, 18))
  assert excel_filename('특징주', start, end) == '[특징주]20261209~20261218.xlsx'

def test_load_config_prefers_auth_file_over_backend_env(tmp_path):
  env_file = tmp_path / '.env'
  auth_file = tmp_path / '.env.bigkinds'
  env_file.write_text('BIGKINDS_ID=old@ex.com\nBIGKINDS_PW=oldpw\n', encoding='utf-8')
  auth_file.write_text('BIGKINDS_ID="new@ex.com"\nBIGKINDS_PW="pw123"\n', encoding='utf-8')

  cfg = load_config(environ={}, auth_file=auth_file, env_file=env_file)
  assert (cfg.user_id, cfg.user_pw) == ('new@ex.com', 'pw123')

def test_commit_download_moves_only_verified_xlsx(tmp_path):
  inbox = tmp_path / 'inbox'
  seen_targets = []

  def saver(dest: Path) -> None:
    seen_targets.append(dest.name)
    assert list(inbox.glob('*.xlsx')) == []   # 받는 중에는 inbox에 .xlsx가 보이지 않아야 한다
    write_sample_xlsx(dest)

  final_path, rows = commit_download(saver, inbox, '[특징주]20261209~20261218.xlsx')
  assert seen_targets == ['.[특징주]20261209~20261218.xlsx.part']
  assert final_path == inbox / '[특징주]20261209~20261218.xlsx'
  assert final_path.is_file() and final_path.stat().st_size > 0 and rows == 1
  assert list(inbox.glob('*.part')) == []

@pytest.mark.parametrize('bad_writer', [
  lambda p: None,
  lambda p: p.write_bytes(b''),
  lambda p: p.write_text('<html>error</html>', encoding='utf-8'),
  lambda p: write_sample_xlsx(p, sheet=SHEET_HEADER_ONLY),
])
def test_commit_download_cleans_up_invalid_files(tmp_path, bad_writer):
  inbox = tmp_path / 'inbox'
  with pytest.raises(BigkindsError):
    commit_download(bad_writer, inbox, '[특징주]20261209~20261218.xlsx')
  assert list(inbox.iterdir()) == []

def test_sanitize_error_masks_id_password_and_cookies():
  err = BigkindsError(
    '실패 user=u@ex.com pw=MY_PW url=https://www.bigkinds.or.kr/a.js;Bigkinds=ABC123.tomcat1?x=1 JSESSIONID=XYZ999 Cookie: sid=777'
  )
  cleaned = sanitize_error(err, secrets=('u@ex.com', 'MY_PW'))
  for secret in ('u@ex.com', 'MY_PW', 'ABC123', 'XYZ999', 'sid=777'):
    assert secret not in cleaned

def test_run_headless_default_headed_flag_and_output_format(tmp_path, capsys):
  auth_file = tmp_path / '.env.bigkinds'
  auth_file.write_text('BIGKINDS_ID=u@ex.com\nBIGKINDS_PW=secret_pw\n', encoding='utf-8')
  inbox = tmp_path / 'inbox'
  modes = []

  def fake_fetcher(cfg, keyword, start, end, inbox, headless):
    modes.append(headless)
    path, rows = commit_download(write_sample_xlsx, inbox, excel_filename(keyword, start, end))
    return path, 120, rows

  assert run(['--env-file', str(auth_file)], environ={}, env_file=tmp_path / 'none',
             inbox=inbox, today_fn=lambda: date(2026, 12, 18), fetcher=fake_fetcher) == 0
  out = capsys.readouterr().out
  assert '완료: [특징주]20261209~20261218.xlsx · 1건' in out
  assert run(['--headed', '--env-file', str(auth_file)], environ={}, env_file=tmp_path / 'none',
             inbox=inbox, today_fn=lambda: date(2026, 12, 18), fetcher=fake_fetcher) == 0
  assert modes == [True, False]

def test_run_prints_sanitized_failure_to_stderr(tmp_path, capsys):
  auth_file = tmp_path / '.env.bigkinds'
  auth_file.write_text('BIGKINDS_ID=u@ex.com\nBIGKINDS_PW=MY_SECRET_PW\n', encoding='utf-8')

  def failing_fetcher(*args, **kwargs):
    raise BigkindsError('로그인 실패 (u@ex.com / MY_SECRET_PW / ;Bigkinds=SESS_COOKIE.tomcat3)')

  code = run(['--env-file', str(auth_file)], environ={}, env_file=tmp_path / 'none',
             inbox=tmp_path / 'inbox', fetcher=failing_fetcher)
  err = capsys.readouterr().err
  assert code == 1
  assert err.startswith('실패: ')
  for secret in ('u@ex.com', 'MY_SECRET_PW', 'SESS_COOKIE'):
    assert secret not in err
