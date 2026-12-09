# KIS 종목 마스터 파일(kospi_code.mst · kosdaq_code.mst)에서 RN 유니버스 후보를 고른다
# 조건: 보통주(ST) · 코드 끝자리 0 · 시가총액 3,000억 이상 · 기준가 1,000원 초과 (거래대금 조건은 일봉을 받은 뒤 적용)
import io
import zipfile

import httpx

MASTER_URL = 'https://new.real.download.dws.co.kr/common/master/{market}_code.mst.zip'
# 시장별 (고정폭 꼬리 길이, 꼬리 끝에서 기준가 9바이트 시작까지의 거리)
TAIL = {'kospi': (228, 186), 'kosdaq': (222, 185)}
MIN_MARKET_CAP = 3000  # 억 원
MIN_PRICE = 1000
BIG_MARKET_CAP = 100000  # 10조 (1순위 대형주)

def _number(raw: bytes) -> int:
  return int(raw.decode('ascii', 'ignore').strip() or 0)

def parse_line(raw: bytes, market: str) -> dict:
  tail_len, base_from_end = TAIL[market]
  head, tail = raw[:-tail_len], raw[-tail_len:]
  return {
    'code': head[:9].decode('ascii').strip(),
    'name': head[21:].decode('cp949', 'ignore').strip(),
    'group': tail.lstrip()[:2].decode('ascii', 'ignore'),
    'base_price': _number(raw[-base_from_end:-base_from_end + 9]),
    'market_cap': _number(raw[-15:-6]),
    'market': market,
  }

def parse_master(data: bytes, market: str) -> list[dict]:
  return [parse_line(line, market) for line in data.splitlines() if line.strip()]

def is_candidate(stock: dict) -> bool:
  return (
    stock['group'] == 'ST'
    and stock['code'].endswith('0')
    and stock['market_cap'] >= MIN_MARKET_CAP
    and stock['base_price'] > MIN_PRICE
  )

def select_candidates(stocks: list[dict], exclude: set[str] = frozenset()) -> list[dict]:
  picked = [s for s in stocks if is_candidate(s) and s['code'] not in exclude]
  return sorted(picked, key=lambda s: -s['market_cap'])

def download_master(market: str) -> bytes:
  res = httpx.get(MASTER_URL.format(market=market), timeout=30, follow_redirects=True)
  res.raise_for_status()
  with zipfile.ZipFile(io.BytesIO(res.content)) as z:
    return z.read(f'{market}_code.mst')

def load_candidates(exclude: set[str] = frozenset()) -> list[dict]:
  stocks = [s for m in TAIL for s in parse_master(download_master(m), m)]
  return select_candidates(stocks, exclude)
