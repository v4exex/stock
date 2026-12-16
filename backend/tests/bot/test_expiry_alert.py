# 네트워크 · DB 없이: 만기 계산, 보유 중인 종목만, 알림 글
from datetime import date, timedelta

from bot import expiry_alert
from bot.expiry_alert import expired_holdings, expiry_text, make_expiry_check

FILLED = date(2026, 12, 16)
END = date(2027, 2, 14)   # 체결일 + 60일 (달력일)

def entry(code='005930', filled=FILLED):
  return {'pdno': code, 'filled_dt': filled, 'hold_days': 60}

def holding(code='005930'):
  return {'pdno': code, 'prdt_name': '삼성전자', 'hldg_qty': 12, 'pchs_avg_pric': 8_320.4, 'evlu_pfls_rt': -3.5}

def ends(entries, holdings, today):
  return [x[2] for x in expired_holdings(entries, holdings, today)]

def test_expires_on_60th_day_after_fill_and_stays_until_sold():
  assert ends([entry()], [holding()], END - timedelta(days=1)) == []
  assert ends([entry()], [holding()], END) == [END]
  assert ends([entry()], [holding()], END + timedelta(days=3)) == [END]

def test_sold_or_unrecorded_stock_is_skipped():
  assert ends([entry()], [], END) == []
  assert ends([entry()], [holding('000660')], END) == []

def test_latest_fill_counts_when_bought_again():
  again = entry(filled=FILLED + timedelta(days=40))
  assert ends([again, entry()], [holding()], END) == []

def test_oldest_expiry_first():
  older = entry('000660', FILLED - timedelta(days=5))
  assert ends([entry(), older], [holding(), holding('000660')], END) == [END - timedelta(days=5), END]

def test_text_shows_days_and_holding():
  expired = expired_holdings([entry()], [holding()], END)
  text = expiry_text('실전', expired, END)
  assert '오늘 만기' in text and '삼성전자' in text and '12주' in text and '-3.50%' in text
  assert '만기 3일 지남' in expiry_text('실전', expired, END + timedelta(days=3))
  assert expiry_text('실전', [], END) is None

def test_check_error_becomes_text(monkeypatch):
  def broken(mode, today):
    raise RuntimeError('조회 오류')
  monkeypatch.setattr(expiry_alert, 'run_expiry_check', broken)
  assert '조회 오류' in make_expiry_check('live')()
