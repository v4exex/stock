# 텔레그램 봇 (본인 chat_id에만 반응). 사용: uv run python -m bot.app  (켜 두는 동안만 버튼이 동작한다, 끄려면 Ctrl+C)
#   /start            하단에 [📡 지금 후보 보기] 상시 버튼을 띄운다
#   /now 또는 그 버튼  장중 현재가 기준 후보를 다시 계산해 종목별로 보낸다 (오늘 봉은 저장하지 않는다)
# 켜 두는 동안 장중 1분마다: 체결 수량이 늘어난 주문을 알리고(bot.fill_alert), 보유가 3종목에 차면 체결되지 않은 새 종목의 매수 주문을 자동 취소하고 알린다 (bot.auto_cancel)
# 평일 15:45(와 켤 때) 1차 주문의 체결을 확인해 기록하고 알린다 (bot.fill_watch · bot.fill_check)
# 실전이면 평일 16:00(와 켤 때) 전부 판 종목의 2차 예약을 취소하고(bot.second_cancel), 체결된 종목의 2차 예약을 버튼 없이 걸고 알린다 (bot.second_order)
# 평일 08:40 만기가 된 보유 종목을 알린다 (bot.expiry_alert)
# 평일 08:40 · 10 · 12 · 14시 1차 후보를 자동으로 보낸다. TRADING_MODE가 off여도 돈다 (bot.candidate_alert)
import asyncio
import re
from typing import Callable

from telegram import ReplyKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from bot.auto_cancel import auto_cancel_loop, make_live_check
from bot.candidate_alert import Remember, candidate_alert_loop, describe_alert, live_messages, make_live, make_morning, new_alerted, remember_found, room_for_new
from bot.job_log import recorded
from bot.expiry_alert import EXPIRY_AT, make_expiry_check
from bot.fill_check import make_live_check as make_fill_check
from bot.fill_watch import daily_loop, fill_check_loop, in_order
from bot.open_positions import fetch_held_codes
from bot.second_cancel import live_cancel_check
from bot.second_order import live_second_check
from bot.price import build_price_handlers, remember_sent
from config import settings
from kis.market_hours import now_kst
from screening.service import Screened, screen_live
from bot.send_candidates import to_markup
from bot.alert_log import with_alert, with_message_alert
from bot.candidate_store import save_rn_candidates
from bot.messages import Message

NOW_BUTTON = '📡 지금 후보 보기'
WAIT_TEXT = '장중 현재가를 조회합니다. 약 2분 걸립니다…'
BUSY_TEXT = '이미 조회 중입니다. 끝나면 결과가 옵니다.'

def keyboard() -> ReplyKeyboardMarkup:
  return ReplyKeyboardMarkup([[NOW_BUTTON]], resize_keyboard=True, is_persistent=True)

async def reply_all(update: Update, messages: list[Message]) -> None:
  for message in messages:
    await update.effective_message.reply_text(message.text, reply_markup=to_markup(message))

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
  await update.effective_message.reply_text('아래 버튼으로 지금 후보를 볼 수 있습니다.', reply_markup=keyboard())

