#!/usr/bin/env bash
# Troca o certificado autoassinado do domínio pelo Let's Encrypt. Pré-requisitos: o DNS do domínio
# apontando para a VM (sem proxy na frente) e a porta 80 liberada no firewall do GCP.
# A renovação é automática (timer do certbot). O acesso pelo IP é recusado (nginx/pocs-vivo.conf).
#   sudo deploy-vm/certificado-letsencrypt.sh [email-para-avisos]
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Rode com sudo." >&2; exit 1; }
DOMINIO="${DOMINIO:-pocs-vivo.br.engineering}"
IP_VM="${IP_VM:-34.42.114.146}"

resolvido="$(getent ahostsv4 "$DOMINIO" | awk 'NR==1{print $1}')"
if [ "$resolvido" != "$IP_VM" ]; then
  echo "$DOMINIO resolve para '${resolvido:-nada}', não para $IP_VM. Espere o DNS." >&2
  exit 1
fi

conta=(--register-unsafely-without-email)
[ -n "${1:-}" ] && conta=(--email "$1")

certbot certonly --webroot -w /var/www/letsencrypt -d "$DOMINIO" \
  --agree-tos --non-interactive "${conta[@]}" \
  --deploy-hook "systemctl reload nginx"

cat > /etc/nginx/snippets/pocs-vivo-cert-dominio.conf <<EOF
ssl_certificate     /etc/letsencrypt/live/$DOMINIO/fullchain.pem;
ssl_certificate_key /etc/letsencrypt/live/$DOMINIO/privkey.pem;
EOF
nginx -t
systemctl reload nginx
echo "https://$DOMINIO com certificado Let's Encrypt."
