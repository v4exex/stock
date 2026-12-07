from datetime import date
from decimal import Decimal

from sqlalchemy import BigInteger, Date, Integer, Numeric, String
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
