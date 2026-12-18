from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Boolean, Date, DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer, Numeric, String, Text, UniqueConstraint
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

class NewsTitle(Base):
  # 종목별 뉴스 기사 제목. disclosures와 같은 KIS 종합 시황/공시(제목) news_title을 뉴스 제공 업체 코드를 비워 조회하고 공시(F · G)는 뺀 것이다
  # 컬럼 이름 · 값은 API 응답 그대로. 본문은 없고 제목뿐이다. 한 기사에 종목이 여러 개 붙으면(iscd1~10) 조회한 종목마다 한 줄씩 생긴다
  __tablename__ = 'news_titles'
  __table_args__ = {'comment': '종목별 뉴스 기사 제목 (공시 제외). 테마 · 키워드 · 상승 이유 요약용. 기법과 상관없이 모두 함께 쓴다'}

  cntt_usiq_srno: Mapped[str] = mapped_column(String(20), primary_key=True, comment='콘텐츠 사용자 일련번호 (기사 하나의 고유 번호)')
  iscd1: Mapped[str] = mapped_column(String(12), primary_key=True, comment='종목코드 1 (조회한 종목)')
  news_ofer_entp_code: Mapped[str] = mapped_column(String(2), comment='뉴스 제공 업체 코드 (2 한국경제 · 4 이데일리 · 5 머니투데이 · 6 연합뉴스 · 7 인포스탁 · 8 아시아경제 · 9 뉴스핌 · A 매일경제 · B 헤럴드경제 · C 파이낸셜 · D 이투데이 · V 조선경제i)')
  data_dt: Mapped[date] = mapped_column(Date, comment='작성 일자')
  data_tm: Mapped[str] = mapped_column(String(6), comment='작성 시간 (HHMMSS)')
  hts_pbnt_titl_cntt: Mapped[str] = mapped_column(Text, comment='HTS 공시 제목 내용 (기사 제목)')
  news_lrdv_code: Mapped[str | None] = mapped_column(String(8), comment='뉴스 대구분 코드 (H1 등)')
  dorg: Mapped[str | None] = mapped_column(String(40), comment='자료원 (언론사 이름)')

class NewsProvider(Base):
  # 뉴스 제공 업체(언론사). 한투 · 빅카인즈 기사가 함께 쓴다 (spec/06 "뉴스 테이블 합치기")
  # 띄어쓰기만 다른 이름(한투 '아시아 경제' · 빅카인즈 '아시아경제')은 한 줄로 본다 (collect/news_store.py의 name_key)
  __tablename__ = 'news_providers'
  __table_args__ = {'comment': '뉴스 제공 업체(언론사). news.provider_id가 가리킨다'}

  id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment='일련번호')
  name: Mapped[str] = mapped_column(String(40), unique=True, comment='언론사 이름 (처음 들어온 표기 그대로)')
  kis_code: Mapped[str | None] = mapped_column(String(2), comment='한투 뉴스 제공 업체 코드 news_ofer_entp_code (이데일리는 4 · O 두 개가 와서 많이 쓰인 4). 빅카인즈에만 있는 언론사는 비어 있다')

