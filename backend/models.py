from datetime import date
from decimal import Decimal

from sqlalchemy import BigInteger, Date, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database import Base

# 테이블은 필요해질 때 여기에 추가한다

class DailyPrice(Base):
  # 종목별 일봉 (원주가). KIS 기간별시세 inquire_daily_itemchartprice, fid_org_adj_prc=1
  # 컬럼 이름 · 값은 API 응답 그대로 (rn기법.md 12절). 종목코드는 응답 output1의 stck_shrn_iscd
  __tablename__ = 'daily_prices'
  __table_args__ = {'comment': '종목별 일봉 (원주가: 당시 실제 거래된 가격). 기법과 상관없이 모두 함께 쓴다'}

  stck_shrn_iscd: Mapped[str] = mapped_column(String(12), primary_key=True, comment='주식 단축 종목코드 (예: 005930)')
  stck_bsop_date: Mapped[date] = mapped_column(Date, primary_key=True, comment='주식 영업 일자')
  stck_oprc: Mapped[int] = mapped_column(Integer, comment='주식 시가 (원)')
  stck_hgpr: Mapped[int] = mapped_column(Integer, comment='주식 최고가 (원)')
  stck_lwpr: Mapped[int] = mapped_column(Integer, comment='주식 최저가 (원)')
  stck_clpr: Mapped[int] = mapped_column(Integer, comment='주식 종가 (원)')
  acml_vol: Mapped[int] = mapped_column(BigInteger, comment='누적 거래량 (주). 거래정지일은 0')
  acml_tr_pbmn: Mapped[int] = mapped_column(BigInteger, comment='누적 거래 대금 (원)')
  prdy_vrss: Mapped[int | None] = mapped_column(Integer, comment='전일 대비 (원). 그날 기준가 기준이라 분할일에는 전날 종가와 맞지 않는다 (분할 감지에 쓴다)')
  prdy_vrss_sign: Mapped[str | None] = mapped_column(String(1), comment='전일 대비 부호 (1:상한 2:상승 3:보합 4:하한 5:하락)')
  flng_cls_code: Mapped[str | None] = mapped_column(String(2), comment='락 구분 코드 (00:해당없음 01:권리락 02:배당락 03:분배락 04:권배락 05:중간(분기)배당락 06:권리중간배당락 07:권리분기배당락)')
  prtt_rate: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), comment='분할 비율')
  mod_yn: Mapped[str | None] = mapped_column(String(1), comment='분할 변경 여부 (Y/N)')
  revl_issu_reas: Mapped[str | None] = mapped_column(String(2), comment='재평가 사유 코드. 해당 없으면 빈 값')

class IndexDailyPrice(Base):
  # 업종 지수 일봉. KIS 국내주식업종기간별시세 inquire_daily_indexchartprice
  # 컬럼 이름 · 값은 API 응답 그대로. 업종 코드는 응답 output1의 bstp_cls_code (output2에는 없다)
  __tablename__ = 'index_daily_prices'
  __table_args__ = {'comment': '업종 지수 일봉 (코스피 · 코스닥 · 코스피200). 시장 상황 판단 · 벤치마크용. 기법과 상관없이 모두 함께 쓴다'}

  bstp_cls_code: Mapped[str] = mapped_column(String(4), primary_key=True, comment='업종 구분 코드 (0001:코스피 종합, 1001:코스닥 종합, 2001:코스피200)')
  stck_bsop_date: Mapped[date] = mapped_column(Date, primary_key=True, comment='주식 영업 일자')
  bstp_nmix_oprc: Mapped[Decimal] = mapped_column(Numeric(12, 2), comment='업종 지수 시가')
  bstp_nmix_hgpr: Mapped[Decimal] = mapped_column(Numeric(12, 2), comment='업종 지수 최고가')
  bstp_nmix_lwpr: Mapped[Decimal] = mapped_column(Numeric(12, 2), comment='업종 지수 최저가')
  bstp_nmix_prpr: Mapped[Decimal] = mapped_column(Numeric(12, 2), comment='업종 지수 현재가 (일봉에서는 종가)')
  acml_vol: Mapped[int] = mapped_column(BigInteger, comment='누적 거래량 (API 값 그대로)')
  acml_tr_pbmn: Mapped[int] = mapped_column(BigInteger, comment='누적 거래 대금 (API 값 그대로. 코스피 2020-12-30 값 17,928,854로 보아 백만 원 단위로 보인다)')
  mod_yn: Mapped[str | None] = mapped_column(String(1), comment='변경 여부 (Y/N)')

