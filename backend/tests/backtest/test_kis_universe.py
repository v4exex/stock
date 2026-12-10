# DB 없이: 빠른 유니버스 필터가 기존 rn/universe_at.apply_universe와 같은 결과를 내는지 확인한다
from datetime import date, timedelta

from backtest.kis_strategies.universe import passes_universe
from rn.config import VOLUME_THRESHOLD
from rn.fill import Entry
from rn.portfolio import Candidate
from rn.universe_at import apply_universe

D0 = date(2023, 1, 2)

def make_rows() -> list[dict]:
  rows = []
  for i in range(900):
    close = 600 + i * 2 if i < 450 else 1500 - (i - 450)   # 올랐다가 내려오며 가격 · 시총 기준을 오간다
    big = i in (100, 101, 700)                              # 거래대금 1,500억 이상인 날
    rows.append({'stck_bsop_date': D0 + timedelta(days=i), 'stck_clpr': close, 'acml_tr_pbmn': VOLUME_THRESHOLD if big else 1})
  return rows

def test_matches_apply_universe_on_every_day_for_each_market_cap():
  rows = make_rows()
  for cap_now in (500, 4_000, 20_000, 150_000):
    flags = passes_universe(cap_now, rows)
    for i in range(1, len(rows), 7):
      day = rows[i]['stck_bsop_date']
      cand = Candidate('A', Entry(day + timedelta(days=1), 1, 1, 1, 1), rows[i], rows)   # apply_universe는 체결일 전날(= 신호일)을 본다
      kept = apply_universe([cand], {'A': cap_now})
      assert flags[i] == bool(kept), (cap_now, day)

def test_empty_rows():
  assert passes_universe(5_000, []) == []
