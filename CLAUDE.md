# 주식매매 기법오면 텔레그램 알림 
# 종목의 악재 등의 공시 및 LLM을 통한 종목토론
# 특정 테마,재료로 오르는 종목과 해당 종목군들(토스증권보면 오르는 종목과 왜오르는지와 같이 오르는 종목까지 추천기능이 있는데 그런것)

주식 도우미 웹앱이다. 기능을 Claude에게 맡기고, 나는 결과를 읽고 설명할 수 있을 때 커밋한다.
.claude폴더안의 rn기법.md 파일을 중심으로 프로젝트 개발한다.

## 스택 · 폴더 — instagram과 같은 모양

- 서버 `backend/` — FastAPI · SQLAlchemy · Alembic · PostgreSQL(`psycopg`) · pytest. 패키지는 `uv`
  - 핵심 파일은 `backend/` 바로 아래에 둔다: `main.py` · `config.py` · `database.py` · `models.py` · `schemas.py` · `deps.py` · `routers/` · `seed.py` · `tests/`. `app/` 같은 폴더는 만들지 않는다
  - 나머지는 주제별 패키지: `rn/`(RN존 계산) · `kis/`(한투 API) · `collect/`(수집) · `screening/`(후보 스크리너) · `bot/`(텔레그램) · `backtest/`(백테스트, `capital/` 포함). 테스트는 `tests/<패키지>/`에 같은 모양으로 둔다. 스크립트는 `uv run python -m 패키지.모듈`로 실행한다
  - 설정은 `config.py`의 `Settings`(pydantic-settings)가 `backend/.env`에서 읽는다. `DB_URL`은 내가 만들어 둔다
  - 실행은 `uv run fastapi dev`(그래서 `fastapi[standard]`)
  - 서버 주소는 모두 `/api/`로 시작한다
  - CORS로 프론트 주소 `http://localhost:5173`을 허용한다
- 프론트 `frontend/` — React(Vite) · react-router · Bootstrap 5 · bootstrap-icons
  - 프론트 파일은 `src/routes/`에 둔다
  - 서버 요청은 `src/api.js`의 `api(path, options)` 한 곳에서 한다 — instagram과 같은 모양: `http://localhost:8000`을 앞에 붙여 `fetch`하고, 실패하면 `detail`을 오류로 던진다
- 로그인: 알림은 나만 봐야 해서 웹에 간단한 로그인(admin · guest)을 두기로 했다 `[사용자, 2026-12-14]`. 아직 구현 전이라 지금 코드에는 없고, 세부(권한 · 방식)는 구현할 때 정한다

## 데이터

- 한국투자증권 API사용
- 컬럼 이름 · 값은 API가 준 그대로 쓴다. 없는 컬럼을 만들지 않는다

## 확인하는 법

- 주소, 응답형태, 프론트 경로는 '/spec'의 파일을 따른다. 기능개발을 시작할때마다 파일이 하나씩 추가됨.
- 서버를 고치면 `backend/`에서 `uv run pytest -q` — 모두 통과해야 끝이다
- 테스트 하나만: `uv run pytest -q tests/test_seed.py`
- 프론트에는 테스트가 없다. 프론트를 바꾸면 브라우저에서 무엇을 보면 되는지 알려 준다

## 하지 말 것

- 위 스택 밖의 새 패키지가 필요하면(`uv add` · `npm install`) 먼저 묻는다
- 이 폴더(`stock/`) 밖의 파일은 읽지도 고치지도 않는다
- 서버 · 프론트를 띄워 확인했으면 끝내기 전에 끈다. 다른 프로그램까지 끄는 명령(`pkill` 등)은 쓰지 않는다
- 프론트에 보이는 글과 서버 에러 메시지(`detail`)는 한국어로 쓴다

## 나와 일하는 법

- 작게 나눠서 바꾼다. 끝나면 바꾼 파일과 이유를 짧게 적는다
- 같은 것을 두 번 고쳐도 안 되면 멈추고 무엇이 막혔는지 말한다
- 커밋은 내가 한다
- 함수가 너무 길면 분리하고 파일이나 컴포넌트 또한 깔끔하게 재사용 가능하게 잘게 잘게 코딩한다(함수형 프로그래밍 지향)