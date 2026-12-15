# syntax=docker/dockerfile:1
# Interface do Recupera+: build do Vite servido por nginx, que também encaminha /api para o contêiner da API.

FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci --no-audit --no-fund
COPY . .
# Subdiretório em que a interface é servida atrás do proxy (ex.: /Recupera/). Padrão: a raiz.
ARG BASE_PATH=/
RUN npm run build -- --base="$BASE_PATH"

FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
