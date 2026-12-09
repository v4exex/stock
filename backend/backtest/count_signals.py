# DB 일봉 전 종목에 scan()을 돌려 신호(체결 가정일)가 몇 건 나오는지 센다 (읽기만 함). 백테스트 표본 크기 확인용
# 사용: uv run python -m backtest.backtest/count_signals
from collections import Counter

from sqlalchemy.orm import Session

from backtest.check_splits import load_rows
from database import engine
from rn.state import Signal
from screening.screener import _usable_rows, to_candles
from rn.state import scan

def signals_of(rows: list[dict], max_days: int | None = None) -> list[Signal]:
  # 마지막 분할일 이후 일봉으로 신호를 구하고, 분할일 하루의 신호는 뺀다 (screen_stock과 같은 처리)
  usable, split_day = _usable_rows(rows)
  if not usable:
    return []
  signals, _ = scan(to_candles(usable), max_days=max_days)
  return [s for s in signals if s.date != split_day]

def by_year(signals_by_code: dict[str, list[Signal]]) -> Counter:
  return Counter(s.date.year for sigs in signals_by_code.values() for s in sigs)

def summary_lines(signals_by_code: dict[str, list[Signal]]) -> list[str]:
  total = sum(map(len, signals_by_code.values()))
  with_signal = {c: s for c, s in signals_by_code.items() if s}
  per_stock = sorted(len(s) for s in with_signal.values())
  lines = [f'종목 {len(signals_by_code)}개 중 신호가 있는 종목 {len(with_signal)}개, 신호 총 {total}건']
  if per_stock:
    lines.append(f'신호 있는 종목의 건수 최소/중앙/최대: {per_stock[0]} / {per_stock[len(per_stock) // 2]} / {per_stock[-1]}')
  lines += [f'  {year}년: {n}건' for year, n in sorted(by_year(signals_by_code).items())]
  return lines

if __name__ == '__main__':
  with Session(engine) as session:
    data = load_rows(session)
  result = {code: signals_of(rows) for code, rows in data.items()}
  print('\n'.join(summary_lines(result)))
