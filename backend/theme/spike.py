# 트랙 A: 단기 폭발형 이벤트 (spec/06 1단계). 순수 함수
# 입력은 한 종목의 날짜 오름차순 일봉 행(dict, daily_prices 컬럼 이름 그대로)
from dataclasses import dataclass
from datetime import date

from screening.daily_clean import is_halted, is_split_day
from theme.config import A_MIN_CHANGE, A_MIN_VALUE

Row = dict

@dataclass(frozen=True)
class Spike:
  code: str
  day: date
  change: float        # 전일 대비 등락률 (0.15 = +15%)
  trade_value: int     # 그날 거래대금 (원)

def day_change(prev: Row, row: Row) -> float | None:
  # 기준가(종가 − prdy_vrss) 대비 등락률. prdy_vrss가 없으면 전날 종가를 기준가로 쓴다
  # (종가 − 기준가) / 기준가로 계산한다: 종가 / 기준가 − 1은 +15% 같은 경계에서 소수 오차로 0.1499…가 된다
  base = row['stck_clpr'] - row['prdy_vrss'] if row.get('prdy_vrss') is not None else prev['stck_clpr']
  return (row['stck_clpr'] - base) / base if base > 0 else None

def is_spike(prev: Row, row: Row, min_change=A_MIN_CHANGE, min_value=A_MIN_VALUE) -> bool:
  # 거래정지 봉 · 분할일은 등락률이 왜곡되므로 보지 않는다
  if is_halted(row) or is_split_day(prev, row):
    return False
  change = day_change(prev, row)
  return change is not None and change >= min_change and row['acml_tr_pbmn'] >= min_value

def spikes(code: str, rows: list[Row], since: date, min_change=A_MIN_CHANGE, min_value=A_MIN_VALUE) -> list[Spike]:
  # since 이후(포함)의 급등일. 첫 행은 전날이 없어 보지 않는다
  return [
    Spike(code, row['stck_bsop_date'], day_change(prev, row), row['acml_tr_pbmn'])
    for prev, row in zip(rows, rows[1:])
    if row['stck_bsop_date'] >= since and is_spike(prev, row, min_change, min_value)
  ]
