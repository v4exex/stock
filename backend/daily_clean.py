# 일봉 정제 (rn기법.md 12절): 거래정지 봉 거르기 · 분할/병합일 감지 · 마지막 분할일 이후 구간. 순수 함수
# 입력은 날짜 오름차순의 일봉 행(dict, daily_prices 컬럼 이름 그대로)이다
from datetime import date

from rn_config import SPLIT_MIN_CHANGE

Row = dict

def is_halted(row: Row) -> bool:
  # 거래량 0인 봉은 거래정지일이다 (시 · 고 · 저 · 종이 같다)
  return row['acml_vol'] == 0

def is_split_day(prev: Row, row: Row, min_change=SPLIT_MIN_CHANGE) -> bool:
  # 정상인 날은 전날 종가 = 기준가(오늘 종가 − prdy_vrss). 분할 · 병합 · 권리락에는 이 식이 깨진다
  # 기준가가 전날 종가와 min_change 이상 어긋난 날만 분할로 본다 (권리락 같은 소폭 조정은 넘긴다)
  if row.get('prdy_vrss') is None:
    return False  # 값이 없으면 판단하지 않는다
  gap = abs(row['stck_clpr'] - row['prdy_vrss'] - prev['stck_clpr'])
  return gap != 0 and gap >= prev['stck_clpr'] * min_change

def split_dates(rows: list[Row], min_change=SPLIT_MIN_CHANGE) -> list[date]:
  # 분할일 목록. 첫 행은 전날이 없어 판단하지 않는다. 거래정지 봉도 전날로 쓴다(종가가 이어지므로)
  return [row['stck_bsop_date'] for prev, row in zip(rows, rows[1:]) if is_split_day(prev, row, min_change)]

def drop_halted(rows: list[Row]) -> list[Row]:
  return [r for r in rows if not is_halted(r)]

def since_last_split(rows: list[Row], min_change=SPLIT_MIN_CHANGE) -> list[Row]:
  # 백테스트용: 마지막 분할일(포함) 이후만 남긴다. 분할이 없으면 그대로
  dates = split_dates(rows, min_change)
  if not dates:
    return rows
  return [r for r in rows if r['stck_bsop_date'] >= dates[-1]]

def clean_for_backtest(rows: list[Row], min_change=SPLIT_MIN_CHANGE) -> list[Row]:
  # 분할을 먼저 감지(정지 봉을 전날로 써야 정확)한 뒤 정지 봉을 거른다
  return drop_halted(since_last_split(rows, min_change))
