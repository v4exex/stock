# 네트워크 없이: getUpdates 응답에서 chat_id만 뽑는다
from bot.check_telegram import chat_ids

def test_chat_ids_collects_unique_ids_from_messages_only():
  updates = [
    {'update_id': 1, 'message': {'chat': {'id': 111}}},
    {'update_id': 2, 'message': {'chat': {'id': 111}}},
    {'update_id': 3, 'callback_query': {}},
  ]
  assert chat_ids(updates) == {111}
