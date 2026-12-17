# 서버에서 자주 쓰는 명령어   (보기: cat ~/stock/remember/server.md)

## 접속 (데스크탑 · 개발 노트북의 PowerShell에서)
ssh v4exex@100.66.119.17                   # 어디서나 (이 PC에 Tailscale이 켜져 있어야 한다)
ssh v4exex@192.168.219.106                 # 집 안에서만

## 상태 보기
cd ~/stock && docker compose ps            # db와 bot이 Up이면 정상
docker compose logs --tail 30 bot          # 봇 로그 (cd ~/stock 한 뒤에)
docker compose logs -f bot                 # 봇 로그 계속 보기. 나올 때 Ctrl+C (봇은 안 꺼진다)

## 수집이 끝났나 (평일 16:30 자동)
tail -n 3 ~/logs/collect.log               # 오늘 날짜의 "수집 끝 (종료 코드 0)"이면 성공
grep "끝. 실패" ~/logs/collect.log | tail -n 1   # 실패한 단계 이름
pgrep -af collect.run_all                  # 줄이 나오면 아직 도는 중

## 백업이 됐나 (매일 05:00 자동)
tail -n 3 ~/logs/backup.log
ls -lh /data/backups

## 손으로 돌리기
bash ~/stock/server/daily_collect.sh       # 수집. 끝날 때까지 SSH 창을 닫지 않는다. 끝나면 텔레그램으로 결과
bash ~/stock/server/backup_db.sh           # 백업. 실패했을 때만 텔레그램

## 웹 (12-17부터 서버에)
# 집 안: http://192.168.219.106   밖(Tailscale 켠 기기): http://100.66.119.17
# 컨테이너: web(nginx, 80번) → /api는 api(FastAPI)로. 로그인 설정은 backend/.env의 AUTH_SECRET · ADMIN_PASSWORD_HASH
docker compose logs --tail 50 api
docker compose logs --tail 50 web

## 새 코드 반영 (개발 PC에서 git push 한 뒤)
# 수집 중이면 멈추고, 15:55~16:05에도 멈춘다(--force로 시각 검사만 건너뜀)
# DB 구조가 바뀌었으면(alembic/versions에 새 파일) 스스로 백업한 뒤 alembic upgrade head까지 한다. 끝에 bot · api · web 상태를 본다
# 다시 켜면 그 전에 온 알림의 버튼은 동작하지 않는다 → [📡 지금 후보 보기]로 새 알림
bash ~/stock/server/deploy.sh

## 텔레그램 알림 시험 (수집 · 백업 알림이 쓰는 것)
cd ~/stock && source server/notify.sh && notify "테스트 알림"

## 새 코드 반영: DB 구조가 바뀌었을 때 (alembic/versions에 새 파일)
cd ~/stock && git pull && bash server/backup_db.sh &&
docker compose build bot &&
docker compose run --rm -T bot alembic upgrade head </dev/null &&
docker compose up -d bot

## 설정이 바뀌었을 때
crontab ~/stock/server/crontab             # server/crontab을 고쳤을 때 (git pull 뒤)
nano ~/stock/backend/.env                  # 키 · TRADING_MODE. 고친 뒤 아래 줄
cd ~/stock && docker compose up -d bot

## 봇 끄기 · 켜기
cd ~/stock && docker compose stop bot
cd ~/stock && docker compose up -d bot

## 디스크
df -h / /data                              # 남은 용량
sudo dmesg | grep -iE "i/o error|nvme.*(timeout|reset)" | tail   # 아무것도 안 나와야 정상
sudo smartctl -A /dev/nvme0n1 | grep -iE "temperature|integrity" # Integrity Errors는 0이어야 정상

## 서버 재부팅 · 끄기 (전원 버튼을 길게 누르지 않는다)
sudo reboot
sudo poweroff

## 절대 치지 않기 (DB가 지워진다)
# docker compose down -v
# docker volume rm · docker volume prune · docker system prune --volumes
