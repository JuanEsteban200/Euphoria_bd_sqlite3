#!/bin/sh

# Defaults para evitar fallos si faltan variables en env
DB_HOST="${DB_HOST:-db}"
DB_PORT="${DB_PORT:-3306}"

echo "==> Esperando a MySQL..."
while ! nc -z "$DB_HOST" "$DB_PORT"; do
  sleep 1
done
echo "==> MySQL disponible!"

echo "==> Ejecutando migraciones..."
python manage.py migrate --noinput

echo "==> Cargando grupos y permisos..."
python manage.py cargar_permisos_grupos

echo "==> Sincronizando permisos de usuarios por rol..."
python manage.py sincronizar_permisos_usuarios

if [ "$DEBUG" = "0" ]; then
  echo "==> Collectstatic..."
  python manage.py collectstatic --noinput
fi

echo "==> Iniciando servidor..."
exec "$@"