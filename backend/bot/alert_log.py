# 웹 알림(alerts) 남기기 (spec/01 "/alerts"). 텔레그램으로 보낸 글 중 행동이 필요하거나 문제가 생긴 것만 같은 글로 남긴다
# 봇: 자동으로 보내는 알림(후보 요약 · 체결 · 2차 예약 · 자동 취소 · 만기)을 보낼 때 with_alert로 감싼다. /now처럼 사용자가 누른 응답은 남기지 않는다
# 서버 스크립트: python -m bot.notify가 실패 · 경고(⚠️ · ❌로 시작하는 글)만 남긴다
# 남기기가 실패해도 알림 자체는 그대로 보낸다 (남기기는 보조다)
import asyncio
import re
from datetime import datetime
from typing import Awaitable, Callable

from bot.job_log import is_failure
from kis.market_hours import now_kst

KINDS = ('candidates', 'trade', 'expiry', 'failure')
CODE = re.compile(r'\((\d{6})\)')   # 알림 글의 종목 표기 "삼성전자 (005930)"
DEFAULT_LINK = {'candidates': '/', 'failure': '/jobs'}

Save = Callable[[dict], None]

def link_for(kind: str, text: str) -> str | None:
  # 눌렀을 때 갈 화면: 실패는 작업 로그, 종목이 하나뿐이면 그 종목 차트, 후보 요약은 대시보드, 그 밖은 없음
  if kind == 'failure':
    return DEFAULT_LINK['failure']
  codes = set(CODE.findall(text))
  return f'/chart/{codes.pop()}' if len(codes) == 1 else DEFAULT_LINK.get(kind)

def alert_row(kind: str, text: str, at: datetime) -> dict:
  # ⚠️ · ❌로 시작하는 글은 어디서 왔든 실패로 남긴다
  kind = 'failure' if is_failure(text) else kind
  if kind not in KINDS:
    raise ValueError(f'모르는 알림 종류입니다: {kind}')
  return {'created_at': at, 'kind': kind, 'text': text, 'link': link_for(kind, text)}

def save_alert(row: dict) -> None:
  from sqlalchemy.dialects.postgresql import insert
  from sqlalchemy.orm import Session
  from database import engine
  from models import Alert
  with Session(engine) as db, db.begin():
    db.execute(insert(Alert).values(row))

def record_alert(kind: str, text: str, save: Save = save_alert, now: Callable[[], datetime] = now_kst) -> None:
  try:
    save(alert_row(kind, text, now()))
  except Exception as error:
    print(f'웹 알림 남기기 실패 ({kind}): {error}', flush=True)

def with_alert(send: Callable[[str], Awaitable], kind: str, save: Save = save_alert) -> Callable[[str], Awaitable]:
  # 텔레그램으로 글을 보낸 뒤 같은 글을 웹 알림으로 남기는 send
  async def sending(text: str):
    result = await send(text)
    await asyncio.to_thread(record_alert, kind, text, save)
    return result
  return sending

def with_message_alert(send: Callable, kind: str, save: Save = save_alert) -> Callable:
  # 후보 알림용: Message(글 · 버튼)를 보낸 뒤, 버튼 없는 글(요약 · 실패 안내)만 남긴다. 종목마다 오는 버튼 메시지는 요약과 겹쳐 남기지 않는다
  async def sending(message):
    result = await send(message)
    if not message.buttons:
      await asyncio.to_thread(record_alert, kind, message.text, save)
    return result
  return sending
