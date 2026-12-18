# 빅카인즈(bigkinds.or.kr)에서 최근 9일치 '특징주' 뉴스 엑셀을 받아 inbox/에 넣는다
# 실행(호스트): uv run --group crawl python -m collect.bigkinds_weekly [--headed]
# 서버 cron에서는 server/weekly_bigkinds_fetch.sh가 부르며, 텔레그램 알림과 작업 로그(bigkinds_fetch)는 그 셸 스크립트가 담당한다
# 도커 이미지에는 playwright를 넣지 않으므로(crawl 그룹), 테스트가 깨지지 않게 playwright는 함수 안에서만 불러온다
import argparse
from datetime import date, datetime, timedelta
import os
from pathlib import Path
import re
import sys
from typing import Callable, Mapping, NamedTuple
import zipfile
from zoneinfo import ZoneInfo

from bigkinds.excel import read_xlsx

BACKEND_DIR = Path(__file__).resolve().parent.parent
INBOX = BACKEND_DIR / 'data' / 'bigkinds' / 'inbox'   # collect.bigkinds · server/weekly_bigkinds.sh와 같은 경로
DEFAULT_AUTH_FILE = BACKEND_DIR / '.env.bigkinds'     # 서버 호스트 전용(chmod 600, 컨테이너로 넘어가지 않음)
DEFAULT_ENV_FILE = BACKEND_DIR / '.env'               # 로컬 개발 시 계정 fallback 용도

HOME_URL = 'https://www.bigkinds.or.kr/'
SEARCH_URL = 'https://www.bigkinds.or.kr/v2/news/index.do'
KEYWORD = '특징주'
LOOKBACK_DAYS = 9
KST = ZoneInfo('Asia/Seoul')

COOKIE_PATTERN = re.compile(r'(?i)(;?\b(?:bigkinds|jsessionid|cookie|set-cookie)\s*[=:]\s*)[^\s;&\'"]+')
EMAIL_PATTERN = re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+')

class BigkindsError(RuntimeError):
  pass

class CollectorConfig(NamedTuple):
  user_id: str
  user_pw: str

def today_kst() -> date:
  return datetime.now(KST).date()

def date_window(today: date, days: int = LOOKBACK_DAYS) -> tuple[date, date]:
  if days < 0:
    raise ValueError('기간(days)은 0 이상이어야 합니다')
  return today - timedelta(days=days), today

def excel_filename(keyword: str, start: date, end: date) -> str:
  return f'[{keyword}]{start:%Y%m%d}~{end:%Y%m%d}.xlsx'

def parse_env_file(path: Path) -> dict[str, str]:
  if not path.is_file():
    return {}
  values: dict[str, str] = {}
  for raw in path.read_text(encoding='utf-8').splitlines():
    line = raw.strip()
    if not line or line.startswith('#') or '=' not in line:
      continue
    key, val = line.split('=', 1)
    key, val = key.strip(), val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
      val = val[1:-1]
    if key and val:
      values[key] = val
  return values

def merged_env(environ: Mapping[str, str] = os.environ,
               auth_file: Path = DEFAULT_AUTH_FILE,
               env_file: Path = DEFAULT_ENV_FILE) -> dict[str, str]:
  # 우선순위: OS 환경변수 > 별도 계정 파일(.env.bigkinds) > backend/.env
  merged = parse_env_file(env_file)
  merged.update(parse_env_file(auth_file))
  for key in ('BIGKINDS_ID', 'BIGKINDS_PW'):
    val = (environ.get(key) or '').strip()
    if val:
      merged[key] = val
  return merged

def load_config(environ: Mapping[str, str] = os.environ,
                auth_file: Path = DEFAULT_AUTH_FILE,
                env_file: Path = DEFAULT_ENV_FILE) -> CollectorConfig:
  env = merged_env(environ=environ, auth_file=auth_file, env_file=env_file)
  user_id = (env.get('BIGKINDS_ID') or '').strip()
  user_pw = (env.get('BIGKINDS_PW') or '').strip()
  if not user_id or not user_pw:
    raise BigkindsError('BIGKINDS_ID 또는 BIGKINDS_PW 설정이 없습니다')
  return CollectorConfig(user_id=user_id, user_pw=user_pw)

