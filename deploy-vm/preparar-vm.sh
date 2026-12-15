#!/usr/bin/env bash
# Preparação da VM, uma vez (idempotente; Debian 13): Docker com rotação de log, nginx, certbot,
# swap de 4 GB e o certificado autoassinado para o IP e o domínio.
#   sudo deploy-vm/preparar-vm.sh
# Depois: sudo deploy-vm/nginx/instalar.sh (ver deploy-vm/README.md).
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Rode com sudo." >&2; exit 1; }
IP_VM="${IP_VM:-34.42.114.146}"
DOMINIO="${DOMINIO:-pocs-vivo.br.engineering}"
USUARIO="${SUDO_USER:-tiago}"
export DEBIAN_FRONTEND=noninteractive

apt-get update -q
apt-get install -y -q ca-certificates curl gnupg openssl nginx certbot

# Docker (repositório oficial) com o plugin do compose.
if ! command -v docker >/dev/null; then
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
  . /etc/os-release
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/debian $VERSION_CODENAME stable" \
    > /etc/apt/sources.list.d/docker.list
  apt-get update -q
  apt-get install -y -q docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi
# Log dos contêineres com rotação (o compose do Prumo não limita o próprio log).
if [ ! -f /etc/docker/daemon.json ]; then
  install -d -m 755 /etc/docker
  printf '{\n  "log-driver": "json-file",\n  "log-opts": { "max-size": "10m", "max-file": "3" }\n}\n' \
    > /etc/docker/daemon.json
  systemctl restart docker
fi
systemctl enable --now docker
usermod -aG docker "$USUARIO"

# Swap: os builds (Maven, Vite) e os dois Postgres juntos passam dos 8 GB de RAM em pico.
if ! swapon --show=NAME --noheadings | grep -qx /swapfile; then
  [ -f /swapfile ] || { fallocate -l 4G /swapfile && chmod 600 /swapfile && mkswap /swapfile; }
  swapon /swapfile
  grep -q '^/swapfile ' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

# Certificado autoassinado, válido para o IP e para o domínio, até o Let's Encrypt.
install -d -m 700 /etc/nginx/ssl
if [ ! -f /etc/nginx/ssl/pocs-vivo.crt ]; then
  openssl req -x509 -newkey rsa:2048 -sha256 -days 365 -nodes \
    -keyout /etc/nginx/ssl/pocs-vivo.key -out /etc/nginx/ssl/pocs-vivo.crt \
    -subj "/CN=$DOMINIO" -addext "subjectAltName=DNS:$DOMINIO,IP:$IP_VM"
  chmod 600 /etc/nginx/ssl/pocs-vivo.key
fi
openssl x509 -in /etc/nginx/ssl/pocs-vivo.crt -noout -fingerprint -sha256

echo "VM pronta. Próximo passo: sudo deploy-vm/nginx/instalar.sh"
