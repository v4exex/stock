# 네트워크 · DB 없이: 전부 판 종목의 2차 예약만 취소하는지, 우리 예약만 고르는지, 실패 처리
from datetime import date

from bot.second_cancel import CancelIo, cancel_all

DAY = date(2026, 12, 16)

def row(drop=20, price=8_320, qty=4, seq='123', code='005930'):
  return {'ord_dt': DAY, 'odno': '1', 'drop_pct': drop, 'ord_rsvn_qty': qty, 'ord_rsvn_unpr': price, 'rsvn_ord_rcit_dt': DAY,
          'rsvn_ord_seq': seq, 'pdno': code}

def resv(seq='0000123', price=8_320, qty=4, filled=0, side='02', rcit='20261216', code='005930'):
  return {'rsvn_ord_seq': seq, 'pdno': code, 'sll_buy_dvsn_cd': side, 'ord_rsvn_unpr': price, 'ord_rsvn_qty': qty,
          'tot_ccld_qty': filled, 'rsvn_ord_rcit_dt': rcit}

def failing(error):
  def call(*args):
    raise error
  return call

def run(rows, resvs, held=frozenset(), **changes):
  # (알림 글들, 한 일 기록)
  log = []
  io = CancelIo(fetch=lambda code: [r for r in resvs if r['pdno'] == code], cancel=lambda r: log.append(('cancel', r['rsvn_ord_seq'])),
                mark=lambda r: log.append(('mark', r['drop_pct'])))
  return cancel_all('실전', rows, set(held), io._replace(**changes)), log

def test_held_stock_keeps_reservations():
  assert run([row()], [resv()], held={'005930'}) == ([], [])

def test_sold_out_stock_is_cancelled_then_marked():
  texts, log = run([row(), row(23, 8_000, 3, '124')], [resv(), resv('124', 8_000, 3)])
  assert log == [('cancel', '0000123'), ('mark', 20), ('cancel', '124'), ('mark', 23)]
  assert len(texts) == 1 and texts[0].count('✅') == 2

def test_one_text_per_stock():
  texts, log = run([row(), row(code='000660', seq='9'), row(23, 8_000, 3, '124')], [resv(), resv('9', code='000660'), resv('124', 8_000, 3)])
  assert len(texts) == 2 and len(log) == 6

def test_other_reservations_are_not_touched():
  # 순번 · 가격 · 수량 · 매수 중 하나라도 다르면 우리 예약이 아니다
  for other in (resv('999'), resv(price=8_000), resv(qty=1), resv(side='01')):
    texts, log = run([row()], [other])
    assert log == [] and '찾지 못했습니다' in texts[0]

def test_unknown_seq_is_matched_by_receipt_day():
  assert run([row(seq=None)], [resv('777')])[1] == [('cancel', '777'), ('mark', 20)]
  assert run([row(seq=None)], [resv('777', rcit='20261210')])[1] == []

def test_fully_filled_reservation_is_silent_but_partial_is_cancelled():
  assert run([row()], [resv(filled=4)]) == ([], [])
  assert run([row()], [resv(filled=1)])[1] == [('cancel', '0000123'), ('mark', 20)]

def test_failed_cancel_is_not_marked_and_others_continue():
  def cancel(r):
    if r['rsvn_ord_seq'] == '0000123':
      raise RuntimeError('KIS 오류')
  texts, log = run([row(), row(23, 8_000, 3, '124')], [resv(), resv('124', 8_000, 3)], cancel=cancel)
  assert log == [('mark', 23)] and '취소 실패: KIS 오류' in texts[0] and '✅' in texts[0]

def test_list_error_and_mark_error_are_reported():
  texts, log = run([row()], [], fetch=failing(OSError('조회 오류')))
  assert log == [] and '조회 오류' in texts[0]
  assert '기록 저장에 실패' in run([row()], [resv()], mark=failing(OSError('DB 끊김')))[0][0]