def sanitize_error(error: BaseException, secrets: tuple[str | None, ...] = ()) -> str:
  # 로그 · 알림 · 작업 로그 요약에 아이디 · 비밀번호 · 세션 쿠키가 남지 않게 지운다
  text = ' '.join(str(error).split()) or type(error).__name__
  for secret in secrets:
    if secret:
      text = text.replace(secret, '***')
  text = COOKIE_PATTERN.sub(r'\1***', text)
  text = EMAIL_PATTERN.sub('***', text)
  return text[:240]

def verify_xlsx(path: Path) -> int:
  if not path.is_file():
    raise BigkindsError(f'다운로드된 파일이 없습니다: {path.name}')
  if path.stat().st_size <= 0:
    raise BigkindsError(f'다운로드된 파일 크기가 0입니다: {path.name}')
  if not zipfile.is_zipfile(path):
    raise BigkindsError(f'유효한 엑셀(.xlsx) 파일이 아닙니다: {path.name}')
  rows = read_xlsx(path)
  if not rows:
    raise BigkindsError(f'엑셀 파일에 기사 행이 없습니다: {path.name}')
  return len(rows)

def commit_download(save_to: Callable[[Path], None], inbox: Path, filename: str) -> tuple[Path, int]:
  # 임포터가 미완성 파일을 읽지 않도록 임시 파일(.part)로 다 받은 뒤 검증하고 .xlsx로 바꾼다
  inbox.mkdir(parents=True, exist_ok=True)
  tmp_path = inbox / f'.{filename}.part'
  final_path = inbox / filename
  tmp_path.unlink(missing_ok=True)
  try:
    save_to(tmp_path)
    row_count = verify_xlsx(tmp_path)
    tmp_path.replace(final_path)
  except Exception:
    tmp_path.unlink(missing_ok=True)
    raise
  if not final_path.is_file() or final_path.stat().st_size <= 0:
    raise BigkindsError(f'최종 파일 저장 검증 실패: {final_path.name}')
  return final_path, row_count

def _close_popups(page) -> None:
  selectors = (
    '.popup-container button[data-type="close"]',
    '.popup-container .btn-cls',
    '#info-agree-modal.in .modal-close',
    '#info-agree-modal.show .modal-close',
    '.modal.in:not(#login-modal) .modal-close',
    '.modal.show:not(#login-modal) .modal-close',
  )
  for sel in selectors:
    loc = page.locator(sel)
    for i in range(loc.count()):
      btn = loc.nth(i)
      if btn.is_visible():
        try:
          btn.click(timeout=2_000)
        except Exception:
          pass

def _login(page, user_id: str, user_pw: str) -> None:
  page.goto(HOME_URL, wait_until='domcontentloaded', timeout=30_000)
  page.locator('#login-modal').wait_for(state='attached', timeout=15_000)
  page.wait_for_function('() => Boolean(window.authManager && window.$)', timeout=15_000)
  _close_popups(page)

  membership = page.locator('li.topMembership > a').first
  if membership.is_visible():
    membership.hover(timeout=3_000)
    login_link = page.locator('a[data-target="#login-modal"]').first
    if login_link.is_visible():
      login_link.click(timeout=3_000)

  if not page.locator('#login-user-id').is_visible():
    page.evaluate("() => window.$('#login-modal').modal('show')")

  id_input = page.locator('#login-user-id')
  pw_input = page.locator('#login-user-password')
  id_input.wait_for(state='visible', timeout=10_000)
  id_input.fill(user_id)
  pw_input.fill(user_pw)
  page.locator('#login-btn').click(timeout=10_000)

  state = page.wait_for_function(
    """() => {
      if (window.authManager && window.authManager.account) return 'ok';
      const err = document.querySelector('#login-error-msg');
      if (err && err.offsetParent !== null && err.innerText.trim()) return 'err:' + err.innerText.trim();
      return '';
    }""",
    timeout=20_000,
  ).json_value()
  if isinstance(state, str) and state.startswith('err:'):
    raise BigkindsError(f'로그인 실패 ({state[4:]})')
  if state != 'ok':
    raise BigkindsError('로그인 실패 (계정 세션을 확인할 수 없습니다)')
  _close_popups(page)

