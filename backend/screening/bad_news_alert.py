# 후보 알림에 붙일 최근 악재 공시를 DB에서 읽어 후보 딕셔너리에 넣는다 (읽기만 함)
# 전략 규칙이 아니라 경고용이다: 사람이 보고 판단한다 (15-3절). 공시는 collect.disclosure를 돌린 만큼만 들어 있다
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from database import engine
from models import Disclosure
from rn.config import BAD_NEWS_WINDOW_DAYS
from screening.bad_news import recent_bad_news

def load_recent_titles(codes: list[str], as_of: date, window: int) -> dict[str, list[tuple[date, str]]]:
  query = select(Disclosure.iscd1, Disclosure.data_dt, Disclosure.hts_pbnt_titl_cntt).where(
    Disclosure.iscd1.in_(codes), Disclosure.data_dt >= as_of - timedelta(days=window), Disclosure.data_dt <= as_of)
  titles: dict[str, list[tuple[date, str]]] = {}
  with Session(engine) as session:
    for code, day, title in session.execute(query):
      titles.setdefault(code, []).append((day, title))
  return titles

def attach_bad_news(found: list[dict], titles: dict[str, list[tuple[date, str]]], as_of: date, window: int = BAD_NEWS_WINDOW_DAYS) -> list[dict]:
  # 후보마다 'bad_news'(최근 악재 공시 목록, 없으면 빈 목록)를 더한 새 딕셔너리들
  return [{**f, 'bad_news': recent_bad_news(titles.get(f['code'], []), as_of, window)} for f in found]

def with_bad_news(found: list[dict], as_of: date, window: int = BAD_NEWS_WINDOW_DAYS) -> list[dict]:
  if not found:
    return found
  return attach_bad_news(found, load_recent_titles([f['code'] for f in found], as_of, window), as_of, window)