class News(Base):
  # 종목별 기사 제목: 한투 뉴스(news_title API) + 빅카인즈 엑셀 (spec/06 "뉴스 테이블 합치기", 사용자 결정 12-18)
  # 출처 두 곳을 합치는 테이블이라 컬럼 이름은 공통 이름을 쓴다(CLAUDE.md "API 이름 그대로"의 예외). 공시는 disclosures에 따로 있다
  # 기사 하나에 종목이 여럿이면 종목마다 한 줄. 같은 기사를 다시 받으면 (source, source_id, stck_shrn_iscd)로 덮어쓴다
  __tablename__ = 'news'
  __table_args__ = (
    UniqueConstraint('source', 'source_id', 'stck_shrn_iscd', name='uq_news_source_item'),
    Index('ix_news_code_date', 'stck_shrn_iscd', 'data_dt'),
    {'comment': '종목별 기사 제목 (한투 뉴스 + 빅카인즈). 테마 · 재료 · 상승 이유 요약용. 기법과 상관없이 모두 함께 쓴다'},
  )

  id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment='일련번호')
  source: Mapped[str] = mapped_column(String(10), comment='출처: kis(한투 뉴스) · bigkinds(빅카인즈 엑셀)')
  source_id: Mapped[str] = mapped_column(String(40), comment='출처의 기사 번호 (한투 cntt_usiq_srno · 빅카인즈 뉴스 식별자)')
  stck_shrn_iscd: Mapped[str] = mapped_column(String(12), comment='종목코드 (KRX 6자리. 한투는 조회한 종목, 빅카인즈는 제목에서 찾은 종목)')
  provider_id: Mapped[int | None] = mapped_column(ForeignKey('news_providers.id'), comment='언론사 (news_providers.id)')
  data_dt: Mapped[date] = mapped_column(Date, comment='작성 일자')
  data_tm: Mapped[str | None] = mapped_column(String(6), comment='작성 시간 (HHMMSS). 빅카인즈는 뉴스 식별자 가운데에서 꺼낸다')
  title: Mapped[str] = mapped_column(Text, comment='기사 제목')
  byline: Mapped[str | None] = mapped_column(String(200), comment='기고자 (빅카인즈만, 한투는 비어 있다)')
  url: Mapped[str | None] = mapped_column(Text, comment='원문 주소 (빅카인즈만, 한투는 비어 있다)')

class TradeExecution(Base):
  # 내 계좌의 체결 기록 (매수 · 매도, 봇 · MTS 모두). 증권사가 바뀌거나 여러 곳을 써도 매매 기록의 원본은 이 테이블이다 [사용자, 2026-12-18]
  # 증권사마다 필드 이름이 달라 공통 이름을 쓴다(CLAUDE.md "API 이름 그대로"의 예외, news와 같다). 지금은 한투(collect/executions.py)만 채운다
  # 어느 기법의 매매인지(strategy · how)는 수집할 때 붙인다. 사용자가 고친 값(how=manual)은 다시 수집해도 덮어쓰지 않는다
  __tablename__ = 'trade_executions'
  __table_args__ = (
    Index('ix_trade_executions_code_date', 'stck_shrn_iscd', 'ord_dt'),
    {'comment': '내 계좌 체결 기록 (증권사 공통). 차트 체결 마커 · 매매 복기 · 수익률용'},
  )

  broker: Mapped[str] = mapped_column(String(10), primary_key=True, comment='증권사: kis(한국투자증권). 다른 증권사는 쓰게 될 때 추가')
  account: Mapped[str] = mapped_column(String(10), primary_key=True, comment='계좌 별칭: live(실전) · paper(모의). 계좌번호는 저장하지 않는다')
  ord_dt: Mapped[date] = mapped_column(Date, primary_key=True, comment='주문 일자 (한투 ord_dt)')
  order_id: Mapped[str] = mapped_column(String(20), primary_key=True, comment='증권사 주문번호 (한투 odno)')
  ord_tmd: Mapped[str | None] = mapped_column(String(6), comment='주문 시각 HHMMSS (한투 ord_tmd)')
  stck_shrn_iscd: Mapped[str] = mapped_column(String(12), comment='종목코드 (한투 pdno)')
  name: Mapped[str | None] = mapped_column(String(100), comment='종목명 (한투 prdt_name)')
  side: Mapped[str] = mapped_column(String(4), comment='buy(매수) · sell(매도) (한투 sll_buy_dvsn_cd 02 · 01)')
  order_price: Mapped[int | None] = mapped_column(BigInteger, comment='주문 단가 (원, 한투 ord_unpr). 2차 예약 체결을 알아보는 데 쓴다')
  qty: Mapped[int] = mapped_column(BigInteger, comment='체결 수량 (주, 한투 tot_ccld_qty)')
  amount: Mapped[int] = mapped_column(BigInteger, comment='체결 금액 (원, 한투 tot_ccld_amt)')
  strategy: Mapped[str | None] = mapped_column(String(20), comment='어느 기법의 매매인가: rn · (나중에 다른 기법). 모르면 비어 있다')
  how: Mapped[str | None] = mapped_column(String(10), comment='기법을 어떻게 알았나: bot(봇 주문번호) · inferred(종목 · 날짜 · 가격으로 추정) · manual(사용자가 지정)')

