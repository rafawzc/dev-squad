---
name: docker-patterns
description: Docker Compose and Dockerfile patterns for local multi-service development (Python API, Next.js frontend, PostgreSQL), covering health checks, named volumes, env and secrets, startup order, non-root images and restart policies. Use when writing or reviewing Dockerfiles or compose files.
---

# Docker Patterns

Compose is the local environment: one command up, data survives restarts, nothing secret in the image.

## When to use

- Writing or reviewing `docker-compose.yml`, overrides or Dockerfiles
- Debugging service startup order, networking or lost data
- For deployment strategy beyond a single host, this skill is not enough

## Compose for a local stack

```yaml
name: app

services:
  db:
    image: postgres:17-alpine        # pin the major version
    environment:
      POSTGRES_DB: ${POSTGRES_DB}
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - pgdata:/var/lib/postgresql/data
    ports:
      - "127.0.0.1:5432:5432"         # bind to localhost only
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]
      interval: 5s
      timeout: 3s
      retries: 10
    restart: unless-stopped

  api:
    build: { context: ., dockerfile: apps/api/Dockerfile }
    env_file: .env
    environment:
      DATABASE_URL: postgresql+psycopg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB}
    depends_on:
      db: { condition: service_healthy }
    ports:
      - "127.0.0.1:8000:8000"
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"]
      interval: 10s
      timeout: 3s
      retries: 5
    restart: unless-stopped

  dashboard:
    build: { context: apps/dashboard }
    environment:
      API_URL: http://api:8000          # server-side calls use the service name
    depends_on:
      api: { condition: service_healthy }
    ports:
      - "127.0.0.1:3000:3000"
    restart: unless-stopped

volumes:
  pgdata:
```

Rules:

- Named volumes for data; never a bind mount into a path that `git clean` or a rebuild can wipe.
- `depends_on` with `condition: service_healthy`; startup order without health checks is a race.
- Services talk by service name on the compose network; publish ports only for what you open from the host, bound to `127.0.0.1`.
- `restart: unless-stopped` so services come back after a reboot when the Docker daemon starts.
- Run migrations explicitly (a one-shot `migrate` service with `depends_on: db healthy`, or `docker compose run --rm api alembic upgrade head`), not silently on every API start with multiple replicas.

## Env and secrets

- `.env` holds local values and is git-ignored; `.env.example` lists every variable with placeholder values and comments.
- Never `COPY .env` into an image or bake secrets into `ARG`/`ENV`; add `.env` to `.dockerignore`.
- Validate required variables at app startup (settings object) so a missing key fails fast with a clear message.

## Python API Dockerfile (uv)

```dockerfile
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY . .
RUN uv sync --frozen --no-dev

RUN useradd --create-home --uid 1000 app && chown -R app /app
USER app
EXPOSE 8000
CMD ["/app/.venv/bin/uvicorn", "apps.api.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
```

Pin the uv image tag in real projects instead of `latest`.

## Next.js Dockerfile

Use `output: "standalone"` in `next.config` and a multi-stage build: deps (`pnpm install --frozen-lockfile`) → build (`pnpm build`) → runner copying `.next/standalone`, `.next/static` and `public`, running as a non-root user with `node server.js`.

## Dev overrides

`docker-compose.override.yml` (auto-loaded) for local-only conveniences: source bind mounts, `--reload`, debug ports. Keep the base file runnable without it.

## .dockerignore

```text
.git
.env
.env.*
**/__pycache__
.venv
node_modules
.next
storage/
```

## Useful commands

```bash
docker compose up -d --build
docker compose ps                  # health status
docker compose logs -f api
docker compose run --rm api alembic upgrade head
docker compose down                # keeps volumes
docker compose down -v             # DELETES volumes: data loss, ask first
```

## Anti-patterns

| Anti-pattern | Fix |
|-------------|-----|
| `depends_on` without health condition | `condition: service_healthy` |
| Anonymous or bind-mounted DB data | Named volume |
| Ports open on `0.0.0.0` locally | `127.0.0.1:` prefix |
| Secrets in Dockerfile or image | Runtime env from `.env` |
| `latest` tags for databases | Pin the major version |
| Running as root | `USER` non-root |
| `down -v` as routine | Only with explicit intent to drop data |
