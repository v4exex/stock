# 봇의 ✏️ 가격 바꾸기 대화 (rn기법.md 12절). 버튼 → 가격 묻기 → 숫자 받기 → 확인 → (주문은 아직 연결 전)
# 알림 정보는 봇이 보낸 알림만 기억한다(메모리). 봇을 다시 켜면 /now로 다시 조회해야 한다
from datetime import date

from telegram import Update
from telegram.ext import CallbackQueryHandler, CommandHandler, ContextTypes, ConversationHandler, MessageHandler, filters

from rn_order_plan import first_buy_amount, plan_order
from rn_price_input import check_price_input, price_limits
from send_candidates import to_markup
from telegram_messages import Message, confirm_buttons, parse_callback, price_change_text

WAIT_PRICE, CONFIRM = range(2)
NO_INFO_TEXT = '이 알림의 정보가 없습니다 (봇을 다시 켰거나 오래된 알림입니다). /now로 다시 조회해 주세요.'
NO_CAPITAL_TEXT = '.env에 TOTAL_CAPITAL(총 원금)을 설정해 주세요.'
NOT_CONNECTED_TEXT = '주문 기능은 아직 연결되지 않았습니다. 주문은 나가지 않았습니다.'
CANCEL_TEXT = '가격 입력을 취소했습니다.'

def remember_sent(bot_data: dict, result) -> None:
  # /now로 보낸 알림의 정보를 (종목코드, 기준일)로 기억해 둔다. 버튼 데이터가 이 키다
  sent = bot_data.setdefault('sent', {})
  for found in result.found:
    sent[(found['code'], result.as_of)] = found

def ask_text(found: dict, lower: int, upper: int) -> str:
  zone = found['candidate'].zone_price
  return (f'{found["name"]}: 원하는 주문 가격을 숫자로 보내 주세요 (예: {zone}).\n'
          f'참고: 원래 예약가 {zone:,}원 · 입력 가능 범위 {lower:,}원 ~ {upper:,}원\n'
          f'취소하려면 /cancel')

def reset_text(found: dict) -> str:
  return f'원래 예약가 {found["candidate"].zone_price:,}원으로 돌아갑니다. 알림의 ✅ 주문 버튼으로 주문하세요.'

def make_price_flow(chat_id: int, capital: int | None) -> dict:
  # 대화 단계별 처리 함수들. 본인 chat_id가 아니면 반응하지 않는다
  def mine(update: Update) -> bool:
    return update.effective_chat is not None and update.effective_chat.id == chat_id

  async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    if not mine(update):
      return ConversationHandler.END
    _, code, day = parse_callback(query.data)
    found = context.bot_data.get('sent', {}).get((code, day))
    if found is None:
      await update.effective_message.reply_text(NO_INFO_TEXT)
      return ConversationHandler.END
    if capital is None:
      await update.effective_message.reply_text(NO_CAPITAL_TEXT)
      return ConversationHandler.END
    context.user_data['pending'] = {'found': found, 'day': day}
    lower, upper = price_limits(found['limit_base'])
    await update.effective_message.reply_text(ask_text(found, lower, upper))
    return WAIT_PRICE

  async def got_price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    pending = context.user_data.get('pending')
    if pending is None:
      return ConversationHandler.END
    found = pending['found']
    result = check_price_input(update.effective_message.text, found['limit_base'])
    if result.error:
      await update.effective_message.reply_text(f'{result.error}\n다시 입력해 주세요. (취소: /cancel)')
      return WAIT_PRICE
    plan = plan_order(result.price, first_buy_amount(capital))
    text = price_change_text(found['candidate'].zone_price, result.price, result.floored_from, plan)
    message = Message(text, confirm_buttons(found['code'], pending['day'], can_confirm=plan.quantity >= 1))
    await update.effective_message.reply_text(message.text, reply_markup=to_markup(message))
    return CONFIRM

  async def confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    pending = context.user_data.pop('pending', None)
    action = parse_callback(query.data)[0]
    if action == 'confirm':
      await query.edit_message_text(NOT_CONNECTED_TEXT)  # 주문 기능 연결 전
    elif pending is not None:
      await query.edit_message_text(reset_text(pending['found']))
    return ConversationHandler.END

  async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.pop('pending', None)
    await update.effective_message.reply_text(CANCEL_TEXT)
    return ConversationHandler.END

  async def order_stub(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.callback_query.answer()
    if mine(update):
      await update.effective_message.reply_text(NOT_CONNECTED_TEXT)

  return {'start': start, 'got_price': got_price, 'confirm': confirm, 'cancel': cancel, 'order_stub': order_stub}

def build_price_handlers(chat_id: int, capital: int | None) -> list:
  flow = make_price_flow(chat_id, capital)
  mine = filters.Chat(chat_id=chat_id)
  # per_message를 켜지 않는다: 가격 입력 대화는 사용자(채팅)당 하나만 둔다. 다른 알림의 ✏️를 누르면 새로 시작한다 (allow_reentry)
  # PTB의 per_message 경고는 이 의도된 구조 때문에 나온다
  conversation = ConversationHandler(
    entry_points=[CallbackQueryHandler(flow['start'], pattern='^price:')],
    states={
      WAIT_PRICE: [MessageHandler(mine & filters.TEXT & ~filters.COMMAND, flow['got_price'])],
      CONFIRM: [CallbackQueryHandler(flow['confirm'], pattern='^(confirm|reset):')],
    },
    fallbacks=[CommandHandler('cancel', flow['cancel'], filters=mine)],
    allow_reentry=True,  # 대화 중에 다른 알림의 ✏️를 눌러도 새로 시작한다
  )
  return [conversation, CallbackQueryHandler(flow['order_stub'], pattern='^order:')]