class StrategyCandidate(Base):
  # 기법별 "마지막 알림 때의 후보 종목". 종목 화면의 기법 콤보박스가 읽는다 [사용자, 2026-12-18]
  # 후보를 새로 구하는 데 1~2분이 걸려 화면에서 구하지 않고, 봇이 후보 알림(08:40 · 10 · 12 · 14시)을 만들 때 그 결과로 이 기법의 줄을 통째로 덮어쓴다
  __tablename__ = 'strategy_candidates'
  __table_args__ = {'comment': '기법별 마지막 후보 알림 때의 후보 종목 (종목 화면 콤보박스용). 알림 때마다 그 기법의 줄 전체를 덮어쓴다'}

  strategy: Mapped[str] = mapped_column(String(20), primary_key=True, comment='기법: rn · (나중에 다른 기법)')
  stck_shrn_iscd: Mapped[str] = mapped_column(String(12), primary_key=True, comment='종목코드')
  name: Mapped[str] = mapped_column(String(100), comment='종목명')
  note: Mapped[str | None] = mapped_column(String(100), comment='콤보박스에 같이 보일 짧은 설명 (RN: 200,000선 · 매수가 208,000)')
  as_of: Mapped[date] = mapped_column(Date, comment='후보를 구한 기준일 (아침 알림은 직전 확정 일봉일, 장중 알림은 오늘)')
  source: Mapped[str] = mapped_column(String(10), comment='어느 알림에서: morning(아침) · live(장중)')
  computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), comment='후보를 구한 시각')

class Alert(Base):
  # 웹 알림 화면(/alerts)에 모아 볼 알림: 봇 · 서버가 텔레그램으로 보낸 것 중 "행동이 필요하거나 문제가 생긴 것"만 같은 글로 남긴다 [사용자, 2026-12-18]
  # 정상 완료(수집 · 백업 등)는 남기지 않는다(작업 로그 job_runs에 있다). 읽음은 브라우저가 마지막으로 본 id로 센다
  __tablename__ = 'alerts'
  __table_args__ = {'comment': '웹 알림 (후보 요약 · 체결 · 2차 예약 · 자동 취소 · 만기 · 실패). 텔레그램과 같은 글'}

  id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment='일련번호 (클수록 최근. 안 읽은 개수를 셀 때 쓴다)')
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), comment='보낸 시각')
  kind: Mapped[str] = mapped_column(String(20), comment='candidates(후보 요약) · trade(체결 · 2차 예약 · 자동 취소) · expiry(보유 만기) · failure(실패 · 경고)')
  text: Mapped[str] = mapped_column(Text, comment='텔레그램으로 보낸 글 그대로')
  link: Mapped[str | None] = mapped_column(String(100), comment='눌렀을 때 갈 화면 (예: /chart/005930 · /jobs · /). 없으면 이동 없음')