def _open_news_search(page) -> None:
  gnb = page.locator('a', has_text='뉴스분석').first
  if gnb.is_visible():
    try:
      gnb.hover(timeout=3_000)
      menu = page.locator('a[href="/v2/news/index.do"]:visible').first
      if menu.count() > 0 and menu.is_visible():
        menu.click(timeout=10_000)
      else:
        page.goto(SEARCH_URL, wait_until='domcontentloaded', timeout=30_000)
    except Exception:
      page.goto(SEARCH_URL, wait_until='domcontentloaded', timeout=30_000)
  else:
    page.goto(SEARCH_URL, wait_until='domcontentloaded', timeout=30_000)

  page.locator('#total-search-key').wait_for(state='visible', timeout=20_000)
  page.wait_for_function('() => Boolean(window.authManager && window.authManager.account)', timeout=10_000)
  _close_popups(page)

def _search_news(page, keyword: str, start: date, end: date) -> int:
  # 언론사 · 통합분류는 기본값(전체) 그대로 두고 기간과 검색어만 넣는다
  page.locator('a.tab-btn.search-tab_group', has_text='기간').first.click(timeout=10_000)
  page.locator('#search-begin-date').wait_for(state='visible', timeout=10_000)
  page.locator('#search-end-date').wait_for(state='visible', timeout=10_000)

  start_s, end_s = start.isoformat(), end.isoformat()
  page.evaluate(
    """([beginDate, endDate]) => {
      for (const [sel, val] of [['#search-begin-date', beginDate], ['#search-end-date', endDate]]) {
        const el = document.querySelector(sel);
        if (!el) throw new Error('날짜 입력칸을 찾을 수 없습니다: ' + sel);
        el.value = val;
        el.dispatchEvent(new Event('input', {bubbles: true}));
        el.dispatchEvent(new Event('change', {bubbles: true}));
      }
      if (window.$ && window.$('#ui-datepicker-div').length) window.$('#ui-datepicker-div').hide();
      const cnt = document.querySelector('.total-news-cnt');
      if (cnt) cnt.innerText = '';
    }""",
    [start_s, end_s],
  )

  page.locator('#total-search-key').fill(keyword)
  with page.expect_response(
    lambda res: '/api/news/search.do' in res.url and res.request.method == 'POST',
    timeout=30_000,
  ) as resp_info:
    page.locator('button.btn-search.news-search-btn').first.click(timeout=10_000)

  resp = resp_info.value
  if not resp.ok:
    raise BigkindsError(f'뉴스 검색 API 응답 오류 ({resp.status})')
  data = resp.json()
  count = int(data.get('totalCount') or 0)
  if count <= 0:
    raise BigkindsError(f'검색 결과가 0건입니다 ({keyword}, {start_s}~{end_s})')

  # 화면의 건수(.total-news-cnt)까지 반영된 뒤 STEP 03 다운로드를 눌러야 checkDownloadFlag가 통과한다
  page.wait_for_function(
    """() => {
      const el = document.querySelector('.total-news-cnt');
      if (!el) return false;
      const n = Number(el.innerText.replace(/,/g, '').trim());
      return Number.isFinite(n) && n > 0;
    }""",
    timeout=15_000,
  )
  return count

def _download_excel(page, inbox: Path, filename: str, alerts: list[str]) -> tuple[Path, int]:
  preview_tab = page.locator('#analytics-preview-tab')
  if not preview_tab.is_visible():
    page.locator('#collapse-step-3').click(timeout=10_000)
    preview_tab.wait_for(state='visible', timeout=15_000)
  preview_tab.click(timeout=10_000)

  dl_btn = page.locator('#analytics-data-download button.news-download-btn').first
  dl_btn.wait_for(state='visible', timeout=10_000)
  alerts.clear()

  try:
    with page.expect_download(timeout=120_000) as dl_info:
      dl_btn.click(timeout=10_000)
  except Exception as exc:
    if alerts:
      raise BigkindsError(f'엑셀 다운로드 실패 ({alerts[-1]})') from exc
    raise BigkindsError(f'엑셀 다운로드 대기 실패 ({exc})') from exc

  download = dl_info.value
  failure = download.failure()
  if failure:
    raise BigkindsError(f'엑셀 다운로드 실패 ({failure})')
  return commit_download(download.save_as, inbox, filename)

