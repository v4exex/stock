# 최근 1년 트랙 A(하루 급등) · 트랙 B(몇 달 추세) 이벤트를 찾아 건수와 목록을 보여 준다 (DB는 읽기만 함, spec/06 1단계)
# 사용: uv run python -m theme.cli            건수 요약 · 동반 급등이 많은 날 · 추세 목록
#       uv run python -m theme.cli --all      급등일 전체 목록도
from collections import Counter, defaultdict
from datetime import date, timedelta
import sys

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database import engine
from models import DailyPrice, IndexDailyPrice
from routers.chart import stock_names
from theme.config import A_MIN_CHANGE, A_MIN_VALUE, B_MIN_GAIN, B_WINDOW, LOOKBACK_DAYS, MARKET_INDEXES, MARKET_UP, PERIOD_DAYS
from theme.market import market_note, market_up_days
from theme.overlap import count_kinds, trend_kind
from theme.spike import Spike, spikes
from theme.trend import Trend, trends

def load_rows(session: Session, since: date) -> dict[str, list[dict]]:
  # 종목별 날짜 오름차순 일봉 (since 이후)
  by_code = defaultdict(list)
  query = (select(DailyPrice).where(DailyPrice.stck_bsop_date >= since)
           .order_by(DailyPrice.stck_shrn_iscd, DailyPrice.stck_bsop_date))
  for r in session.scalars(query):
    by_code[r.stck_shrn_iscd].append({c.name: getattr(r, c.name) for c in DailyPrice.__table__.columns})
  return by_code

def load_index_rows(session: Session, since: date) -> dict[str, list[dict]]:
  # 지수 이름별 날짜 오름차순 일봉 (코스피 · 코스닥)
  query = (select(IndexDailyPrice).where(IndexDailyPrice.bstp_cls_code.in_(MARKET_INDEXES), IndexDailyPrice.stck_bsop_date >= since)
           .order_by(IndexDailyPrice.stck_bsop_date))
  by_name = defaultdict(list)
  for r in session.scalars(query):
    by_name[MARKET_INDEXES[r.bstp_cls_code]].append({c.name: getattr(r, c.name) for c in IndexDailyPrice.__table__.columns})
  return by_name

def last_day(session: Session) -> date:
  # DB에 있는 마지막 일봉 날짜 (기간의 끝)
  return session.scalar(select(func.max(DailyPrice.stck_bsop_date))) or date.today()

def find_all(rows_by_code: dict[str, list[dict]], since: date) -> tuple[list[Spike], list[Trend]]:
  all_spikes = [s for code, rows in rows_by_code.items() for s in spikes(code, rows, since)]
  all_trends = [t for code, rows in rows_by_code.items() for t in trends(code, rows, since)]
  return all_spikes, all_trends

def safe_names() -> dict[str, str]:
  # 종목 이름은 한투 마스터 파일에서 (받지 못하면 코드만 보여 준다)
  try:
    return stock_names()
  except Exception:
    return {}

def label(code: str, names: dict[str, str]) -> str:
  return f'{code} {names.get(code, "")}'.strip()

def show_summary(all_spikes: list[Spike], all_trends: list[Trend], codes: int, since: date, until: date) -> None:
  print(f'기간 {since} ~ {until} · 종목 {codes}개 (daily_prices에 있는 종목만)')
  print(f'트랙 A(+{A_MIN_CHANGE:.0%} · 거래대금 {A_MIN_VALUE // 100_000_000:,}억 이상): 급등일 {len(all_spikes)}건 · 종목 {len({s.code for s in all_spikes})}개')
  print(f'트랙 B({B_WINDOW}거래일 +{B_MIN_GAIN:.0%} · 신고가 · 거래대금 증가 · 오른 날 비율): 추세 {len(all_trends)}건 · 종목 {len({t.code for t in all_trends})}개')
  print('겹쳐 보기:', ' · '.join(f'{k} {v}' for k, v in count_kinds(all_spikes, all_trends).items()))
  by_month = Counter(s.day.strftime('%Y-%m') for s in all_spikes)
  print('월별 급등일:', ' · '.join(f'{m} {n}' for m, n in sorted(by_month.items())))

def show_market_days(all_spikes: list[Spike], up_days: dict, since: date) -> None:
  days = sorted(d for d in up_days if d >= since)
  on_up = sum(1 for s in all_spikes if s.day in up_days)
  print(f'지수 급등일(코스피 · 코스닥 +{MARKET_UP:.0%} 이상) {len(days)}일 · 그날 급등일 {on_up}건 (테마보다 시장 전체 반등일 수 있다)')
  for d in days:
    print(f'  {d} {market_note(d, up_days)}')

def show_busy_days(all_spikes: list[Spike], names: dict[str, str], up_days: dict, top: int = 15) -> None:
  # 같은 날 함께 급등한 종목이 많은 날 (테마가 움직였을 가능성이 큰 날)
  by_day = defaultdict(list)
  for s in all_spikes:
    by_day[s.day].append(s)
  print(f'\n동반 급등이 많은 날 (상위 {top}일)')
  for day, group in sorted(by_day.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:top]:
    print(f'  {day} {len(group)}종목 {market_note(day, up_days)}'.rstrip() + ':', ', '.join(label(s.code, names) for s in sorted(group, key=lambda s: -s.change)))

def show_trends(all_trends: list[Trend], all_spikes: list[Spike], names: dict[str, str]) -> None:
  print('\n추세 목록 (시작일순)')
  for t in sorted(all_trends, key=lambda t: t.start):
    days = ', '.join(str(d) for d in t.top_value_days)
    print(f'  {label(t.code, names)} · {t.start} ~ {t.end} · +{t.gain:.0%} · {trend_kind(t, all_spikes)} · 재료 찾을 날 {days}')

def show_spikes(all_spikes: list[Spike], names: dict[str, str], up_days: dict) -> None:
  print('\n급등일 전체')
  for s in sorted(all_spikes, key=lambda s: (s.day, -s.change)):
    print(f'  {s.day} {label(s.code, names)} +{s.change:.1%} · {s.trade_value // 100_000_000:,}억 {market_note(s.day, up_days)}'.rstrip())

def main() -> None:
  with Session(engine) as session:
    until = last_day(session)
    since = until - timedelta(days=PERIOD_DAYS)
    rows_by_code = load_rows(session, since - timedelta(days=LOOKBACK_DAYS))
    up_days = market_up_days(load_index_rows(session, since - timedelta(days=10)))
  all_spikes, all_trends = find_all(rows_by_code, since)
  names = safe_names()
  show_summary(all_spikes, all_trends, len(rows_by_code), since, until)
  show_market_days(all_spikes, up_days, since)
  show_busy_days(all_spikes, names, up_days)
  show_trends(all_trends, all_spikes, names)
  if '--all' in sys.argv:
    show_spikes(all_spikes, names, up_days)

if __name__ == '__main__':
  main()
