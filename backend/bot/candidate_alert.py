# 1차 후보 자동 알림 (rn기법.md 12절). 평일 08:40은 확정 일봉 기준, 10 · 12 · 14시는 장중 현재가 기준이다. 조회만 하고 주문은 사용자가 버튼을 눌러야 나간다
# 하루의 알림은 모두 버튼 키(기준일)가 오늘이다: 08:40 알림으로 주문한 종목을 10시 알림에서 또 주문하는 일을 막는다 (중복 방지 키가 종목 + 기준일)
# 조회는 /now와 같은 잠금(bot_data['busy'])을 쓴다. 이미 조회 중이면 그 결과가 곧 오므로 이번 자동 알림은 건너뛴다
import asyncio
from datetime import date, datetime, time, timedelta
from typing import Callable, NamedTuple

from bot.fill_watch import next_run
from bot.messages import Message, build_messages
from bot.price import remember_sent
from kis.market_hours import now_kst
from rn.config import MAX_POSITIONS
from rn.order_plan import has_room
from screening.service import Screened, screen_confirmed, screen_live

MORNING_AT = time(8, 40)
LIVE_AT = (time(10), time(12), time(14))

FULL_TEXT = f'보유가 이미 {MAX_POSITIONS}종목이라 새 주문 버튼은 없습니다'
NO_DATA_TEXT = '오늘 장중 데이터가 없습니다 (휴장이거나 장 시작 전)'
FAILED_TEXT = '⚠️ 1차 후보 자동 알림을 만들지 못했습니다. [📡 지금 후보 보기]로 다시 조회해 주세요.'
NEW_ONLY_TEXT = '(오늘 앞선 알림에 없던 새 후보만 보냅니다. 전체는 [📡 지금 후보 보기])'
NONE_NEW_TEXT = '새 후보 없음'

# 오늘 이미 알린 후보 종목 [사용자, 2026-12-18]: 장중(10 · 12 · 14시) 알림은 08:40 · 앞선 장중 알림에 없던 종목이 있을 때만 보낸다
# { 'day': 날짜, 'codes': 종목코드 집합 }. 봇을 켤 때 하나 만들어 아침 · 장중 알림이 같이 쓴다 (봇을 다시 켜면 비워진다)
def new_alerted() -> dict:
  return {'day': None, 'codes': set()}

def seen_today(alerted: dict, today: date) -> set[str]:
  if alerted['day'] != today:
    alerted.update(day=today, codes=set())
  return alerted['codes']

def only_new(result: Screened, alerted: dict, today: date) -> Screened:
  # 오늘 알리지 않은 종목만 남기고, 남긴 종목을 알린 것으로 적는다
  seen = seen_today(alerted, today)
  new = [f for f in result.found if f['code'] not in seen]
  seen.update(f['code'] for f in new)
  return result._replace(found=new)

def room_for_new(count_held: Callable[[], set[str]]) -> bool:
  # 새 1차 주문 자리가 있는가. 조회에 실패하면 버튼은 남긴다 (누르는 순간 주문 쪽에서 다시 확인해 막는다)
  try:
    return has_room(len(count_held()))
  except Exception:
    return True

def with_notes(messages: list[Message], notes: list[str]) -> list[Message]:
  # 요약(첫 메시지) 끝에 안내 줄을 붙인다
  head, *rest = messages
  return [Message('\n'.join([head.text, *notes]), head.buttons), *rest]

def live_messages(result: Screened | None, capital: int | None = None, can_order: bool = True) -> list[Message]:
  # 장중 조회 결과 → 보낼 메시지들. 일부 종목을 못 받았으면 요약에 적고, 자리가 없으면 주문 버튼을 뺀다고 적는다
  if result is None:
    return [Message(NO_DATA_TEXT, [])]
  messages = build_messages(result.found, result.as_of, live=True, can_order=can_order, capital=capital, excluded=result.excluded)
  notes = ([f'(받지 못한 종목 {result.failed}개)'] if result.failed else []) + ([FULL_TEXT] if not can_order else [])
  return with_notes(messages, notes)

def previous_weekday(day: date) -> date:
  before = day - timedelta(days=1)
  return before if before.weekday() < 5 else previous_weekday(before)

def stale_notes(data_day: date, today: date) -> list[str]:
  # 일봉이 직전 평일보다 오래됐으면 알린다. 공휴일은 알 수 없어 연휴 다음 날에도 나온다
  if data_day >= previous_weekday(today):
    return []
  return [f'⚠️ 일봉이 {data_day}까지만 있습니다. 그 뒤로 휴장이 아니었다면 수집이 밀린 것이니 확인해 주세요']

def morning_messages(result: Screened, today: date, capital: int | None = None, can_order: bool = True) -> list[Message]:
  # 버튼 키는 오늘, 글에는 실제 일봉 날짜를 적는다
  title = f'☀️ {today} 아침 후보 ({result.as_of} 마감 기준)'
  messages = build_messages(result.found, today, can_order=can_order, capital=capital, excluded=result.excluded, title=title)
  return with_notes(messages, stale_notes(result.as_of, today) + ([FULL_TEXT] if not can_order else []))

