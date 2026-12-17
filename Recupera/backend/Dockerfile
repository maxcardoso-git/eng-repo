# syntax=docker/dockerfile:1
# API do Recupera+. Contexto de build: a raiz do repositório, porque o pom põe scripts/base_ficticia dentro do jar.
#   docker build -f backend/Dockerfile .

# Base ficticia em sequencia (docs/15, secao 10): o gerador refaz a base de 30/11 (identica a do repositorio) e as cargas
# anteriores. Ficam fora do git (cerca de 145 MB) e nascem aqui, a cada build.
FROM python:3.12-slim AS ficticia
ARG FICTICIA_POSICOES=2026-10-31,2026-11-07,2026-11-14,2026-11-21
WORKDIR /src
COPY scripts/gerar_base_ficticia.py scripts/
RUN python3 scripts/gerar_base_ficticia.py --posicoes "$FICTICIA_POSICOES"

FROM maven:3.9-eclipse-temurin-21 AS build
WORKDIR /src/backend
COPY backend/pom.xml .
RUN --mount=type=cache,target=/root/.m2 mvn -B -q dependency:go-offline
COPY --from=ficticia /src/scripts/base_ficticia /src/scripts/base_ficticia
COPY backend/src ./src
# Os testes rodam antes do deploy (mvn test, ver README); aqui só empacota.
RUN --mount=type=cache,target=/root/.m2 mvn -B -q -DskipTests package \
 && cp target/recupera-poc-*.jar /app.jar

FROM eclipse-temurin:21-jre
ENV TZ=America/Sao_Paulo \
    JAVA_TOOL_OPTIONS="-XX:MaxRAMPercentage=75 -Djava.security.egd=file:/dev/urandom"
RUN groupadd --system recupera && useradd --system --gid recupera --home-dir /app --shell /usr/sbin/nologin recupera
WORKDIR /app
COPY --from=build /app.jar app.jar
USER recupera
EXPOSE 8080
# /api/saude é a única rota aberta além do login.
HEALTHCHECK --interval=15s --timeout=5s --start-period=90s --retries=5 \
  CMD bash -c 'exec 3<>/dev/tcp/127.0.0.1/8080 && printf "GET /api/saude HTTP/1.0\r\nHost: localhost\r\n\r\n" >&3 && head -1 <&3 | grep -q " 200"'
ENTRYPOINT ["java", "-jar", "/app/app.jar"]
