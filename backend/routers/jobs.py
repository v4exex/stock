# 작업 기록 API (spec/03-작업기록.md): 하루치 job_runs. admin만 (guest에게 작업 로그를 숨긴다, spec/04-로그인.md)
from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from bot.job_log import JOBS
from deps import admin_only, get_db
from kis.market_hours import KST, now_kst
from models import JobRun

router = APIRouter(prefix='/api/jobs', tags=['jobs'], dependencies=[Depends(admin_only)])

def day_bounds(day: date) -> tuple[datetime, datetime]:
  # 한국 시간으로 그날 0시부터 다음 날 0시 전까지
  start = datetime.combine(day, time(0), tzinfo=KST)
  return start, start + timedelta(days=1)

def to_dict(run: JobRun) -> dict:
  return {
    'job': run.job,
    'started_at': run.started_at.astimezone(KST).isoformat(timespec='seconds'),
    'finished_at': run.finished_at.astimezone(KST).isoformat(timespec='seconds'),
    'ok': run.ok,
    'summary': run.summary,
  }

def load_runs(db: Session, day: date) -> list[dict]:
  start, end = day_bounds(day)
  query = select(JobRun).where(JobRun.started_at >= start, JobRun.started_at < end).order_by(JobRun.started_at)
  return [to_dict(r) for r in db.scalars(query)]

def parse_day(text: str | None) -> date:
  if not text:
    return now_kst().date()
  try:
    return date.fromisoformat(text)
  except ValueError:
    raise HTTPException(status_code=400, detail=f'날짜는 YYYY-MM-DD 모양이어야 합니다: {text}')

@router.get('')
def runs_of_day(date: str | None = None, db: Session = Depends(get_db)) -> dict:
  # date를 안 주면 오늘(한국 시간)
  day = parse_day(date)
  return {'date': day.isoformat(), 'jobs': JOBS, 'runs': load_runs(db, day)}
