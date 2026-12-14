# 네트워크 없이: 모의투자 TR ID 변환 · 접속 정보 선택 · 세션 선택 · 주문 안전장치의 mock 허용만 확인한다
from datetime import date

import pytest

from config import settings
from kis import client
from kis.client import KIS_BASE_URL, KIS_MOCK_BASE_URL, mock_tr_id, profile
from kis.order_guard import check_order
from kis.session import trading_session

@pytest.mark.parametrize('real, mock', [('TTTC0012U', 'VTTC0012U'), ('TTTC0081R', 'VTTC0081R'), ('TTTC8434R', 'VTTC8434R'), ('FHKST01010100', 'FHKST01010100')])
def test_mock_tr_id_swaps_leading_t_only(real, mock):
  assert mock_tr_id(real) == mock

def test_real_profile_uses_real_url_and_keys():
  p = profile(False)
  assert p.base_url == KIS_BASE_URL and p.app_key == settings.KIS_APP_KEY and p.token_path == client.TOKEN_PATH

def test_mock_profile_uses_mock_url_keys_and_own_token_file(monkeypatch):
  monkeypatch.setattr(settings, 'KIS_MOCK_APP_KEY', 'mk')
  monkeypatch.setattr(settings, 'KIS_MOCK_APP_SECRET', 'ms')
  p = profile(True)
  assert p.base_url == KIS_MOCK_BASE_URL and (p.app_key, p.app_secret) == ('mk', 'ms') and p.token_path == client.MOCK_TOKEN_PATH != client.TOKEN_PATH

def test_mock_profile_without_keys_fails_in_korean(monkeypatch):
  monkeypatch.setattr(settings, 'KIS_MOCK_APP_KEY', None)
  with pytest.raises(ValueError, match='KIS_MOCK_APP_KEY'):
    profile(True)

def test_session_follows_trading_mode(monkeypatch):
  monkeypatch.setattr(settings, 'KIS_MOCK_ACCOUNT_NO', '50000000-01')
  assert trading_session('mock').label == '모의투자' and trading_session('mock').account_no == '50000000-01'
  assert trading_session('live').label == '실전' and trading_session('off').label == '실전'

def test_mock_session_sends_mock_flag(monkeypatch):
  seen = []
  monkeypatch.setattr('kis.session.kis_post', lambda path, tr_id, body, mock=False: seen.append(mock) or {})
  trading_session('mock').post('/p', 'TTTC0012U', {})
  assert seen == [True]

def test_guard_allows_mock_and_still_blocks_off():
  args = dict(capital=1_000_000, amount=1000, key=('009410', date(2026, 12, 14), 'first'), today=date(2026, 12, 14), placed=set())
  assert check_order(mode='mock', **args) is None and check_order(mode='live', **args) is None
  assert '꺼져' in check_order(mode='off', **args)
