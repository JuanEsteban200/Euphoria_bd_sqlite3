#!/bin/sh

echo "==> Esperando a MySQL..."
while ! nc -z $DB_HOST $DB_PORT; do
  sleep 1
done
echo "==> MySQL disponible!"

echo "==> Ejecutando migraciones..."
python manage.py migrate --noinput

if [ "$DEBUG" = "0" ]; then
  echo "==> Collectstatic..."
  python manage.py collectstatic --noinput
fi

echo "==> Iniciando servidor..."
exec "$@"
