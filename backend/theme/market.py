# 지수가 크게 오른 날 (spec/06 1단계). 순수 함수
# 이런 날의 동반 급등은 테마보다 시장 전체 반등일 수 있어 거르지 않고 표시만 한다
# 입력은 지수 하나의 날짜 오름차순 일봉 행(dict, index_daily_prices 컬럼 이름 그대로)
from datetime import date

from theme.config import MARKET_UP

Row = dict

def index_changes(rows: list[Row]) -> dict[date, float]:
  # 전날 종가 대비 등락률. 첫 행은 전날이 없어 뺀다
  return {
    row['stck_bsop_date']: float((row['bstp_nmix_prpr'] - prev['bstp_nmix_prpr']) / prev['bstp_nmix_prpr'])
    for prev, row in zip(rows, rows[1:]) if prev['bstp_nmix_prpr'] > 0
  }

def market_up_days(rows_by_name: dict[str, list[Row]], min_change=MARKET_UP) -> dict[date, dict[str, float]]:
  # 날짜 → {지수 이름: 등락률}. 지수 하나라도 min_change 이상 오른 날만, 오른 지수만 담는다
  days: dict[date, dict[str, float]] = {}
  for name, rows in rows_by_name.items():
    for day, change in index_changes(rows).items():
      if change >= min_change:
        days.setdefault(day, {})[name] = change
  return days

def market_note(day: date, up_days: dict[date, dict[str, float]]) -> str:
  # 화면 · 출력에 붙일 한 줄 (해당 없으면 빈 글자)
  ups = up_days.get(day)
  return '[지수 급등 ' + ' · '.join(f'{n} +{c:.1%}' for n, c in ups.items()) + ']' if ups else ''
