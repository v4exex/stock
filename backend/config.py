from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
  model_config = SettingsConfigDict(env_file='.env')

  DB_URL: str
  KIS_APP_KEY: str      # 한국투자증권 앱키 (실전, 조회용). .env에만 두고 로그에 찍지 않는다
  KIS_APP_SECRET: str   # 한국투자증권 앱시크릿

settings = Settings()
