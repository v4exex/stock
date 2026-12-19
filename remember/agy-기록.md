# agy 작업 기록

agy가 한 일을 요약해 쌓는다. **새 기록은 맨 위에.** 모양은 `AGENTS.md`의 "끝낼 때"를 따른다.

## 2026-12-19 · 사용자·Claude·agy 3자 대화방 가능 여부 및 현실적인 대안 안내
- 누가 시켰나: 사용자
- 한 일 · 바꾼 파일: 코드 변경 없음 (3자 협업 방식 3가지 비교 설명)
- 정한 것 · 이유:
  - Claude와 agy는 별도 CLI 프로세스라 기본 내장 3자 채팅방은 없음
  - 대안 3가지 제시: ① 공유 마크다운 파일(`remember/회의.md`)로 턴제 토론(가장 간단·안전) ② 같은 PC에 `claude`·`agy` CLI가 둘 다 있으면 한쪽이 다른 쪽을 `-p`로 직접 불러 2차 의견 받기 ③ 로컬 웹/텔레그램 래퍼로 `@claude`/`@agy` 3자방 직접 제작(읽기·토론 전용으로 제한해야 파일 충돌 방지)
- 남은 문제: 없음 (사용자가 원하는 방식 선택 시 진행)
- 관련 문서: `AGENTS.md`, `remember/agy-기록.md`

## 2026-12-19 · OpenDART 도입 방식(DB 마이그레이션 저장 vs 온디맨드 API 조회) 설명
- 누가 시켰나: 사용자
- 한 일 · 바꾼 파일: 코드 변경 없음 (기능별 DB 저장 vs 실시간 API 조회 기준 정리)
- 정한 것 · 이유:
  - "전 종목 공시 매일 수집"을 피하자는 뜻이며, 실제 도입 시에는 용도별로 나눔:
    - ① 유증·CB 상세: 기능 도입 시 작은 테이블(마이그레이션)을 만들고 `bad_label`에 걸린 건만 1회 API 조회 후 DB 저장(캐시)
    - ② 분기 재무제표 필터: 실적 필터 도입 시 테이블(마이그레이션) 생성 후 분기별(연 4회) 배치 저장
    - ③ 공시 원문 링크 바로가기만 필요할 때: DB 없이 클릭 시 1회 API 조회 가능
- 남은 문제: 없음 (지금 당장 마이그레이션 불필요)
- 관련 문서: `backend/models.py`, `backend/theme/bad_disclosure.py`, `continue.md`

## 2026-12-19 · 상단 뉴스·공시 검색 메뉴 추가 아이디어 검토
- 누가 시켰나: 사용자
- 한 일 · 바꾼 파일: 코드 변경 없음 (`frontend/src/routes/menu.js` · `spec/01-화면뼈대.md` · `spec/06-테마재료.md` 기준으로 UX·성능·권한 검토)
- 정한 것 · 이유:
  - 이미 쌓여 있는 `news`(70만 건+)와 `disclosures`(15.5만 건)를 종목 경계 없이 키워드(`유상증자`, `CB`, `방산` 등)나 종목명으로 가로질러 검색할 수 있어 실용성이 높음
  - 추천 설계: 뉴스+공시 통합 검색(`전체 / 뉴스 / 공시` 탭) + 종목 클릭 시 `/chart/{code}` 이동 + 악재 배지 표시 + 빠른 키워드 칩 + 기본 기간 제한(최근 30일) 및 PostgreSQL `pg_trgm` 인덱스로 속도 확보 + 재배포/약관 원칙에 따라 `adminOnly` 적용
- 남은 문제: 없음 (만들기로 정하면 Claude 또는 지시에 따라 spec 추가 후 구현)
- 관련 문서: `frontend/src/routes/menu.js`, `spec/01-화면뼈대.md`, `spec/06-테마재료.md`

