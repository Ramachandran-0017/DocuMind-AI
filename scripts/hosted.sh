#!/bin/sh
set -eu
umask 077
if [ "$(id -u)" = 0 ]; then
  mkdir -p /data
  chown app:app /data
  exec gosu app "$0"
fi
if [ -z "${ORIGIN:-}" ]; then
  export ORIGIN="https://${RAILWAY_PUBLIC_DOMAIN:?Set the public domain or ORIGIN}"
fi
case "$ORIGIN" in https://*) ;; *) echo 'HTTPS origin required' >&2; exit 1 ;; esac
if [ -z "${JWT_SECRET:-}" ]; then
  if [ ! -s /data/session.key ]; then
    python -c 'import secrets; print(secrets.token_urlsafe(48))' > /data/session.key
  fi
  export JWT_SECRET="$(cat /data/session.key)"
fi
alembic -c backend/alembic.ini upgrade head
exec uvicorn app.hosted:app --host 0.0.0.0 --port "${PORT:-8000}" --workers 1 --no-access-log
