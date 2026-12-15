#!/usr/bin/env bash
# Instala (ou atualiza) a configuração do nginx a partir do repositório e recarrega, só se válida.
#   sudo deploy-vm/nginx/instalar.sh
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Rode com sudo." >&2; exit 1; }
AQUI="$(cd "$(dirname "$0")" && pwd)"

install -m 644 "$AQUI/pocs-vivo-apps.conf" /etc/nginx/snippets/pocs-vivo-apps.conf
install -m 644 "$AQUI/pocs-vivo.conf" /etc/nginx/sites-available/pocs-vivo
ln -sfn /etc/nginx/sites-available/pocs-vivo /etc/nginx/sites-enabled/pocs-vivo
# O site padrão do pacote também quer ser o default_server da porta 80.
rm -f /etc/nginx/sites-enabled/default
install -d -m 755 /var/www/letsencrypt

# Certificado do domínio: só se ainda não existir (depois do Let's Encrypt, é ele que fica).
if [ ! -f /etc/nginx/snippets/pocs-vivo-cert-dominio.conf ]; then
  cat > /etc/nginx/snippets/pocs-vivo-cert-dominio.conf <<'EOF'
ssl_certificate     /etc/nginx/ssl/pocs-vivo.crt;
ssl_certificate_key /etc/nginx/ssl/pocs-vivo.key;
EOF
fi

nginx -t
systemctl reload nginx
echo "nginx recarregado."