## 2026-12-19 · 기존 뉴스·한투 공시 대비 OpenDART 추가 수집의 실익 검토
- 누가 시켰나: 사용자
- 한 일 · 바꾼 파일: 코드 변경 없음 (`backend/theme/bad_disclosure.py` · `spec/06-테마재료.md` · `continue.md` 기준으로 실익 정리)
- 정한 것 · 이유:
  - 공시 제목 목록을 전 종목 매일 추가 수집하는 것은 한투 `disclosures`(시각 포함, 주요 수시공시 대부분 포함) + `news`(한투·빅카인즈)와 중복되어 지금 단계에선 가성비가 낮음
  - OpenDART의 진짜 가치는 ① 유증·CB 등 악재 후보가 걸렸을 때만 상세 API로 배정방식·자금목적·원문 링크를 온디맨드 조회 ② 추후 재무제표 기반 실적 악화 필터 ③ 5% 대량보유·임원 매매 등 금감원 전용 공시에 있음
- 남은 문제: 없음 (우선순위는 기존대로 `spec/06` 4~6단계 LLM 요약·악재 정밀 판별·테마 태깅이 먼저)
- 관련 문서: `backend/theme/bad_disclosure.py`, `spec/06-테마재료.md`, `continue.md`

## 2026-12-19 · 기존 공시 테이블(disclosures)과 OpenDART 구조 비교 설명
- 누가 시켰나: 사용자
- 한 일 · 바꾼 파일: 코드 변경 없음 (`backend/models.py` · `backend/collect/disclosure.py` · `backend/kis/disclosure.py` · `spec/06-테마재료.md` 확인 후 비교 설명)
- 정한 것 · 이유:
  - 현재 `disclosures`는 한투 `news_title`(F·G) 전용 스키마(`cntt_usiq_srno`, `news_ofer_entp_code`, `data_tm` NOT NULL 등)라 OpenDART(`rcept_no`, `corp_code`, 시각 없음, `flr_nm`, `rm`, 상세 API 수치)를 그대로 넣기 어렵고 고유번호 체계가 달라 동일 공시 중복도 발생함
  - `news`처럼 공통 테이블로 합치는 방법보다, DART의 핵심 장점(원문 링크·5% 지분공시·유증/CB 상세 항목)을 살리고 `CLAUDE.md`의 API 원형 컬럼 원칙을 지키는 **별도 DART 테이블 분리**를 우선 추천함
- 남은 문제: 없음 (OpenDART 수집 구현 시 Claude/사용자가 테이블 분리 vs 통합 확정)
- 관련 문서: `backend/models.py`, `backend/collect/disclosure.py`, `spec/06-테마재료.md`

## 2026-12-19 · 성공적인 주식 프로그램의 핵심 도구 분석 및 도입 검토
- 누가 시켰나: 사용자
- 한 일 · 바꾼 파일: 코드 변경 없음 (현재 프로젝트 스택 `backend/pyproject.toml` · `frontend/package.json` · `continue.md` 기준으로 업계 검증 도구 비교·추천 답변)
- 정한 것 · 이유:
  - 이미 업계 1티어 도구를 다수 사용 중(TradingView Lightweight Charts, PostgreSQL, FastAPI, 한투 Open API, OpenDART, Telegram Bot, Tailscale)임을 확인
  - 우리 로드맵에 실익이 큰 도구(PostgreSQL `pg_trgm`/`pgvector`, `pandas`/`pandas-ta` 또는 `polars`, `QuantStats`, 한투 WebSocket, Apache ECharts, 규칙→LLM 구조화 파이프라인)와 과유불급인 도구(Backtrader, TimescaleDB, Airflow/Kafka, 비공식 크롤링 메인 의존)를 구분해 제안
- 남은 문제: 없음 (사용자가 도입할 도구를 선택하면 새 패키지 설치 전 확인 후 진행)
- 관련 문서: `CLAUDE.md`, `continue.md`, `backend/pyproject.toml`, `frontend/package.json`

## 2026-12-18 · Nano Banana로 사이트 로고 시안 생성 (1~6종)
- 누가 시켰나: 사용자
- 한 일 · 바꾼 파일:
  - `.agents/agy/logo-drafts/` · `frontend/public/`: 1~3번(여백 포함) 및 소형 아이콘(44px) 최적화 풀블리드 3D 시안 4~6번(`logo-4-red-3d.jpg`, `logo-5-obsidian-bold.jpg`, `logo-6-coral-3d.jpg`) 생성·복사
  - `frontend/src/routes/Logo.jsx` · `frontend/index.html`: 4번(`logo-4-red-3d.jpg`, 44px)으로 상단 로고 및 파비콘 확정 적용 (나머지 1~6번 시안은 `.agents/agy/logo-drafts/` · `frontend/public/`에 그대로 보관)