def fetch_with_playwright(cfg: CollectorConfig, keyword: str, start: date, end: date,
                          inbox: Path = INBOX, headless: bool = True) -> tuple[Path, int, int]:
  from playwright.sync_api import TimeoutError as PlaywrightTimeoutError, sync_playwright

  filename = excel_filename(keyword, start, end)
  alerts: list[str] = []
  step = '브라우저 시작'

  def on_dialog(dialog) -> None:
    if dialog.type == 'alert':
      alerts.append(dialog.message)
    dialog.accept()

  try:
    with sync_playwright() as p:
      browser = p.chromium.launch(headless=headless)
      try:
        context = browser.new_context(viewport={'width': 1440, 'height': 900}, accept_downloads=True)
        page = context.new_page()
        page.on('dialog', on_dialog)

        step = '로그인'
        _login(page, cfg.user_id, cfg.user_pw)

        step = '뉴스검색·분석 이동'
        _open_news_search(page)

        step = '뉴스 검색'
        total_count = _search_news(page, keyword, start, end)

        step = '엑셀 다운로드'
        saved_path, row_count = _download_excel(page, inbox, filename, alerts)
        return saved_path, total_count, row_count
      finally:
        browser.close()
  except BigkindsError:
    raise
  except PlaywrightTimeoutError as exc:
    if alerts:
      raise BigkindsError(f'{step} 실패 ({alerts[-1]})') from exc
    raise BigkindsError(f'{step} 타임아웃 ({exc})') from exc
  except Exception as exc:
    raise BigkindsError(f'{step} 오류 ({exc})') from exc

def build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description='빅카인즈 주간 특징주 엑셀 자동 수집기')
  parser.add_argument('--headed', action='store_true', help='디버깅용 브라우저 화면 표시 (기본값: headless)')
  parser.add_argument('--days', type=int, default=LOOKBACK_DAYS, help=f'조회 기간 일수 (기본값: 최근 {LOOKBACK_DAYS}일)')
  parser.add_argument('--env-file', type=Path, default=DEFAULT_AUTH_FILE,
                      help='빅카인즈 계정 파일 경로 (기본값: backend/.env.bigkinds)')
  return parser

def run(argv: list[str] | None = None,
        environ: Mapping[str, str] = os.environ,
        env_file: Path = DEFAULT_ENV_FILE,
        inbox: Path = INBOX,
        today_fn: Callable[[], date] = today_kst,
        fetcher: Callable[..., tuple[Path, int, int]] = fetch_with_playwright) -> int:
  args = build_parser().parse_args(argv)
  raw_env = merged_env(environ=environ, auth_file=args.env_file, env_file=env_file)
  secrets: tuple[str | None, ...] = (raw_env.get('BIGKINDS_ID'), raw_env.get('BIGKINDS_PW'))

  try:
    cfg = load_config(environ=environ, auth_file=args.env_file, env_file=env_file)
    start, end = date_window(today_fn(), days=args.days)
    saved_path, total_count, row_count = fetcher(
      cfg, KEYWORD, start, end, inbox=inbox, headless=not args.headed,
    )
    # server/weekly_bigkinds_fetch.sh가 '^완료: ' 뒤의 '<파일명> · <기사 건수>'를 읽어 작업 로그에 남긴다
    print(f'완료: {saved_path.name} · {row_count:,}건 (검색 {total_count:,}건)')
    return 0
  except Exception as exc:
    reason = sanitize_error(exc, secrets=secrets)
    print(f'실패: {reason}', file=sys.stderr)
    return 1

if __name__ == '__main__':
  sys.exit(run())
