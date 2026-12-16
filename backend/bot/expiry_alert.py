# 보유 만기(1차 체결일 + 보유일, 달력일) 알림 (rn기법.md 9 · 12절). 평일 아침 한 번, 만기가 됐고 아직 보유 중인 종목만 알린다. 시스템은 팔지 않는다
# 다 팔 때까지 평일 아침마다 다시 알린다: 보낸 기록을 남기지 않아도 되고, 봇이 꺼져 있던 날의 만기도 다음 아침에 온다. 주말 만기는 월요일에 온다
# 같은 종목의 1차 기록이 여럿이면 가장 최근 체결만 본다 (전부 팔고 다시 산 종목에 옛 만기를 알리지 않게)
# 사용: uv run python -m bot.expiry_alert   (TRADING_MODE가 live 또는 mock일 때. 조회만 한다)
import sys
from datetime import date, time
from typing import Callable

from sqlalchemy.orm import Session

from bot.entry_store import load_filled_entries
from bot.open_positions import fetch_holdings
from config import settings
from database import engine
from kis.account import parse_account
from kis.market_hours import now_kst
from kis.session import trading_session
from rn.entry import account_type
from rn.position import expiry_date

EXPIRY_AT = time(8, 40)   # 장 시작 전. 1차 후보 첫 알림과 같은 시각

Expired = tuple[dict, dict, date]   # (1차 기록, 보유 종목, 만기일)

def latest_by_code(entries: list[dict]) -> dict[str, dict]:
  # 종목마다 체결일이 가장 늦은 기록 하나
  return {e['pdno']: e for e in sorted(entries, key=lambda e: e['filled_dt'])}

def expired_holdings(entries: list[dict], holdings: list[dict], today: date) -> list[Expired]:
  # 만기일 당일부터 해당한다. 오래된 만기가 먼저
  latest = latest_by_code(entries)
  found = [(latest[h['pdno']], h) for h in holdings if h['pdno'] in latest]
  dated = [(e, h, expiry_date(e['filled_dt'], e['hold_days'])) for e, h in found]
  return sorted((x for x in dated if x[2] <= today), key=lambda x: x[2])

def expiry_line(entry: dict, holding: dict, end: date, today: date) -> str:
  late = (today - end).days
  when = '오늘 만기' if late == 0 else f'만기 {late}일 지남'
  return (f"· {holding['prdt_name']} ({holding['pdno']}) — {when}\n"
          f"  1차 체결 {entry['filled_dt']} · 만기 {end} ({entry['hold_days']}일)\n"
          f"  보유 {holding.get('hldg_qty', 0):,}주 · 평단 {holding.get('pchs_avg_pric', 0):,.0f}원 · 수익률 {holding.get('evlu_pfls_rt', 0):+.2f}%")

def expiry_text(label: str, expired: list[Expired], today: date) -> str | None:
  if not expired:
    return None
  lines = [expiry_line(*x, today) for x in expired]
  return '\n'.join([f'⏰ [{label}] 보유 만기'] + lines + ['매도는 직접 해 주세요. 다 팔 때까지 평일 아침마다 알립니다'])

def run_expiry_check(mode: str, today: date) -> str | None:
  # 실제 연결: DB의 체결 기록 + 한투 잔고 → 알림 글
  kis = trading_session(mode)
  with Session(engine) as db:
    entries = load_filled_entries(db, account_type(mode))
  if not entries:
    return None
  return expiry_text(kis.label, expired_holdings(entries, fetch_holdings(parse_account(kis.account_no), kis), today), today)

def make_expiry_check(mode: str) -> Callable[[bool], str | None]:
  # 반복 작업(bot.fill_watch.daily_loop)이 부르는 모양. 조회에 실패하면 만기를 놓칠 수 있어 글로 알린다
  def check(include_today: bool = True) -> str | None:
    try:
      return run_expiry_check(mode, now_kst().date())
    except Exception as error:
      return f'⚠️ 보유 만기를 확인하지 못했습니다 ({error}). 다음 평일 아침에 다시 확인합니다'
  return check

if __name__ == '__main__':
  if settings.TRADING_MODE not in ('live', 'mock'):
    raise SystemExit('.env의 TRADING_MODE가 live 또는 mock일 때만 확인합니다')
  sys.stdout.reconfigure(encoding='utf-8')
  print(make_expiry_check(settings.TRADING_MODE)() or '만기가 된 보유 종목이 없습니다')