- 정한 것 · 이유: `44px` 축소 시 얇은 선이 뭉개지지 않도록 바깥 여백 없는 풀블리드 + 굵은 3D 심볼로 재설계
- 남은 문제: 없음 (추후 배포 전 `frontend/public/`의 미사용 시안만 빼고 싶으면 `.agents/agy/logo-drafts/`만 남기면 됨)
- 관련 문서: `frontend/src/routes/Logo.jsx`, `frontend/index.html`

## 2026-12-18 · 종목 화면 기획 제안 문서 저장
- 누가 시켰나: 사용자
- 한 일 · 바꾼 파일:
  - `.agents/agy/종목화면-기획제안.md`: 종목 화면(`/chart/{code}`) 확장 기획 제안(1~3순위 기능, 제외 항목, 2단 레이아웃 초안)을 마크다운으로 저장
- 정한 것 · 이유: 토스증권 UX 장점(배지·요약·탭)만 빌리고 내용은 우리 DB(`investor_daily_trades`, `news`, `disclosures`, `rn_entries`, `theme/`)와 매매 기준 위주로 구성
- 남은 문제: 없음 (추후 Claude와 `spec/05-차트.md`에 반영할 항목 선택)
- 관련 문서: `spec/05-차트.md`, `spec/06-테마재료.md`

## 2026-12-18 · 빅카인즈 9일 기간 겹침 및 일요일 재실행 동작 설명
- 누가 시켰나: 사용자
- 한 일 · 바꾼 파일: 코드 변경 없음 (`collect/news_store.py` · `server/weekly_bigkinds.sh` · `.gitignore` 기준으로 설명)
- 정한 것 · 이유: 로컬 테스트 파일(`[특징주]20261209~20261218.xlsx`)은 `.gitignore` 대상이라 서버로 올라가지 않으며, 일요일 실행분(`[특징주]20261211~20261220.xlsx`)과 기간이 겹쳐도 `uq_news_source_item`(`source`, `source_id`, `stck_shrn_iscd`) UPSERT로 중복 없이 처리되고 `weekly_bigkinds.sh`가 성공 파일을 `processed/`로 옮김을 안내
- 남은 문제: 없음 (로컬 `inbox/[특징주]20261209~20261218.xlsx`는 사용자가 삭제 완료. 서버에는 `.gitignore`로 인해 해당 테스트 파일이 없으며, 서버 호스트에 `uv`·`crawl` 그룹·Chromium(`--with-deps`)·`.env.bigkinds`(`chmod 600`)·`crontab` 설치가 필요함을 안내)
- 관련 문서: `spec/06-테마재료.md`, `backend/collect/news_store.py`, `server/weekly_bigkinds.sh`

## 2026-12-18 · 빅카인즈 주간 수집 셸 래퍼(작업 로그 · 알림 일원화) 및 crontab 반영
- 누가 시켰나: 사용자 (Claude 지시)
- 한 일 · 바꾼 파일:
  - `server/weekly_bigkinds_fetch.sh`: `server/notify.sh`를 source하고 `trap finish EXIT`로 성공 시 `record_job bigkinds_fetch ok "<받은 파일명 · 기사 건수>"`, 실패·중단 시 `record_job bigkinds_fetch fail "<에러 요약>"` + `notify "⚠️ [서버] 빅카인즈 받기 실패: <에러 요약>"`를 남기도록 작성 (`LF` 줄바꿈 및 `bash -n` 문법 확인)
  - `server/crontab`: 매주 일요일 22:30 (`30 22 * * 0 bash $HOME/stock/server/weekly_bigkinds_fetch.sh >> $HOME/logs/bigkinds_fetch.log 2>&1`) 추가
  - `backend/collect/bigkinds_weekly.py`: 셸의 `notify`와 텔레그램 알림이 중복되지 않도록 파이썬 내부 텔레그램 전송을 제거하고, 에러 요약에서 아이디·비밀번호뿐 아니라 이메일 패턴·세션 쿠키(`;Bigkinds=...`, `JSESSIONID`, `Cookie`)까지 마스킹 보강
  - `backend/tests/collect/test_bigkinds_weekly.py`: 쿠키·아이디·비밀번호 마스킹 및 완료/실패 출력 형식 테스트 갱신 (`uv run pytest -q` 651개 전체 통과)
