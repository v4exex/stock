# 트랙 B: 중장기 추세형 이벤트 (spec/06 1단계). 순수 함수
# 입력은 한 종목의 날짜 오름차순 일봉 행(dict, daily_prices 컬럼 이름 그대로)
# 조건에 맞는 날을 찾고, 가까운 날끼리 이어 "추세 하나"로 묶는다
from dataclasses import dataclass
from datetime import date

from screening.daily_clean import drop_halted, is_split_day
from theme.config import (
  B_HIGH_LOOKBACK, B_MERGE_GAP, B_MIN_GAIN, B_MIN_UP_RATIO, B_TOP_VALUE_DAYS, B_VALUE_DAYS, B_VALUE_RATIO, B_WINDOW,
)

Row = dict

@dataclass(frozen=True)
class Trend:
  code: str
  start: date                  # 추세 시작일: 첫 조건일 앞 60거래일 중 종가가 가장 낮은 날
  first_hit: date              # 처음 조건에 맞은 날
  end: date                    # 마지막으로 조건에 맞은 날
  gain: float                  # 시작일 종가 → 마지막 조건일 종가 상승률
  top_value_days: tuple[date, ...]  # 시작일 ~ 마지막 조건일 중 거래대금 상위 날짜 (재료 찾을 날)

def _mean(values: list[int]) -> float:
  return sum(values) / len(values) if values else 0.0

def gain_ok(rows: list[Row], i: int, window=B_WINDOW, min_gain=B_MIN_GAIN) -> bool:
  base = rows[i - window]['stck_clpr']
  return base > 0 and (rows[i]['stck_clpr'] - base) / base >= min_gain

def new_high(rows: list[Row], i: int, lookback=B_HIGH_LOOKBACK) -> bool:
  # 앞선 lookback거래일(상장이 짧으면 있는 만큼)의 고가를 오늘 종가가 넘는다
  return rows[i]['stck_clpr'] > max(r['stck_hgpr'] for r in rows[max(0, i - lookback):i])

def value_surge(rows: list[Row], i: int, window=B_WINDOW, days=B_VALUE_DAYS, ratio=B_VALUE_RATIO) -> bool:
  # 최근 days일 평균 거래대금 ≥ 상승 시작 전 days일 평균 × ratio
  recent = _mean([r['acml_tr_pbmn'] for r in rows[i - days + 1:i + 1]])
  before = _mean([r['acml_tr_pbmn'] for r in rows[max(0, i - window - days):i - window]])
  return recent >= before * ratio

def up_ratio_ok(rows: list[Row], i: int, window=B_WINDOW, min_ratio=B_MIN_UP_RATIO) -> bool:
  ups = sum(1 for prev, row in zip(rows[i - window:i], rows[i - window + 1:i + 1]) if row['stck_clpr'] > prev['stck_clpr'])
  return ups / window >= min_ratio

def has_split(rows: list[Row], i: int, window=B_WINDOW) -> bool:
  # 구간 안에 분할 · 병합이 있으면 상승률이 왜곡된다
  return any(is_split_day(prev, row) for prev, row in zip(rows[i - window:i], rows[i - window + 1:i + 1]))

def is_trend_day(rows: list[Row], i: int) -> bool:
  return (i >= B_WINDOW and gain_ok(rows, i) and new_high(rows, i) and up_ratio_ok(rows, i)
          and value_surge(rows, i) and not has_split(rows, i))

def start_index(rows: list[Row], first: int, window=B_WINDOW) -> int:
  # 추세 시작: 첫 조건일 앞 window거래일 중 종가가 가장 낮은 날
  return min(range(first - window, first + 1), key=lambda k: rows[k]['stck_clpr'])

def continues(rows: list[Row], group: list[int], i: int, gap=B_MERGE_GAP) -> bool:
  # 앞 조건일과 gap 이하로 가깝거나, 이번 조건일의 추세 시작이 앞 덩어리 안에 있으면(구간이 겹치면) 같은 추세
  return i - group[-1] <= gap or start_index(rows, i) <= group[-1]

def group_hits(rows: list[Row], hits: list[int], gap=B_MERGE_GAP) -> list[list[int]]:
  # 조건일 번호를 같은 추세끼리 덩어리로 나눈다
  groups: list[list[int]] = []
  for i in hits:
    if groups and continues(rows, groups[-1], i, gap):
      groups[-1].append(i)
    else:
      groups.append([i])
  return groups

def to_trend(code: str, rows: list[Row], group: list[int], top=B_TOP_VALUE_DAYS) -> Trend:
  first, last = group[0], group[-1]
  start = start_index(rows, first)
  span = rows[start:last + 1]
  top_days = sorted(span, key=lambda r: -r['acml_tr_pbmn'])[:top]
  return Trend(
    code, rows[start]['stck_bsop_date'], rows[first]['stck_bsop_date'], rows[last]['stck_bsop_date'],
    rows[last]['stck_clpr'] / rows[start]['stck_clpr'] - 1,
    tuple(sorted(r['stck_bsop_date'] for r in top_days)),
  )

def trends(code: str, rows: list[Row], since: date) -> list[Trend]:
  # 거래정지 봉은 빼고 본다. since 이후(포함)에 조건에 맞은 날이 있는 추세만
  clean = drop_halted(rows)
  hits = [i for i in range(len(clean)) if clean[i]['stck_bsop_date'] >= since and is_trend_day(clean, i)]
  return [to_trend(code, clean, g) for g in group_hits(clean, hits)]
