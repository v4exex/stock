# 유니버스 전 종목의 후보를 출력한다 (DB는 읽기만 함)
#   uv run python -m screening.cli        확정 일봉 기준 "내일 후보" (장 마감 후 일봉을 받은 뒤)
#   uv run python -m screening.cli --now  장중 현재가 기준 후보 (오늘 봉은 저장하지 않고 버린다)
#   --messages 를 붙이면 텔레그램 알림 글자와 버튼을 미리 보여 준다 (보내지는 않는다)
import sys

from config import settings
from screening.service import Screened, screen_confirmed, screen_live
from bot.messages import build_messages

def line(f: dict) -> str:
  c = f['candidate']
  below = ' [이미 매수가 아래]' if c.below else ''
  return (f'{f["code"]} {f["name"]} 종가 {f["close"]:,} · 선 {c.lower:,}(상단 {c.upper:,}) · 예약가 {c.zone_price:,}'
          f' · 거리 {c.distance:.1%} · 시총 {f["market_cap"]:,}억 · 1,500억 {f["big_volume_days"]}회 · 상단 터치 {f["days_since_touch"]}일 전{below}')

def show_messages(result: Screened, live: bool) -> None:
  for message in build_messages(result.found, result.as_of, live, capital=settings.TOTAL_CAPITAL, excluded=result.excluded):
    print('-' * 40)
    print(message.text)
    for row in message.buttons:
      print('  ' + '  '.join(f'[{b.text}]' for b in row))

def show(result: Screened, live: bool = False) -> None:
  if '--messages' in sys.argv:
    return show_messages(result, live)
  title = (f'장중 현재가 기준 {result.as_of} (확정 아님, 받은 종목 {result.fetched}개 · 실패 {result.failed}개)'
           if live else f'기준일 {result.as_of}')
  print(f'{title} · 유니버스 {len(result.universe)}개 · 후보 {len(result.found)}개 (수급 필터로 {result.excluded}개 제외)')
  print('이 기법의 조건에 맞는 종목이며, 상승을 보장하지 않습니다')
  for f in result.found:
    print(' ', line(f))

if __name__ == '__main__':
  if '--now' in sys.argv:
    result = screen_live()
    print('오늘 장중 데이터가 없습니다 (휴장이거나 장 시작 전)') if result is None else show(result, live=True)
  else:
    show(screen_confirmed())
