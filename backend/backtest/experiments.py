# 백테스트 조건 비교(보유일 · 익절 방식 · 종목 수 · 원금 · 연도별 · 앞뒤 구간)를 돌려 출력한다 (읽기만 함)
# 사용: uv run python -m backtest.experiments [시드 수]   (기본 15). 유니버스 필터(신호일 전날 기준)를 적용한 신호를 쓴다
import sys
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from backtest.portfolio import build_candidates, series_and_days
from backtest.check_splits import load_rows
from database import engine
from kis.universe import load_candidates
from rn.experiments import Config, evaluate, evaluation_line, split_by_date, yearly_line
from rn.universe_at import apply_universe

TWO_STEPS = (Decimal('0.10'), Decimal('0.20'))   # +10% · +20%에 각 1/2 (9절 비교용)
SPLIT_DATE = date(2023, 7, 1)                    # 앞 · 뒤 구간을 나누는 날 (약 3.5년씩)

def variants(mode: str) -> list[tuple[str, Config]]:
  base = Config(mode=mode, max_positions=3, hold_days=90)   # 예전 기준(9절 초기 설정). 현재 설정값(5종목 · 60일)과 따로 고정한다
  return [
    ('기준(90일·3분할·3종목·900만)', base),
    ('1. 보유 60일', base._replace(hold_days=60)),
    ('2. 익절 +10%/+20%', base._replace(steps=TWO_STEPS)),
    ('3. 5종목', base._replace(max_positions=5)),
    ('3. 7종목', base._replace(max_positions=7)),
    ('8. 원금 3,000만', base._replace(capital=30_000_000)),
    ('8. 원금 9,000만', base._replace(capital=90_000_000)),
  ]

if __name__ == '__main__':
  seeds = range(int(sys.argv[1]) if len(sys.argv) > 1 else 15)
  with Session(engine) as session:
    all_candidates = build_candidates(load_rows(session))
  series, days = series_and_days(all_candidates)
  candidates = apply_universe(all_candidates, {s['code']: s['market_cap'] for s in load_candidates()})
  print(f'유니버스 필터 후 신호 {len(candidates)}건, 무작위 선택 {len(seeds)}회 (수수료 · 세금 반영)')
  for mode in 'ABC':
    print(f'\n══ 가정 {mode} ══')
    for label, cfg in variants(mode):
      print(evaluation_line(label, evaluate(candidates, series, days, cfg, seeds)), flush=True)
    base = Config(mode=mode, max_positions=3, hold_days=90)
    print(yearly_line('연도별(기준)', evaluate(candidates, series, days, base, seeds)), flush=True)
    for name, part in zip(('앞 구간', '뒤 구간'), split_by_date(candidates, SPLIT_DATE)):
      print(evaluation_line(f'7. {name}({len(part)}건)', evaluate(part, series, days, base, seeds)), flush=True)