class RnEntry(Base):
  # RN존 1차 주문 기록: 1차 주문 한 건당 한 줄 (rn기법.md 12절). KIS가 모르는 정보(어느 선에서 샀는지 · 보유기간)와 낸 주문의 값을 남긴다
  # 컬럼 이름은 KIS 주문 요청 · 응답 이름 그대로(pdno · ord_dt · odno · ord_qty · ord_unpr). 이름이 없는 칸(account_type · as_of · rn_lower · rn_upper · zone_price · hold_days · filled_dt)만 우리 값이다
  # 1차 체결 사실(tot_ccld_qty · tot_ccld_amt)은 한 번 일어나면 바뀌지 않아 저장한다. 현재 보유수량 · 평가는 적지 않는다: 계좌 값은 KIS 조회(잔고조회)를 기준으로 한다
  __tablename__ = 'rn_entries'
  __table_args__ = {'comment': 'RN존 1차 주문 기록 (1차 주문 한 건당 한 줄). 2차 안내 · 만기 알림 · 중복 주문 방지 · 이미 진입한 종목 제외용'}

  ord_dt: Mapped[date] = mapped_column(Date, primary_key=True, comment='주문 일자 (KIS 주문일자)')
  odno: Mapped[str] = mapped_column(String(10), primary_key=True, comment='주문 번호 (KIS 응답 ODNO)')
  pdno: Mapped[str] = mapped_column(String(12), comment='상품 번호 = 종목코드 (예: 005930)')
  account_type: Mapped[str] = mapped_column(String(5), comment='계좌 구분 (live: 실전, paper: 모의)')
  as_of: Mapped[date] = mapped_column(Date, comment='주문의 근거가 된 알림 기준일. 같은 종목 · 같은 기준일 중복 주문을 막는 키')
  rn_lower: Mapped[int] = mapped_column(BigInteger, comment='RN선 L (원). 어느 선에서 샀는지')
  rn_upper: Mapped[int] = mapped_column(BigInteger, comment='RN선 L의 위쪽 선 U (원)')
  zone_price: Mapped[int] = mapped_column(BigInteger, comment='알림의 예약 매수가 L × 1.04 (원). 가격을 바꿔 주문해도 원래 값을 남긴다. 2차 매수가(× 0.8)의 기준')
  hold_days: Mapped[int] = mapped_column(Integer, comment='1차 주문 때 고른 보유기간 (달력일, 60 또는 90)')
  ord_qty: Mapped[int] = mapped_column(BigInteger, comment='주문 수량 (주). KIS 요청 ORD_QTY')
  ord_unpr: Mapped[int] = mapped_column(BigInteger, comment='주문 단가 (원). KIS 요청 ORD_UNPR. 지정가')
  tot_ccld_qty: Mapped[int | None] = mapped_column(BigInteger, comment='총 체결 수량 (주). KIS 일별주문체결조회 응답 TOT_CCLD_QTY. 체결 확인 때 채운다. 2차 금액의 기준')
  tot_ccld_amt: Mapped[int | None] = mapped_column(BigInteger, comment='총 체결 금액 (원). KIS 일별주문체결조회 응답 TOT_CCLD_AMT. 체결 확인 때 채운다. 2차 금액 = 이 값 × 2')
  filled_dt: Mapped[date | None] = mapped_column(Date, comment='1차 체결일 (우리 값). 비어 있으면 체결 전이거나 아직 확인하지 못함. 보유 만기(체결일 + hold_days) · 2차 허용 기간(체결일 + 보유일/2)의 기준')