def make_now_handler(compute: Callable[[], Screened | None] = screen_live, capital: int | None = None,
                     count_held: Callable[[], set[str]] = fetch_held_codes, remember: Remember | None = None):
  async def now(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if context.bot_data.get('busy'):
      await update.effective_message.reply_text(BUSY_TEXT)
      return
    context.bot_data['busy'] = True  # 조회가 겹치지 않게 한다
    try:
      await update.effective_message.reply_text(WAIT_TEXT)
      result = await asyncio.to_thread(compute)  # 동기 함수를 봇이 멈추지 않게 따로 돌린다
      if result is not None:
        remember_sent(context.bot_data, result)  # ✏️ 가격 바꾸기가 알림 정보를 찾을 수 있게 기억한다
        await asyncio.to_thread(remember_found, remember, result, 'now')   # 종목 화면 콤보박스용: 마지막 조회의 후보로 덮어쓴다
      can_order = await asyncio.to_thread(room_for_new, count_held) if result is not None else True
      await reply_all(update, live_messages(result, capital, can_order))
    except Exception:
      await update.effective_message.reply_text('조회 중 오류가 났습니다. 잠시 후 다시 눌러 주세요.')
      raise
    finally:
      context.bot_data['busy'] = False
  return now

async def register_commands(app: Application) -> None:
  await app.bot.set_my_commands([('now', '지금 후보 보기'), ('start', '버튼 표시')])

def make_post_init(chat_id: int, auto_cancel_check: Callable[[], str | None] | None, fill_check: Callable[[bool], str | None] | None = None,
                   second_check: Callable[[bool], str | None] | None = None, expiry_check: Callable[[bool], str | None] | None = None,
                   candidate_alerts: tuple[Callable, Callable] | None = None):
  # 봇이 켜질 때 명령 목록을 등록하고, 확인 함수가 있으면 반복 작업을 띄운다: 장중 자동 취소(1분), 마감 뒤 체결 확인 · 2차 예약(하루 한 번), 아침 만기 알림(하루 한 번), 1차 후보 알림(하루 네 번)
  async def post_init(app: Application) -> None:
    await register_commands(app)
    # 자동 알림은 보낸 뒤 같은 글을 웹 알림(alerts)에도 남긴다 (bot/alert_log.py)
    send = lambda text: app.bot.send_message(chat_id=chat_id, text=text)
    if auto_cancel_check:
      app.bot_data['auto_cancel_task'] = asyncio.create_task(auto_cancel_loop(with_alert(send, 'trade'), auto_cancel_check, check_at_start=True))
    if fill_check:
      app.bot_data['fill_check_task'] = asyncio.create_task(fill_check_loop(with_alert(send, 'trade'), fill_check, second_check=second_check))
    if expiry_check:
      app.bot_data['expiry_task'] = asyncio.create_task(daily_loop(with_alert(send, 'expiry'), expiry_check, EXPIRY_AT, now_kst, asyncio.sleep))
    if candidate_alerts:
      send_message = with_message_alert(lambda m: app.bot.send_message(chat_id=chat_id, text=m.text, reply_markup=to_markup(m)), 'candidates')
      app.bot_data['candidate_task'] = asyncio.create_task(candidate_alert_loop(app.bot_data, send_message, *candidate_alerts))
  return post_init

async def stop_background_tasks(app: Application) -> None:
  for name in ('auto_cancel_task', 'fill_check_task', 'expiry_task', 'candidate_task'):
    task = app.bot_data.get(name)
    if task:
      task.cancel()

def build_app(token: str, chat_id: int, compute: Callable = screen_live, capital: int | None = None,
              count_held: Callable[[], set[str]] = fetch_held_codes, auto_cancel_check: Callable[[], str | None] | None = None,
              fill_check: Callable[[bool], str | None] | None = None, second_check: Callable[[bool], str | None] | None = None,
              expiry_check: Callable[[bool], str | None] | None = None,
              candidate_alerts: tuple[Callable, Callable] | None = None, remember: Remember | None = None) -> Application:
  post_init = make_post_init(chat_id, auto_cancel_check, fill_check, second_check, expiry_check, candidate_alerts)
  app = Application.builder().token(token).post_init(post_init).post_shutdown(stop_background_tasks).build()
  mine = filters.Chat(chat_id=chat_id)  # 본인 chat_id가 아니면 반응하지 않는다
  now = make_now_handler(compute, capital, count_held, remember)
  app.add_handler(CommandHandler('start', start, filters=mine))
  app.add_handler(CommandHandler('now', now, filters=mine))
  app.add_handler(MessageHandler(mine & filters.Regex(f'^{re.escape(NOW_BUTTON)}$'), now))
  for handler in build_price_handlers(chat_id, capital):
    app.add_handler(handler)
  return app

if __name__ == '__main__':
  if not (settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_CHAT_ID):
    raise SystemExit('.env에 TELEGRAM_BOT_TOKEN과 TELEGRAM_CHAT_ID가 필요합니다')
  print('봇을 시작합니다. 끄려면 Ctrl+C')
  # 주문이 켜져 있을 때(live · mock)만 자동 취소를 돌린다. off면 우리가 낸 주문이 없다
  # 반복 작업은 모두 작업 기록(job_runs, bot.job_log.recorded)을 남긴다. 1분마다 도는 자동 취소 · 체결 알림은 알릴 글이 있을 때만
  ordering = settings.TRADING_MODE in ('live', 'mock')
  mode = settings.TRADING_MODE
  alerted = new_alerted()   # 오늘 알린 후보 종목: 장중 알림은 새 후보만 (candidate_alert.py)
  build_app(settings.TELEGRAM_BOT_TOKEN, settings.TELEGRAM_CHAT_ID, capital=settings.TOTAL_CAPITAL,
            auto_cancel_check=recorded('auto_cancel', make_live_check(), only_when=bool) if ordering else None,
            fill_check=recorded('fill_check', make_fill_check(mode)) if ordering else None,
            second_check=recorded('second_orders', in_order(live_cancel_check, live_second_check)) if mode == 'live' else None,
            expiry_check=recorded('expiry', make_expiry_check(mode)) if ordering else None,
            candidate_alerts=(recorded('morning_candidates', make_morning(settings.TOTAL_CAPITAL, fetch_held_codes, alerted=alerted, remember=save_rn_candidates), describe=describe_alert),
                              recorded('live_candidates', make_live(settings.TOTAL_CAPITAL, fetch_held_codes, alerted=alerted, remember=save_rn_candidates), describe=describe_alert)),
            remember=save_rn_candidates).run_polling()
