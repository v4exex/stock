# models를 불러오는 테스트가 .env 없이도 돌도록 DB_URL 기본값을 둔다. 연결은 하지 않는다
import os

os.environ.setdefault('DB_URL', 'postgresql+psycopg://user:pass@localhost/stock_test')
os.environ.setdefault('KIS_APP_KEY', 'test')
os.environ.setdefault('KIS_APP_SECRET', 'test')