class Alert(NamedTuple):
  result: Screened         # as_of는 버튼 키와 같은 오늘. 버튼을 누를 때 알림 정보를 찾는 데 쓴다
  messages: list[Message]

Compute = Callable[[], Alert | None]   # 보낼 것이 없으면 None

def describe_alert(alert: Alert | None) -> tuple[bool, str | None]:
  # 작업 기록(bot.job_log)용 한 줄: 요약 메시지에 ⚠️ 줄(일봉이 밀림 등)이 있으면 실패로, 없으면 '후보 N개 …' 줄
  if alert is None:
    return True, NO_DATA_TEXT
  if not alert.messages:
    return True, NONE_NEW_TEXT
  lines = alert.messages[0].text.splitlines()
  warnings = [line for line in lines if line.startswith('⚠️')]
  if warnings:
    return False, warnings[0]
  return True, lines[1] if len(lines) > 1 else lines[0]

Remember = Callable[[list[dict], date, str], None]   # (후보 전체, 기준일, 'morning' | 'live') → 종목 화면 콤보박스용으로 저장

def remember_found(remember: Remember | None, result: Screened, source: str) -> None:
  # 알림에 쓴 후보 전체를 저장한다. 저장이 실패해도 알림은 그대로 보낸다 (저장은 보조다)
  if remember is None:
    return
  try:
    remember(result.found, result.as_of, source)
  except Exception as error:
    print(f'후보 저장 실패 ({source}): {error}', flush=True)

def make_morning(capital: int | None, count_held: Callable[[], set[str]], screen: Callable[[], Screened] = screen_confirmed,
                 now: Callable[[], datetime] = now_kst, alerted: dict | None = None, remember: Remember | None = None) -> Compute:
  # 아침 알림은 후보 전부를 보내고, 보낸 종목을 오늘 알린 것으로 적는다
  def compute() -> Alert:
    result, today = screen(), now().date()
    remember_found(remember, result, 'morning')
    if alerted is not None:
      only_new(result, alerted, today)
    return Alert(result._replace(as_of=today), morning_messages(result, today, capital, room_for_new(count_held)))
  return compute

def make_live(capital: int | None, count_held: Callable[[], set[str]], screen: Callable[[], Screened | None] = screen_live,
              now: Callable[[], datetime] = now_kst, alerted: dict | None = None, remember: Remember | None = None) -> Compute:
  # 장중 데이터가 없으면(공휴일) 조용히 넘어간다. alerted가 있으면 오늘 알리지 않은 새 후보만 보내고, 없으면 아무것도 보내지 않는다
  # 버튼이 쓰는 기억(remember_sent)은 전체 결과로 남긴다: 아침 알림의 버튼을 장중에 눌러도 찾을 수 있게
  def compute() -> Alert | None:
    result = screen()
    if result is None:
      return None
    remember_found(remember, result, 'live')   # 새 후보가 없어 아무것도 안 보내는 때도 최신 후보로 덮어쓴다
    if alerted is None:
      return Alert(result, live_messages(result, capital, room_for_new(count_held)))
    new = only_new(result, alerted, now().date())
    if not new.found:
      return Alert(result, [])
    return Alert(result, with_notes(live_messages(new, capital, room_for_new(count_held)), [NEW_ONLY_TEXT]))
  return compute

async def send_alert(bot_data: dict, send: Callable, compute: Compute) -> None:
  # send는 Message 하나를 보낸다. 한 번 실패해도 반복은 계속된다
  if bot_data.get('busy'):
    print('후보 자동 알림: 이미 조회 중이라 건너뜀', flush=True)
    return
  bot_data['busy'] = True
  try:
    alert = await asyncio.to_thread(compute)
    if alert is not None:
      remember_sent(bot_data, alert.result)
      for message in alert.messages:
        await send(message)
  except Exception as error:
    print(f'후보 자동 알림 실패: {error}', flush=True)
    await notify_failure(send)
  finally:
    bot_data['busy'] = False

async def notify_failure(send: Callable) -> None:
  try:
    await send(Message(FAILED_TEXT, []))
  except Exception as error:   # 텔레그램 자체가 안 되는 경우
    print(f'실패 알림도 보내지 못함: {error}', flush=True)

async def repeat_at(job: Callable, at: time, now: Callable[[], datetime] = now_kst, sleep: Callable = asyncio.sleep) -> None:
  # 평일 at 시각마다 job을 부른다. 시계가 조금 일찍 깨도 같은 시각을 두 번 돌리지 않게 지난 목표 시각 뒤부터 센다
  last = now()
  while True:
    last = next_run(max(now(), last), at)
    await sleep((last - now()).total_seconds())
    await job()

async def candidate_alert_loop(bot_data: dict, send: Callable, morning: Compute, live: Compute, now: Callable[[], datetime] = now_kst,
                               sleep: Callable = asyncio.sleep) -> None:
  jobs = [(morning, MORNING_AT)] + [(live, at) for at in LIVE_AT]
  await asyncio.gather(*(repeat_at(lambda compute=compute: send_alert(bot_data, send, compute), at, now, sleep) for compute, at in jobs))
