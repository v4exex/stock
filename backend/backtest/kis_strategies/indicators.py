# 한투 open-trading-api 전략 예제용 지표 (비교 백테스트). 순수 함수, 외부 패키지 없이 리스트로 계산한다
# 값이 아직 없는 자리(기간이 모자란 앞부분)는 None이다. 식은 원본 core/indicators.py를 따른다
from collections import deque
from math import sqrt

Values = list[float | None]

def sma(values: list[float], n: int) -> Values:
  # n일 단순 이동평균
  out: Values = [None] * len(values)
  total = 0.0
  for i, v in enumerate(values):
    total += v
    if i >= n:
      total -= values[i - n]
    if i >= n - 1:
      out[i] = total / n
  return out

def pct_change(values: list[float], n: int = 1) -> Values:
  # n일 전 대비 변화율(소수). 0.05 = 5%
  return [values[i] / values[i - n] - 1 if i >= n and values[i - n] else None for i in range(len(values))]

def rolling_std(values: Values, n: int) -> Values:
  # 표본 표준편차(pandas 기본, ddof=1). 창 안에 None이 있으면 None
  out: Values = [None] * len(values)
  for i in range(n - 1, len(values)):
    window = values[i - n + 1:i + 1]
    if None in window:
      continue
    mean = sum(window) / n
    out[i] = sqrt(sum((v - mean) ** 2 for v in window) / (n - 1))
  return out

def prior_max(values: list[float], n: int) -> Values:
  # 오늘을 뺀 직전 n일의 최대값 (단조 큐라 선형 시간)
  out: Values = [None] * len(values)
  window: deque[int] = deque()
  for i, v in enumerate(values):
    while window and window[0] < i - n:
      window.popleft()
    if i >= n:
      out[i] = values[window[0]]
    while window and values[window[-1]] <= v:
      window.pop()
    window.append(i)
  return out

def disparity(closes: list[float], n: int) -> Values:
  # 이격도 = 종가 ÷ n일 이동평균 × 100
  return [c / m * 100 if m else None for c, m in zip(closes, sma(closes, n))]

def streak(closes: list[float], up: bool) -> list[int]:
  # 그날까지 이어진 연속 상승(up) 또는 하락 일수
  out, run = [0] * len(closes), 0
  for i in range(1, len(closes)):
    moved = closes[i] > closes[i - 1] if up else closes[i] < closes[i - 1]
    run = run + 1 if moved else 0
    out[i] = run
  return out

def strong_close_ratio(highs: list[float], lows: list[float], closes: list[float]) -> list[float]:
  # (종가 - 저가) ÷ (고가 - 저가). 고가 = 저가이면 0.5
  return [0.5 if h == l else (c - l) / (h - l) for h, l, c in zip(highs, lows, closes)]

def cross_above(a: Values, b: Values) -> list[bool]:
  # a가 b를 아래에서 위로 뚫은 날 (전날 a <= b, 오늘 a > b)
  return [i > 0 and None not in (a[i], b[i], a[i - 1], b[i - 1]) and a[i - 1] <= b[i - 1] and a[i] > b[i] for i in range(len(a))]

def cross_below(a: Values, b: Values) -> list[bool]:
  return cross_above(b, a)

def where(values: Values, test) -> list[bool]:
  # None이 아닌 값 중 test를 통과한 자리만 True
  return [v is not None and test(v) for v in values]

def both(a: list[bool], b: list[bool]) -> list[bool]:
  return [x and y for x, y in zip(a, b)]