- 정한 것 · 이유:
  - `daily_collect.sh` · `backup_db.sh`와 같은 구조로 알림·작업 로그(`job_runs`)는 `stock/` 루트에서 도는 셸 스크립트(`server/weekly_bigkinds_fetch.sh`) 한 곳에서만 보내 중복 알림을 막고, 파이썬 실행 전 중단(`uv` 미설치 등)도 `trap EXIT`로 잡히게 함
  - 빅카인즈가 URL에 세션 쿠키(`;Bigkinds=...`)를 붙이므로 정규식으로 쿠키 값을 제거해 로그·알림·DB 작업 요약에 쿠키가 남지 않게 함
- 남은 문제:
  - 없음 (서버 호스트 설치·수동 실행 후 `inbox/`에 정상 저장까지 사용자 확인 완료)
- 관련 문서: `spec/03-작업기록.md`, `spec/06-테마재료.md`, `server/crontab`

## 2026-12-18 · 빅카인즈 주간 특징주 엑셀 자동 수집기 작성
- 누가 시켰나: 사용자 (Claude 설계 지침 참조)
- 한 일 · 바꾼 파일:
  - `backend/collect/bigkinds_weekly.py`: 빅카인즈 로그인·공지 팝업 닫기·뉴스검색·분석(최근 9일, 언론사/통합분류 전체, 검색어 `특징주`)·STEP 03 엑셀 다운로드·임시파일(`.part`) 검증 후 `backend/data/bigkinds/inbox/[특징주]YYYYMMDD~YYYYMMDD.xlsx`로 원자적 이동·실패 시 텔레그램 알림 후 종료 코드 1 반환 (`--headed`, `--days`, `--env-file` 옵션 지원). `--headed` 실동작(768건 다운로드) 및 `collect.bigkinds --dry` 호환 확인
  - `backend/tests/collect/test_bigkinds_weekly.py`: 브라우저/Playwright 없이 도는 단위 테스트 10개 추가 (`uv run pytest -q` 651개 전체 통과)
  - `backend/pyproject.toml` · `backend/uv.lock` · `backend/config.py`: `crawl` 그룹(`playwright`) 및 `BIGKINDS_ID`·`BIGKINDS_PW` 선택 필드 반영 (커밋 `6b05b8cd`와 동일 상태 확인)
- 정한 것 · 이유:
  - Playwright는 `crawl` 그룹으로 분리하고 함수 안에서만 지연 import하여, 도커 이미지와 기본 `uv run pytest -q` 환경에 영향이 없도록 함
  - 서버에서는 컨테이너로 통째로 넘어가는 `backend/.env` 대신 호스트 전용 `backend/.env.bigkinds`(`chmod 600`)에서 계정을 우선 읽도록 함 (`backend/.env`는 텔레그램 토큰·채팅 ID 및 로컬 fallback 용도)
  - 임포터(`weekly_bigkinds.sh`, `collect.bigkinds`)가 받는 중인 파일을 읽지 않도록 `.part` 임시 파일로 저장·검증(크기 > 0, 유효한 xlsx 및 행 존재) 뒤 `.xlsx`로 이름 변경
- 남은 문제:
  - 리눅스 서버 호스트에서 최초 1회 `cd ~/stock/backend && uv sync --group crawl && uv run --group crawl playwright install --with-deps chromium` 실행 및 `~/stock/backend/.env.bigkinds`(`chmod 600`) 생성, `crontab` 등록 필요
- 관련 문서: `spec/06-테마재료.md`, `server/weekly_bigkinds.sh`, `server/crontab`
