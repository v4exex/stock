from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
  model_config = SettingsConfigDict(env_file='.env')

  DB_URL: str
  KIS_APP_KEY: str      # 한국투자증권 앱키 (실전, 조회용). .env에만 두고 로그에 찍지 않는다
  KIS_APP_SECRET: str   # 한국투자증권 앱시크릿
  TELEGRAM_BOT_TOKEN: str | None = None  # BotFather가 준 토큰. .env에만 두고 로그에 찍지 않는다
  TELEGRAM_CHAT_ID: int | None = None    # 알림을 받을 본인 chat_id (봇은 이 id에만 반응한다)
  TOTAL_CAPITAL: int | None = None       # 총 원금(원). 1차 주문 금액의 기준이며 평가금액 · 예수금이 아니다 (rn기법.md 9절)
  DART_API_KEY: str | None = None        # DART 오픈API 인증키 (공시 연결 때 사용). .env에만 두고 로그에 찍지 않는다
  KIS_ACCOUNT_NO: str | None = None      # 한국투자증권 계좌번호 '12345678-01' (앞 8자리-상품코드 2자리). .env에만 두고 로그에 찍지 않는다

  KIS_MOCK_APP_KEY: str | None = None     # 모의투자 앱키 (TRADING_MODE=mock일 때 주문 · 계좌 조회에 쓴다). .env에만 둔다
  KIS_MOCK_APP_SECRET: str | None = None
  KIS_MOCK_ACCOUNT_NO: str | None = None  # 모의투자 계좌번호 '12345678-01'

  TOSS_CLIENT_ID: str | None = None       # 토스증권 Open API client_id (아직 쓰는 코드 없음, 신청해 둔 키). .env에만 두고 로그에 찍지 않는다
  TOSS_CLIENT_SECRET: str | None = None   # 토스증권 Open API client_secret. 허용 IP를 등록해야 호출된다

  TRADING_MODE: str = 'off'             # 'off'(기본, 주문을 내지 않는다) · 'mock'(모의투자 주문) · 'live'(실전 주문 허용). 실수로 주문이 나가지 않게 .env에서 직접 바꿔야 한다

  # 웹 로그인 (spec/04-로그인.md). 비밀번호는 해시로만 둔다: uv run python -m auth.password 로 만든다
  AUTH_SECRET: str | None = None          # 토큰 서명 키 (32자 이상 아무 글자). 바꾸면 모두 다시 로그인해야 한다
  ADMIN_PASSWORD_HASH: str | None = None  # admin 비밀번호 해시 (scrypt$…). guest는 비밀번호 없이 들어온다
  AUTH_TOKEN_DAYS: int = 7                # 로그인 유지 기간 (일)
  GUEST_FULL_ACCESS: bool = True          # True면 guest도 admin 전용 API를 모두 연다 (포트폴리오 시연용). 나중에 .env에 GUEST_FULL_ACCESS=false로 닫는다. 프론트는 session.js의 GUEST_FULL_ACCESS도 함께 바꾼다

  # 빅카인즈 주간 수집 (호스트 전용). 서버에서는 컨테이너에 넘어가지 않게 backend/.env 대신 .env.bigkinds(chmod 600)에 둔다
  BIGKINDS_ID: str | None = None
  BIGKINDS_PW: str | None = None

  @field_validator('TRADING_MODE', mode='before')
  @classmethod
  def normalize_mode(cls, value):
    mode = value.strip().lower() if isinstance(value, str) else value
    if mode not in ('off', 'mock', 'live'):
      raise ValueError("TRADING_MODE는 'off' · 'mock' · 'live' 중 하나여야 합니다")
    return mode

  @field_validator('TELEGRAM_BOT_TOKEN', 'TELEGRAM_CHAT_ID', 'TOTAL_CAPITAL', 'DART_API_KEY', 'KIS_ACCOUNT_NO',
                   'KIS_MOCK_APP_KEY', 'KIS_MOCK_APP_SECRET', 'KIS_MOCK_ACCOUNT_NO', 'TOSS_CLIENT_ID', 'TOSS_CLIENT_SECRET',
                   'AUTH_SECRET', 'ADMIN_PASSWORD_HASH', 'BIGKINDS_ID', 'BIGKINDS_PW', mode='before')
  @classmethod
  def blank_is_none(cls, value):
    # .env에 `TELEGRAM_CHAT_ID=`처럼 비워 둔 줄은 설정 안 함으로 본다
    return value.strip() or None if isinstance(value, str) else value

settings = Settings()
