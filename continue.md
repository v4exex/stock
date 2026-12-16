# 이어서 할 일 (2026-12-16 정리). 서버 이전이 끝나면 삭제

## 먼저 읽을 것
- `CLAUDE.md` · `.claude/rn기법.md`(12절 "시스템 구성" · "주문 연결 현황") · 이 파일

## 현재 상태
- **2차 기간예약 코드**: 기록 테이블(`rn_second_orders`) · 3분할 계산 · 한투 예약 매수/조회/취소(`kis/order_resv.py`) · 자동 접수(`bot/second_order.py`) · 전부 팔면 자동 취소(`bot/second_cancel.py`). **실제 한투로 예약을 보낸 적은 없다**
- 커밋은 `4fc7e2e`(자동 접수)까지. **커밋 전**(커밋했으면 무시): 자동 취소 · 문서 정리 · 만기 알림(`bot/expiry_alert.py`, 평일 08:40)
- 테스트 537개 통과 (`backend/`에서 `uv run pytest -q`)
- `backend/.env`: `TRADING_MODE=off` · `TOTAL_CAPITAL=1_000_000`(실전 원금). ⚠️ **1주 시험 전에는 봇을 `live`로 켜지 않는다**
- DB(이 노트북, 로컬 PostgreSQL 18) 마지막 저장일: 일봉 12-09 · 지수 12-09 · 수급 12-10 · 공시 12-10 · 뉴스 12-15. **서버가 돌아갈 때까지 이 노트북에서 수집하지 않기로 했다**(서버에서 `collect.run_all`로 이어 받는다)
- `rn_entries` 3줄은 모의 시험 기록이다(흥아해운 체결 712주 · 넷마블 · 금호타이어 취소). 모의 계좌에 남은 종목은 없다(12-15에 모두 매도, 12-16 조회로 확인)
- 덤프: `stock/backups/stock_20261215.dump`(107MB, 복원 확인함). 서버로 옮길 파일: `C:\down\서버 옮길 파일\`의 `.env` + 덤프
- ⚠️ 토스 secret 일부가 12-14에 오류 메시지로 터미널에 찍혔다. 마음에 걸리면 토스에서 재발급

## 할 일 (이 순서를 추천)

### 1. 2차 예약 실전 1주 시험 (평일 16:00 이후, 서버 없이 가능)
`backend/`의 PowerShell에서. 종료일은 내일부터 30일 안의 날짜로, 가격은 체결되지 않을 만큼 낮되 하한가보다 높게 바꾼다
```powershell
$env:TRADING_MODE='live'
uv run python -m kis.order_resv buy 005930 130000 1 20261218
uv run python -m kis.order_resv list
uv run python -m kis.order_resv cancel 예약순번
uv run python -m kis.order_resv list
Remove-Item Env:TRADING_MODE
```
- 볼 것: 취소가 되는지(조직번호를 비워 보낸다) · 조회 응답이 코드와 맞는지. **취소가 안 되면 한투 앱에서 바로 취소**한다
- 나중에 볼 것: 2차 가격이 하한가보다 낮아 하루 거부돼도 예약이 이어지는지

### 2. 서버 노트북 디스크 확인 (집에서)
- 우분투는 깔렸지만 특정 명령에서 SSD `I/O error`가 계속 난다. 절전을 끄라는 안내대로 했는데도 같다. 분해는 어렵다
- 이 노트북에서 SSH로 접속해 원인을 본다: `findmnt /` · `cat /proc/cmdline` · `cat /sys/module/nvme_core/parameters/default_ps_max_latency_us` · `sudo dmesg | grep -iE "nvme|ata|i/o error"` · `sudo smartctl -a`(SSD와 HDD 둘 다)
- SSD가 고장이면 HDD에 다시 설치한다(EFI 파티션도 HDD에). HDD도 나쁘면 미니PC(N100/N150 · 16GB · 512GB SSD)를 생각한다
- 노트북이라 덮개를 닫아도 꺼지지 않게 설정한다

### 3. 서버 이전 (디스크가 정상일 때) — 개발 노트북 DB는 복원 확인 전까지 지우지 않는다
우분투를 다시 깔지 않으면 1 · 2번은 건너뛴다
1. **USB**: Ventoy를 USB(16GB 이상)에 설치(포맷됨) → Ubuntu Server 26.04.1 LTS ISO(ubuntu.com/download/server, 약 3GB) + Windows 11 ISO(microsoft.com/software-download/windows11, 약 6~7GB)를 복사. Secure Boot가 켜져 있으면 끄거나 Ventoy 키 등록
2. **우분투 설치**: 서버 PC에 USB 부팅 → "Use an entire disk"(윈도가 지워진다, 서버 PC 안의 필요한 파일은 먼저 백업) → **OpenSSH server 체크 필수** → 화면의 **IP 주소와 사용자 이름 · 비밀번호를 적어 둔다** → USB 뽑고 재부팅. BIOS에서 전원 복구 시 자동 부팅(AC Power Recovery) 켜기. 랜선 연결(와이파이만이면 번거롭다)
3. 다른 컴퓨터에서 `ssh 사용자이름@서버IP`로 접속되는지 확인
4. **도커 설치**: 도커 공식 apt 저장소 방식(26.04 resolute 지원 확인함, `docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin`). 설치 명령은 내가 한 줄씩 안내한다
5. `git clone`(저장소가 비공개면 인증 필요) → 최상위에 `.env`(`.env.example` 복사, `POSTGRES_PASSWORD` 영문 · 숫자) → `backend/.env`는 USB로 가져온 것 복사(`TRADING_MODE=off`로 시작)
6. `docker compose up -d db` → 덤프 복원: `docker compose cp stock_20261215.dump db:/tmp/stock.dump` → `docker compose exec db pg_restore -U stock -d stock --no-owner /tmp/stock.dump` → 줄 수 확인(일봉 1,990,587 · 수급 1,962,547 · 뉴스 695,717 · 공시 155,035) → `docker compose up -d --build` → **`docker compose exec bot alembic upgrade head` 한 번** (덤프가 12-15 것이라 12-16에 만든 `rn_second_orders`가 없다)
7. **빠진 구간 따라잡기**(마감 15:40 뒤에): `docker compose exec bot python -m collect.run_all`. 마지막 저장일부터 이어 받는다. 뉴스 실패 종목이 나오면 `collect.news`를 다시. 후보 알림은 최신 일봉이 있어야 맞으니 **봇 알림 전에 이것부터**
8. `docker compose logs -f bot`로 봇이 뜨는지 본다. **개발 노트북에서 봇을 켜지 않는다**(같은 텔레그램 토큰을 두 곳에서 받으면 충돌). 서버를 지우거나 `down -v`(볼륨 삭제)는 쓰지 않는다
- 서버 이전 때 확인: 경로 · CRLF · 시간대(`Asia/Seoul`) · SSH 키 · 백업(주기적 `pg_dump`) · 외부 접속(Tailscale 권장, 나중) · 토스 허용 IP(집 공인 IP가 유동일 수 있음)
- 새 노트북에서 Claude Code를 쓴다면: `.mcp.json`의 Playwright 명령(`cmd /c npx`)은 윈도용이라 리눅스에서는 `npx @playwright/mcp@latest`로 바꾼다. Context7 등은 사용자 설정이라 다시 등록

### 4. 그다음 (하나씩, 이름 붙인 것만)
- **2차 체결 확인과 알림**: 예약 조회의 누적 체결 수량 · 금액이 늘었을 때만 알린다. 계획 대비 ±10% 밖이면 태그(`bot/fill_text.deviation_tag`). 1번 시험에서 본 응답 모양을 쓴다
- **15:45 체결 확인의 실제 동작**: 모의 1차 주문을 낸 날 마감 뒤에 알림이 오는지 본다. 지금은 단위 테스트와 명령(`bot.fill_check`)으로만 확인했다
- 1차 후보 알림 시각(08:40 · 10 · 12 · 14시) · 이미 보유한 종목에 새 알림이 올 때 처리
- 실전 버튼 경로 · 실전 자동 취소 · DB 중복 방지(봇을 껐다 켜고 같은 알림) 시험 — 아직 단위 테스트로만 확인
- **웹 (나중)**: 프론트 뼈대와 로그인 → 알림 DB 저장과 알림 센터 → **계좌 · 주문 화면**(보유 종목 · 매도 · 일반 주문과 기간예약 내역 · 취소). `spec/`에 화면별 명세를 하나씩 쓴다. 내용은 `rn기법.md` 12절 "웹 계좌 · 주문 화면", 미정인 것은 D절
- `rn기법.md`에 서버 구성(도커)을 적는다

## 이미 정한 것 (다시 묻지 않기)
- 보유기간 60일 고정(달력일) · 보유 한도 **3종목(체결된 보유만 센다, 미체결은 안 센다)** · 1차 = 원금의 1/9 · 2차 = 체결금액의 2배 · 1회 주문 금액 상한 = 원금 × 2/9
- 주문은 사용자가 버튼을 눌러서만. **예외: 2차는 봇이 -17 · -20 · -23% 세 건을 자동 예약**(1차를 전부 팔면 남은 예약을 자동 취소, 일부만 팔면 유지), 자동 취소(보유 3종목 차면 새 종목 미체결 매수 취소). 1차는 일반 지정가(당일만 유효, 체결일 = 주문일)이고 **예약주문으로 하지 않는다**. 일부 체결도 체결로 본다(남은 수량은 사용자가 직접)
- 만기 = **1차 체결일** + 60일 · 익절 알림은 만들지 않는다 · 체결 확인은 마감 뒤(15:45) 하루 한 번 + 봇을 켤 때 최근 3일 따라잡기 · 자동 취소만 장중 1분
- 수급 필터: 직전 5거래일 외국인+기관 합 ≤ 0이면 후보 제외, 양매수(10거래일)는 표시만. 수급 API는 한투가 00:00~15:40에 거절(`OPSQ2001`)
- 기법 범위: RN + 강사 기법만 · 웹에서 매수는 하지 않고 **보유 종목 · 주문 내역 · 취소 · 매도**만 한다(2026-12-16). 로그인은 admin · guest, guest는 알림만 빼고 모두 볼 수 있다
- **서버 구조**: 서버 DB(도커)가 원본, 개발 노트북 DB는 사본(백테스트 전에 서버에서 덤프를 받아 덮어쓴다). 개발 PC는 서버 DB에 직접 접속하지 않는다. 서버에는 도커로 db + bot(나중에 api), 개발은 로컬 `uv run`
- 한투 뉴스는 약 1년치(2025-12-06~)라 과거 뉴스로 사례 토론 · 뉴스 포함 백테스트는 못 한다 → 앞으로 매일 쌓는다. 뉴스 악재는 공시처럼 자동 제외가 아니라 **경고 표시**. 토스 Open API에는 뉴스가 없다
- 일하는 법: 작게 나눠서, 끝나면 바꾼 파일과 이유를 짧게. 커밋은 사용자가 한다. 새 패키지(차트 · 로그인 등)는 먼저 묻는다. 이 폴더 밖은 읽지 않는다(`C:\down`은 사용자가 지정해서 이전용 파일만 확인)

## 보류 중 (나중)
- **이메일 알림**: 실제 체결 · 봇이 직접 낸 주문(2차 예약 등)을 웹 알림 센터와 함께 이메일로도 보낸다. 표준 `smtplib`로 가능(새 패키지 없음). 보낼 메일 계정(Gmail 앱 비밀번호 등)은 사용자가 정하고 비밀번호는 `.env`
- 대시보드, 클라우드 DB(서버 이전으로 대체 중), 실적 악화 판정, 비용률 확인, 토스 섹터(보조 후보) · 토스 허용 IP
- `vendor/open-trading-api` 삭제 가능(주문 · 뉴스 API 조사에 참고했고 코드는 쓰지 않는다. 서버 이전 전까지 두어도 됨)
- 서버 외부 접속은 Tailscale(개인 VPN)을 권장 — 웹을 서버에 올릴 때 다시 정한다
