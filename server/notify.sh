#!/usr/bin/env bash
# 다른 스크립트가 source로 불러 쓰는 텔레그램 알림 함수. stock 폴더(docker-compose.yml이 있는 곳)에서 불러야 한다
# 봇 컨테이너가 꺼져 있어도 보낼 수 있게 exec가 아니라 run(새 컨테이너)을 쓴다. 이미지가 있으면 된다
# 알림이 실패해도 부른 스크립트의 결과는 바꾸지 않는다 (로그에만 남긴다)
notify() {
  docker compose run --rm --no-deps -T bot python -m bot.notify "$1" </dev/null \
    || echo "$(date '+%F %T') 텔레그램 알림 실패"
}

# 작업 기록(job_runs, spec/03-작업기록.md): record_job <작업> <ok|fail> "<요약>". 웹의 작업 로그에 ✅ · ❌로 보인다
# 기록이 실패해도 부른 스크립트의 결과는 바꾸지 않는다
record_job() {
  docker compose run --rm --no-deps -T bot python -m bot.job_log "$1" "$2" "$3" </dev/null \
    || echo "$(date '+%F %T') 작업 기록 실패 ($1)"
}
