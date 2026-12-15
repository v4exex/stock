# 서버(미니PC)에서 봇을 도커로 돌리기 위한 이미지. 개발 PC에서는 쓰지 않는다 (개발은 uv run)
# 파이썬 패키지는 uv.lock 그대로 설치한다 (uv sync --locked). .env는 이미지에 넣지 않고 docker-compose.yml이 환경 변수로 넘긴다
FROM ghcr.io/astral-sh/uv:python3.14-trixie-slim

# 로그 시각을 한국 시간으로 맞춘다 (코드의 판단은 KST를 직접 쓰므로 영향이 없다)
RUN apt-get update && apt-get install -y --no-install-recommends tzdata && rm -rf /var/lib/apt/lists/*
RUN groupadd --system --gid 999 nonroot && useradd --system --gid 999 --uid 999 --create-home nonroot

WORKDIR /app
ENV PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_NO_DEV=1

# 의존성만 먼저 설치한다 (코드가 바뀌어도 이 층은 다시 만들지 않는다)
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project

COPY . /app
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked

ENV PATH="/app/.venv/bin:$PATH"
ENTRYPOINT []

# 한투 토큰 캐시(kis/.kis_token.json)를 쓸 수 있게 한다
RUN chown -R nonroot:nonroot /app
USER nonroot

CMD ["python", "-m", "bot.app"]