class InvestorDailyTrade(Base):
  # 종목별 투자자 순매수 일별. KIS 종목별 투자자매매동향(일별) investor_trade_by_stock_daily, TR FHPTJ04160001
  # 컬럼 이름 · 값은 API 응답 그대로 (외국인 · 기관계 · 개인의 수량과 대금 6개만 저장한다). 종목코드는 요청한 코드를 stck_shrn_iscd로 붙인다
  # 여섯 값이 모두 0인 날(상장 전 · 거래정지 · 미제공)은 저장하지 않는다. 없는 날은 수급 0으로 본다
  __tablename__ = 'investor_daily_trades'
  __table_args__ = {'comment': '종목별 투자자 순매수 일별 (외국인 · 기관계 · 개인, 수량 · 대금). 수급 필터 · 백테스트용. 기법과 상관없이 모두 함께 쓴다'}

  stck_shrn_iscd: Mapped[str] = mapped_column(String(12), primary_key=True, comment='주식 단축 종목코드 (예: 005930)')
  stck_bsop_date: Mapped[date] = mapped_column(Date, primary_key=True, comment='주식 영업 일자')
  frgn_ntby_qty: Mapped[int] = mapped_column(BigInteger, comment='외국인 순매수 수량 (주). 순매도면 음수')
  orgn_ntby_qty: Mapped[int] = mapped_column(BigInteger, comment='기관계 순매수 수량 (주). 순매도면 음수')
  prsn_ntby_qty: Mapped[int] = mapped_column(BigInteger, comment='개인 순매수 수량 (주). 순매도면 음수')
  frgn_ntby_tr_pbmn: Mapped[int] = mapped_column(BigInteger, comment='외국인 순매수 거래 대금 (API 값 그대로. 삼성전자 2026-12-09 값으로 보아 백만 원 단위)')
  orgn_ntby_tr_pbmn: Mapped[int] = mapped_column(BigInteger, comment='기관계 순매수 거래 대금 (API 값 그대로, 백만 원 단위)')
  prsn_ntby_tr_pbmn: Mapped[int] = mapped_column(BigInteger, comment='개인 순매수 거래 대금 (API 값 그대로, 백만 원 단위)')

class Disclosure(Base):
  # 종목별 거래소 공시 제목. KIS 종합 시황/공시(제목) news_title, 뉴스 제공 업체 코드 F(거래소 공시)만 받는다
  # 컬럼 이름 · 값은 API 응답 그대로. 본문은 없고 제목뿐이다. 악재 공시 판정(유상증자 · 회생절차 등)에 쓴다
  __tablename__ = 'disclosures'
  __table_args__ = {'comment': '종목별 거래소 공시 제목 (2020년 이후). 악재 공시 필터 · 알림용. 기법과 상관없이 모두 함께 쓴다'}

  cntt_usiq_srno: Mapped[str] = mapped_column(String(20), primary_key=True, comment='콘텐츠 사용자 일련번호 (공시 하나의 고유 번호)')
  iscd1: Mapped[str] = mapped_column(String(12), primary_key=True, comment='종목코드 1 (조회한 종목)')
  news_ofer_entp_code: Mapped[str] = mapped_column(String(2), comment='뉴스 제공 업체 코드 (F: 거래소 공시)')
  data_dt: Mapped[date] = mapped_column(Date, comment='작성 일자')
  data_tm: Mapped[str] = mapped_column(String(6), comment='작성 시간 (HHMMSS)')
  hts_pbnt_titl_cntt: Mapped[str] = mapped_column(Text, comment='HTS 공시 제목 내용')
  news_lrdv_code: Mapped[str | None] = mapped_column(String(4), comment='뉴스 대구분 코드 (거래소 공시에서 01 · 02 · 03 · 04 · 10을 확인했다)')
  dorg: Mapped[str | None] = mapped_column(String(40), comment='자료원 (거래소 공시)')
