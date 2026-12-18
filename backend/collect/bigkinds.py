# 빅카인즈 엑셀을 읽어 제목에 국내 종목이 나온 기사만 news(출처 bigkinds)에 넣는다 (spec/06 "빅카인즈 임포터")
# 사용: uv run python -m collect.bigkinds              → backend/data/bigkinds/inbox/의 .xlsx 모두 (옮기지는 않는다)
#       uv run python -m collect.bigkinds 파일.xlsx    → 그 파일만
#       --dry 를 붙이면 저장하지 않고 매핑 결과만 보여 준다
# 같은 파일을 다시 넣어도 중복되지 않는다 (source, source_id, 종목코드가 같으면 덮어쓴다)
from collections import Counter
from pathlib import Path
import sys

from sqlalchemy.orm import Session

from bigkinds.excel import read_xlsx
from bigkinds.match import by_length, find_codes, listed_names, orgs_of
from bigkinds.rows import to_news_rows
from collect.news_store import save_news
from database import engine
from kis.universe import TAIL, download_master, parse_master

DATA_DIR = Path(__file__).resolve().parent.parent / 'data' / 'bigkinds'
INBOX = DATA_DIR / 'inbox'   # 새로 받은 엑셀. 서버에서는 server/weekly_bigkinds.sh가 넣은 뒤 processed/로 옮긴다

def target_files(args: list[str]) -> list[Path]:
  files = [Path(a) for a in args if not a.startswith('--')]
  return files or sorted(INBOX.glob('*.xlsx'))

def load_names() -> dict[str, str]:
  # 국내 전 종목 {이름: 코드} (한투 마스터 파일, 보통주 · 스팩 제외)
  return listed_names([s for m in TAIL for s in parse_master(download_master(m), m)])

def map_rows(items: list[dict], names: dict[str, str]) -> list[dict]:
  ordered = by_length(names)
  return [row for item in items
          for row in to_news_rows(item, find_codes(item.get('제목', ''), ordered, orgs_of(item.get('기관', ''))))]

def show(path: Path, items: list[dict], rows: list[dict], names: dict[str, str]) -> None:
  code_name = {}
  for n, c in names.items():
    code_name.setdefault(c, n)   # 정식명이 먼저 들어 있다 (줄임말은 뒤에)
  articles = len({r['source_id'] for r in rows})
  print(f'{path.name}: 기사 {len(items):,}건 중 종목이 나온 기사 {articles:,}건 · 저장할 줄(기사×종목) {len(rows):,}줄 · 종목 {len({r["stck_shrn_iscd"] for r in rows}):,}개')
  top = Counter(r['stck_shrn_iscd'] for r in rows).most_common(15)
  print('  기사 많은 종목:', ', '.join(f'{code_name[c]} {n}' for c, n in top))

def import_file(path: Path, names: dict[str, str], dry: bool) -> int:
  items = read_xlsx(path)
  rows = map_rows(items, names)
  show(path, items, rows, names)
  if dry:
    return 0
  with Session(engine) as session, session.begin():
    return save_news(session, rows)

if __name__ == '__main__':
  dry = '--dry' in sys.argv
  files = target_files(sys.argv[1:])
  if not files:
    sys.exit(f'엑셀 파일이 없습니다: {INBOX}')
  names = load_names()
  print(f'국내 종목 {len(names):,}개로 매핑합니다' + (' (저장하지 않음)' if dry else ''))
  saved = sum(import_file(f, names, dry) for f in files)
  print('끝.' + ('' if dry else f' 저장 {saved:,}줄'))
