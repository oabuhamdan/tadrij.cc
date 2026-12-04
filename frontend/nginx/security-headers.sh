#!/bin/sh
# Prints the web server's security headers as nginx `add_header` lines, built from
# MEDIA_BASE_URL and MEDIA_ALLOWED_HOSTS. It mirrors csp.config.ts (buildCsp, securityHeaders)
# plus HSTS; csp.nginx.test.ts runs it and compares the two (spec feature 4 "Web image").
# With GA_MEASUREMENT_ID set it also allows Google Analytics hosts (ADR 0013).
# Refuses values that are not an https URL and bare host names, so nothing can break out of
# the quoted nginx value.
set -eu

fail() {
  echo "tadrij-web: $*" >&2
  exit 1
}

HOST_RE='^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*$'

lower() {
  printf '%s' "$1" | tr 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' 'abcdefghijklmnopqrstuvwxyz'
}

is_host() {
  printf '%s' "$1" | grep -Eq "$HOST_RE"
}

# The origin of MEDIA_BASE_URL as the browser's URL.origin gives it (default port dropped).
media_origin() {
  base=$(lower "${MEDIA_BASE_URL:-}")
  case "$base" in
    https://*) ;;
    *) fail "MEDIA_BASE_URL must be an https URL" ;;
  esac
  authority=${base#https://}
  authority=${authority%%/*}
  authority=${authority%%\?*}
  authority=${authority%%#*}
  host=${authority%%:*}
  port=
  case "$authority" in
    *:*) port=${authority#*:} ;;
  esac
  is_host "$host" || fail "MEDIA_BASE_URL must name a plain host"
  if [ -n "$port" ]; then
    printf '%s' "$port" | grep -Eq '^[0-9]{1,5}$' || fail "MEDIA_BASE_URL has a bad port"
    [ "$port" -le 65535 ] || fail "MEDIA_BASE_URL has a bad port"
    [ "$port" -ne 443 ] || port=
  fi
  printf 'https://%s%s' "$host" "${port:+:$port}"
}

origin=$(media_origin)
media=$origin
embeds=
old_ifs=$IFS
IFS=,
for raw in ${MEDIA_ALLOWED_HOSTS:-}; do
  host=$(lower "$(printf '%s' "$raw" | tr -d ' \t')")
  [ -n "$host" ] || continue
  is_host "$host" || fail "MEDIA_ALLOWED_HOSTS must be bare host names"
  [ "https://$host" != "$origin" ] || continue
  media="$media https://$host"
  embeds="${embeds:+$embeds }https://$host"
done
IFS=$old_ifs

# ADR 0013: Google Analytics hosts only when GA_MEASUREMENT_ID is set; otherwise the policy is
# exactly the one csp.config.ts builds. Only script-src, connect-src and img-src (the beacon fallback) change.
ga_id=${GA_MEASUREMENT_ID:-}
scripts="'self'"
images="'self' data: $media"
connects="'self'"
if [ -n "$ga_id" ]; then
  # Any character outside [A-Za-z0-9-] (a newline included) is refused before the pattern, since grep checks per line.
  case "$ga_id" in
    *[!A-Za-z0-9-]*) fail "GA_MEASUREMENT_ID must look like G-XXXXXXXXXX" ;;
  esac
  printf '%s' "$ga_id" | grep -Eq '^G-[A-Z0-9]{6,12}$' || fail "GA_MEASUREMENT_ID must look like G-XXXXXXXXXX"
  scripts="'self' https://www.googletagmanager.com"
  images="$images https://*.google-analytics.com https://*.googletagmanager.com"
  connects="'self' https://www.googletagmanager.com https://*.google-analytics.com https://*.analytics.google.com"
fi

csp="default-src 'self'; script-src $scripts; style-src 'self'; img-src $images; media-src $media; frame-src ${embeds:-'none'}; font-src 'self'; connect-src $connects; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"

printf 'add_header Content-Security-Policy "%s" always;\n' "$csp"
printf 'add_header X-Content-Type-Options "nosniff" always;\n'
printf 'add_header Referrer-Policy "strict-origin-when-cross-origin" always;\n'
printf 'add_header X-Frame-Options "DENY" always;\n'
printf 'add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;\n'
