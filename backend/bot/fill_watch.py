# 마감 뒤 하루 한 번(평일 15:45) 1차 체결을 확인하는 반복 작업 (rn기법.md 12절). 장중 1분 반복인 자동 취소(bot.auto_cancel)와는 따로다
# 봇을 켤 때도 한 번 확인해 꺼져 있던 날을 따라잡는다. 장 마감(15:45) 전에 켰다면 오늘 주문은 뺀다 (체결이 더 늘 수 있다)
import asyncio
from datetime import datetime, time, timedelta
from typing import Callable

from kis.market_hours import KST, now_kst

RUN_AT = time(15, 45)   # 장 마감(15:30) 뒤. 기간예약주문 접수 시작(15:40)과도 맞는다

def next_run(now: datetime, at: time = RUN_AT) -> datetime:
  # 지금 이후 가장 가까운 평일의 at 시각 (공휴일은 알 수 없어 평일이면 돌린다 — 공휴일에는 조회해도 체결이 없을 뿐이다)
  local = now.astimezone(KST)
  target = local.replace(hour=at.hour, minute=at.minute, second=0, microsecond=0)
  if target <= local:
    target += timedelta(days=1)
  while target.weekday() >= 5:
    target += timedelta(days=1)
  return target

async def run_and_send(send: Callable, check: Callable[[bool], str | None], include_today: bool) -> None:
  # 한 번 실패해도(조회 오류 등) 반복은 계속된다
  try:
    text = await asyncio.to_thread(check, include_today)
    if text:
      await send(text)
  except Exception as error:
    print(f'체결 확인 실패: {error}', flush=True)

async def fill_check_loop(send: Callable, check: Callable[[bool], str | None], at: time = RUN_AT,
                          now: Callable[[], datetime] = now_kst, sleep: Callable = asyncio.sleep) -> None:
  await run_and_send(send, check, include_today=now().astimezone(KST).time() >= at)   # 켤 때 따라잡기
  while True:
    await sleep((next_run(now(), at) - now()).total_seconds())
    await run_and_send(send, check, include_today=True)
