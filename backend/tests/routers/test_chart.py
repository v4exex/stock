# /api/chart/{code}: 일봉 · RN 후보 선 · 사다리. DB · 한투 없음 (load_daily · stock_names를 바꿔 끼운다)
from datetime import date, timedelta

from fastapi.testclient import TestClient

import routers.chart as chart
from deps import get_db
from main import app
from tests.routers.auth_helpers import auth_header, use_test_auth

client = TestClient(app)
START = date(2026, 1, 1)

def rows_of(bars):
  # (고가, 저가, 종가) → 일봉 행. 시가는 종가와 같게
  out, prev = [], None
  for i, (high, low, close) in enumerate(bars):
    out.append({'stck_shrn_iscd': '009150', 'stck_bsop_date': START + timedelta(days=i), 'stck_oprc': close, 'stck_hgpr': high,
                'stck_lwpr': low, 'stck_clpr': close, 'acml_vol': 1000, 'acml_tr_pbmn': close * 1000, 'prdy_vrss': 0 if prev is None else close - prev})
    prev = close
  return out

# 100,000선 -4% 터치 뒤 83,000으로 → 75,000선 후보, 예약가 78,000
FALLING = rows_of([(97000, 90000, 95000), (90000, 82000, 83000)])

def test_chart_has_rows_rn_candidate_and_ladder():
  c = chart.chart_of('009150', FALLING, days=250)
  assert [r['stck_bsop_date'] for r in c['rows']] == ['2026-01-01', '2026-01-02']
  assert set(c['rows'][0]) == set(chart.ROW_FIELDS)
  assert (c['rn']['lower'], c['rn']['upper'], c['rn']['zone_price'], c['rn']['second_price']) == (75000, 100000, 78000, 62400)
  assert c['ladder'][0] == 1000 and c['ladder'][-1] == 750000 and 100000 in c['ladder']   # 1,000원 ~ 최고가(97,000) × 10 안의 RN선 후보 전부
  wide = chart.chart_of('009150', rows_of([(160000, 140000, 150000), (110000, 70000, 80000)]), days=250)
  assert wide['ladder'][-1] == 1500000   # 최고가 160,000 × 10 이하

def test_days_keeps_only_recent_rows_but_rn_uses_all():
  c = chart.chart_of('009150', FALLING, days=1)
  assert len(c['rows']) == 1 and c['rn']['lower'] == 75000

def test_no_candidate_is_none():
  assert chart.chart_of('009150', rows_of([(90000, 85000, 86000), (88000, 84000, 87000)]), days=250)['rn'] is None

def test_endpoint_needs_login_and_checks_code(monkeypatch):
  use_test_auth(monkeypatch)
  app.dependency_overrides[get_db] = lambda: None
  monkeypatch.setattr(chart, 'load_daily', lambda db, code: FALLING if code == '009150' else [])
  monkeypatch.setattr(chart, 'name_of', lambda code: '삼성전기')
  monkeypatch.setattr(chart, 'market_of', lambda code: None)   # 지수는 따로 시험한다 (DB 없음)
  try:
    ok = client.get('/api/chart/009150', headers=auth_header('guest'))
    assert ok.status_code == 200 and ok.json()['name'] == '삼성전기' and ok.json()['index'] is None
    assert client.get('/api/chart/009150').status_code == 401
    assert client.get('/api/chart/abc', headers=auth_header('admin')).status_code == 400
    missing = client.get('/api/chart/000000', headers=auth_header('admin'))
    assert missing.status_code == 404 and '일봉이 없습니다' in missing.json()['detail']
  finally:
    app.dependency_overrides.clear()

def test_index_chart_follows_market_and_chart_period(monkeypatch):
  asked = []
  def fake_load(db, index_code, start, end):
    asked.append((index_code, start.isoformat(), end.isoformat()))
    return [{'stck_bsop_date': '2026-01-01', 'bstp_nmix_prpr': 850.5}]
  monkeypatch.setattr(chart, 'load_index', fake_load)
  rows = chart.chart_of('009150', FALLING, days=250)['rows']
  monkeypatch.setattr(chart, 'market_of', lambda code: 'kosdaq')
  assert chart.index_chart(None, '009150', rows) == {'code': '1001', 'name': '코스닥', 'rows': [{'stck_bsop_date': '2026-01-01', 'bstp_nmix_prpr': 850.5}]}
  assert asked == [('1001', '2026-01-01', '2026-01-02')]
  monkeypatch.setattr(chart, 'market_of', lambda code: 'kospi')
  assert chart.index_chart(None, '009150', rows)['name'] == '코스피'

def test_index_chart_none_without_market_or_rows(monkeypatch):
  monkeypatch.setattr(chart, 'load_index', lambda db, index_code, start, end: [])
  monkeypatch.setattr(chart, 'market_of', lambda code: None)
  assert chart.index_chart(None, '009150', [{'stck_bsop_date': '2026-01-01'}]) is None
  monkeypatch.setattr(chart, 'market_of', lambda code: 'kospi')
  assert chart.index_chart(None, '009150', [{'stck_bsop_date': '2026-01-01'}]) is None   # 지수 일봉이 없다
