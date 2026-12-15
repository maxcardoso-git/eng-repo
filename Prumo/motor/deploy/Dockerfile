# syntax=docker/dockerfile:1
# Imagem do Prumo: a API e o web app num processo só. Contexto do build: a raiz do repositório
# (o motor lê o método — CONSTITUICAO.md e os SKILL.md — no mesmo commit que roda).
#
#   docker build -f motor/deploy/Dockerfile -t prumo .

# --- web app: build estático -------------------------------------------------------------------
FROM node:22-alpine AS web
WORKDIR /web
COPY motor/web/package.json motor/web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY motor/web/ ./
# Subdiretório em que o web app é servido atrás do proxy (ex.: /Prumo/). Padrão: a raiz.
ARG BASE_PATH=/
RUN npm run build -- --base="$BASE_PATH"

# --- motor ---------------------------------------------------------------------------------------
FROM python:3.12-slim AS motor
# git e ssh: o admin publica a proposta aprovada como ramo no repositório central (api/publicacao.py).
RUN apt-get update \
    && apt-get install -y --no-install-recommends git openssh-client \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.12 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONUNBUFFERED=1
WORKDIR /app/motor
COPY motor/pyproject.toml motor/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY motor/src ./src
RUN uv sync --frozen --no-dev

# O método que os nós de IA leem (ia/contexto.py): a constituição e o protocolo de cada agente; e
# comum/, que o admin mostra e aceita propostas (os limiares padrão estão no glossário).
COPY CONSTITUICAO.md /app/metodo/
COPY comum/ /app/metodo/comum/
COPY prumo-orquestrador/SKILL.md /app/metodo/prumo-orquestrador/
COPY prumo-curador/SKILL.md /app/metodo/prumo-curador/
COPY prumo-iniciacao/SKILL.md /app/metodo/prumo-iniciacao/
COPY prumo-qualificacao/SKILL.md /app/metodo/prumo-qualificacao/
COPY prumo-planejamento/SKILL.md /app/metodo/prumo-planejamento/
COPY prumo-custos/SKILL.md /app/metodo/prumo-custos/
COPY prumo-riscos/SKILL.md /app/metodo/prumo-riscos/
COPY prumo-controle/SKILL.md /app/metodo/prumo-controle/
COPY prumo-gates/SKILL.md /app/metodo/prumo-gates/
COPY prumo-resolucao/SKILL.md /app/metodo/prumo-resolucao/

COPY --from=web /web/dist /app/web

ENV PATH=/app/motor/.venv/bin:$PATH \
    PRUMO_METODO_DIR=/app/metodo \
    PRUMO_WEB=/app/web \
    PRUMO_HOST=0.0.0.0 \
    PRUMO_PORTA=8000

RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin prumo
USER prumo
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/saude', timeout=4)"]
CMD ["python", "-m", "prumo_motor.api"]
