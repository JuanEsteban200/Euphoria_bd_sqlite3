#!/bin/sh

set -eu

# Defaults para evitar fallos si faltan variables en env
DB_HOST="${DB_HOST:-db}"
DB_PORT="${DB_PORT:-3306}"
DB_MAX_WAIT_SECONDS="${DB_MAX_WAIT_SECONDS:-90}"

if [ -z "${RUN_COLLECTSTATIC+x}" ]; then
  if [ "${DEBUG:-0}" = "0" ]; then
    RUN_COLLECTSTATIC="1"
  else
    RUN_COLLECTSTATIC="0"
  fi
fi

echo "==> Esperando a MySQL en ${DB_HOST}:${DB_PORT}..."
elapsed=0
while ! nc -z "$DB_HOST" "$DB_PORT"; do
  sleep 1
  elapsed=$((elapsed + 1))
  if [ "$elapsed" -ge "$DB_MAX_WAIT_SECONDS" ]; then
    echo "==> ERROR: timeout esperando MySQL (${DB_MAX_WAIT_SECONDS}s)"
    exit 1
  fi
done
echo "==> Puerto MySQL disponible"

echo "==> Validando autenticacion a MySQL con Django..."
if ! python manage.py shell -c "from django.db import connection; c=connection.cursor(); c.execute('SELECT 1')"; then
  echo "==> ERROR: No fue posible autenticar con MySQL. Revisa DB_NAME/DB_USER/DB_PASSWORD y los permisos del usuario en MySQL."
  exit 1
fi

echo "==> Ejecutando migraciones..."
python manage.py migrate --noinput

if [ "$RUN_COLLECTSTATIC" = "1" ]; then
  echo "==> Ejecutando collectstatic..."
  python manage.py collectstatic --noinput --clear
fi

echo "==> Iniciando servidor..."
exec "$@"