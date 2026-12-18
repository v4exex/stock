# 웹 알림 API (spec/01 "/alerts"): 최근 알림 (최신이 먼저). admin만 (계좌 · 매매가 들어 있다, spec/04-로그인.md)
# 안 읽은 개수는 브라우저가 마지막으로 본 id보다 큰 것을 센다 (admin 한 명이라 서버에 읽음을 저장하지 않는다)
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from deps import admin_only, get_db
from kis.market_hours import KST
from models import Alert

router = APIRouter(prefix='/api/alerts', tags=['alerts'], dependencies=[Depends(admin_only)])

MAX_LIMIT = 200

def to_dict(alert: Alert) -> dict:
  return {'id': alert.id, 'created_at': alert.created_at.astimezone(KST).isoformat(timespec='seconds'),
          'kind': alert.kind, 'text': alert.text, 'link': alert.link}

def load_alerts(db: Session, limit: int) -> list[dict]:
  return [to_dict(a) for a in db.scalars(select(Alert).order_by(Alert.id.desc()).limit(limit))]

@router.get('')
def alerts(limit: int = 100, db: Session = Depends(get_db)) -> list[dict]:
  return load_alerts(db, max(1, min(limit, MAX_LIMIT)))
