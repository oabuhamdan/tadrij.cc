#!/bin/sh
# Web container start (spec feature 4 "Web image"): checks the environment, renders the nginx
# config into /tmp/nginx (the image's file system can stay read-only), then runs the command.
set -eu

fail() {
  echo "tadrij-web: $*" >&2
  exit 1
}

conf_dir=/etc/tadrij
out=/tmp/nginx
mkdir -p "$out"

max_body=${MAX_REQUEST_BYTES:-1048576}
printf '%s' "$max_body" | grep -Eq '^[0-9]{4,8}$' || fail "MAX_REQUEST_BYTES must be 1024 to 10485760"
[ "$max_body" -ge 1024 ] && [ "$max_body" -le 10485760 ] \
  || fail "MAX_REQUEST_BYTES must be 1024 to 10485760"

api_upstream=${API_UPSTREAM:-api:8000}
printf '%s' "$api_upstream" | grep -Eq '^[a-z0-9.-]+:[0-9]{1,5}$' \
  || fail "API_UPSTREAM must be host:port"

dns_resolver=${DNS_RESOLVER:-127.0.0.11}
printf '%s' "$dns_resolver" | grep -Eq '^[0-9a-f.:]+$' \
  || fail "DNS_RESOLVER must be an IP address"

"$conf_dir/security-headers.sh" > "$out/security-headers.conf"

# Behind a trusted TLS proxy the client address comes from its X-Forwarded-For header.
: > "$out/real-ip.conf"
old_ifs=$IFS
IFS=,
for cidr in ${REAL_IP_FROM:-}; do
  cidr=$(printf '%s' "$cidr" | tr -d ' \t')
  [ -n "$cidr" ] || continue
  printf '%s' "$cidr" | grep -Eq '^[0-9a-fA-F.:]+(/[0-9]{1,3})?$' \
    || fail "REAL_IP_FROM must be a comma list of IP addresses or CIDRs"
  printf 'set_real_ip_from %s;\n' "$cidr" >> "$out/real-ip.conf"
done
IFS=$old_ifs
if [ -s "$out/real-ip.conf" ]; then
  printf 'real_ip_header X-Forwarded-For;\nreal_ip_recursive on;\n' >> "$out/real-ip.conf"
fi

NGINX_MAX_BODY=$max_body NGINX_API_UPSTREAM=$api_upstream NGINX_RESOLVER=$dns_resolver \
  envsubst '${NGINX_MAX_BODY} ${NGINX_API_UPSTREAM} ${NGINX_RESOLVER}' \
  < "$conf_dir/nginx.conf.template" > "$out/nginx.conf"

exec "$@"