class RnSecondOrder(Base):
  # RN존 2차 기간예약주문 기록: 예약 한 건당 한 줄, 1차 한 건에 최대 세 줄(-17 · -20 · -23%) (rn기법.md 12절)
  # 보내기 직전에 먼저 저장한다. 기본키가 같은 예약을 두 번 보내는 일을 막는다. rsvn_ord_seq가 비어 있으면 접수됐는지 모르는 것이라 다시 보내지 않는다
  # 컬럼 이름은 KIS 예약주문 요청 · 응답 이름 그대로. drop_pct만 우리 값이고, ord_dt · odno는 2차가 아니라 1차 주문을 가리킨다
  __tablename__ = 'rn_second_orders'
  __table_args__ = (
    ForeignKeyConstraint(['ord_dt', 'odno'], ['rn_entries.ord_dt', 'rn_entries.odno'], name='fk_rn_second_orders_entry'),
    {'comment': 'RN존 2차 기간예약주문 기록 (예약 한 건당 한 줄, 1차 한 건에 최대 세 줄). 중복 예약 방지 · 체결 알림 · 전량 매도 시 예약 취소용'},
  )

  ord_dt: Mapped[date] = mapped_column(Date, primary_key=True, comment='1차 주문의 주문 일자 (rn_entries.ord_dt)')
  odno: Mapped[str] = mapped_column(String(10), primary_key=True, comment='1차 주문의 주문 번호 (rn_entries.odno)')
  drop_pct: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False, comment='zone_price 대비 하락률 (%, 우리 값). 17 · 20 · 23 중 하나')
  ord_rsvn_qty: Mapped[int] = mapped_column(BigInteger, comment='주문 예약 수량 (주). KIS 예약주문조회 응답 ORD_RSVN_QTY')
  ord_rsvn_unpr: Mapped[int] = mapped_column(BigInteger, comment='주문 예약 단가 (원). KIS 예약주문조회 응답 ORD_RSVN_UNPR. zone_price에서 drop_pct만큼 내린 지정가(호가 내림)')
  rsvn_end_dt: Mapped[date] = mapped_column(Date, comment='예약 종료 일자. KIS 예약주문조회 응답 RSVN_END_DT. 1차 체결일 + 보유일/2')
  rsvn_ord_rcit_dt: Mapped[date] = mapped_column(Date, comment='예약 주문 접수 일자. KIS 예약주문조회 응답 RSVN_ORD_RCIT_DT')
  rsvn_ord_seq: Mapped[str | None] = mapped_column(String(10), comment='예약 주문 순번. KIS 예약주문 응답 RSVN_ORD_SEQ. 조회 · 취소에 쓴다. 비어 있으면 접수됐는지 모르는 예약 (다시 보내지 않는다)')
  tot_ccld_qty: Mapped[int | None] = mapped_column(BigInteger, comment='알림을 보낸 누적 체결 수량 (주). KIS 응답 TOT_CCLD_QTY. 이 값보다 늘었을 때만 새로 알린다')
  tot_ccld_amt: Mapped[int | None] = mapped_column(BigInteger, comment='알림을 보낸 누적 체결 금액 (원). KIS 응답 TOT_CCLD_AMT')
  cncl_ord_dt: Mapped[date | None] = mapped_column(Date, comment='취소 주문 일자. KIS 예약주문조회 응답 CNCL_ORD_DT. 비어 있으면 취소하지 않음')

class JobRun(Base):
  # 봇 · 서버 작업 실행 기록: 실행 한 번에 한 줄 (spec/03-작업기록.md). 작업 로그 화면에 성공 · 실패를 보여 주는 데 쓴다
  # 한투 값이 아니라 우리 값만 있는 테이블이다. 1분마다 도는 작업(자동 취소 · 체결 알림)은 알릴 것이 있었거나 실패했을 때만 남긴다
  __tablename__ = 'job_runs'
  __table_args__ = {'comment': '봇 · 서버 작업 실행 기록 (실행 한 번에 한 줄). 작업 로그의 성공 · 실패 표시용'}

  id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment='일련번호')
  job: Mapped[str] = mapped_column(String(40), index=True, comment='작업 이름 (bot/job_log.py의 JOBS 키. 예: fill_check · second_orders · collect · backup)')
  started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, comment='시작 시각 (한국 시간)')
  finished_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), comment='끝난 시각')
  ok: Mapped[bool] = mapped_column(Boolean, comment='성공 여부. 예외가 났거나 결과 글이 ⚠️ · ❌로 시작하면 실패')
  summary: Mapped[str | None] = mapped_column(Text, comment='한 줄 요약 (결과 글의 첫 줄 또는 오류). 알릴 것이 없으면 비어 있다')
