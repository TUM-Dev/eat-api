FROM python:3.14-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

RUN apt-get update \
  && apt-get install --yes --no-install-recommends \
    poppler-utils \
  && apt-get clean \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /usr/src/app

COPY pyproject.toml uv.lock ./
COPY src ./src
RUN uv sync --locked --all-extras --dev

COPY . .

CMD ["uv", "run", "pytest"]
