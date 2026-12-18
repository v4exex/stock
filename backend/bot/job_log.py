# 봇 · 서버 작업 실행 기록 (job_runs, spec/03-작업기록.md). 작업 로그 화면의 성공 · 실패 표시에 쓴다
# 봇 작업: recorded(job, check)로 감싸면 실행할 때마다 한 줄을 남긴다. 결과 글이 ⚠️ · ❌로 시작하거나 예외가 나면 실패
# 서버 스크립트(수집 · 백업): python -m bot.job_log <작업> <ok|fail> "<요약>" (server/notify.sh의 record_job)
# 기록이 실패해도 작업 자체는 그대로 진행한다 (기록은 보조다)
import sys
from datetime import datetime
from typing import Callable, TypeVar

from kis.market_hours import now_kst

# 작업 이름 → 화면에 보일 이름. 서버 스크립트와 봇이 같은 이름을 쓴다
JOBS = {
  'backup': 'DB 백업',
  'morning_candidates': '아침 후보 알림',
  'expiry': '보유 만기 알림',
  'live_candidates': '장중 후보 알림',
  'fill_check': '1차 체결 확인',
  'second_orders': '2차 예약 · 예약 취소',
  'collect': '데이터 수집',
  'auto_cancel': '체결 알림 · 자동 취소',
  'bigkinds_fetch': '빅카인즈 받기',
  'bigkinds': '빅카인즈 넣기',
}
FAIL_MARKS = ('⚠️', '❌')
SUMMARY_LIMIT = 300

T = TypeVar('T')
Save = Callable[[dict], None]

def is_failure(text: str | None) -> bool:
  return bool(text) and text.lstrip().startswith(FAIL_MARKS)

def summary_of(text: str | None) -> str | None:
  # 결과 글의 첫 줄만 (텔레그램 글 전체는 길다)
  if not text:
    return None
  return text.strip().splitlines()[0][:SUMMARY_LIMIT]

def run_row(job: str, started: datetime, finished: datetime, ok: bool, summary: str | None) -> dict:
  if job not in JOBS:
    raise ValueError(f'모르는 작업 이름입니다: {job} (bot/job_log.py의 JOBS에 추가하세요)')
  return {'job': job, 'started_at': started, 'finished_at': finished, 'ok': ok, 'summary': summary}

def safe_save(save: Save, row: dict) -> None:
  try:
    save(row)
  except Exception as error:
    print(f'작업 기록 저장 실패 ({row["job"]}): {error}', flush=True)

def describe_text(result: object) -> tuple[bool, str | None]:
  # 기본 요약: 결과가 글이면 ⚠️ · ❌로 시작하는지와 첫 줄. 글이 아니면(없음 등) 성공 · 요약 없음
  text = result if isinstance(result, str) else None
  return not is_failure(text), summary_of(text)

def recorded(job: str, fn: Callable[..., T], save: Save | None = None, now: Callable[[], datetime] = now_kst,
             only_when: Callable[[T], bool] | None = None,
             describe: Callable[[T], tuple[bool, str | None]] = describe_text) -> Callable[..., T]:
  # fn을 실행하고 한 줄 남긴다. only_when이 있으면 그 조건(예: 알릴 글이 있을 때)일 때만 남긴다. 예외는 남긴 뒤 그대로 다시 던진다
  # describe: 결과 → (성공 여부, 한 줄 요약). 글이 아닌 결과(후보 알림 등)는 따로 넘긴다
  save = save or save_run
  def wrapped(*args, **kwargs) -> T:
    started = now()
    try:
      result = fn(*args, **kwargs)
    except Exception as error:
      safe_save(save, run_row(job, started, now(), False, f'오류: {error}'[:SUMMARY_LIMIT]))
      raise
    if only_when is None or only_when(result):
      ok, summary = describe(result)
      safe_save(save, run_row(job, started, now(), ok, summary[:SUMMARY_LIMIT] if summary else None))
    return result
  return wrapped

def save_run(row: dict) -> None:
  # 실제 저장 (테스트에서는 save를 바꿔 끼운다)
  from sqlalchemy.orm import Session
  from database import engine
  from models import JobRun
  with Session(engine) as db, db.begin():
    db.add(JobRun(**row))

if __name__ == '__main__':
  # 서버 스크립트용: python -m bot.job_log collect ok "12-17 수집 끝 — 실패: 없음"
  if len(sys.argv) < 3 or sys.argv[2] not in ('ok', 'fail'):
    raise SystemExit('사용: python -m bot.job_log <작업> <ok|fail> "<요약>"')
  job, ok, summary = sys.argv[1], sys.argv[2] == 'ok', ' '.join(sys.argv[3:]).strip() or None
  at = now_kst()
  save_run(run_row(job, at, at, ok, summary))
