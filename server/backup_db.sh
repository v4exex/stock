#!/usr/bin/env bash
# DB를 HDD에 덤프하고 오래된 자동 백업을 지운다 (cron이 부른다: server/crontab)
# 손으로 돌리기: bash ~/stock/server/backup_db.sh
# 지우는 것은 이 스크립트가 만든 daily_*.dump뿐이다. 손으로 넣은 stock_*.dump는 건드리지 않는다
set -euo pipefail
cd "$(dirname "$0")/.."

MOUNT="${BACKUP_MOUNT:-/data}"
DIR="$MOUNT/backups"
KEEP="${BACKUP_KEEP:-14}"   # 남길 개수

# HDD가 마운트되지 않았으면 SSD에 쌓이지 않게 멈춘다
mountpoint -q "$MOUNT" || { echo "$(date '+%F %T') 실패: $MOUNT 가 마운트되지 않음"; exit 1; }
mkdir -p "$DIR"

file="$DIR/daily_$(date +%Y%m%d).dump"
tmp="$file.tmp"
trap 'rm -f "$tmp"' EXIT

# 임시 파일에 받고, 목록이 읽히는지 본 뒤에만 정식 이름을 붙인다
docker compose exec -T db pg_dump -U stock -d stock -Fc </dev/null >"$tmp"
docker compose exec -T db pg_restore --list <"$tmp" >/dev/null
mv "$tmp" "$file"

# 새 백업이 성공했을 때만 여기까지 온다
find "$DIR" -maxdepth 1 -name 'daily_*.dump' | sort -r | tail -n "+$((KEEP + 1))" | xargs -r -d '\n' rm -f --
echo "$(date '+%F %T') 백업 성공: $file ($(du -h "$file" | cut -f1))"
