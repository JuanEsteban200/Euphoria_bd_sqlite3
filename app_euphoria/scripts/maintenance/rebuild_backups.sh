#!/bin/bash
# Script para reconstruir y probar el módulo de backups

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/../.." || exit 1

echo "======================================"
echo "RECONSTRUYENDO CONTENEDORES DE DOCKER"
echo "======================================"

# Detener contenedores
echo "→ Deteniendo contenedores..."
docker-compose down

# Reconstruir sin cache
echo "→ Reconstruyendo imágenes sin caché..."
docker-compose build --no-cache

# Iniciar contenedores
echo "→ Iniciando contenedores..."
docker-compose up -d

# Esperar a que la base de datos esté lista
echo "→ Esperando a que la base de datos esté lista..."
sleep 10

# Verificar instalación de mysql-client
echo ""
echo "======================================"
echo "VERIFICANDO MYSQL-CLIENT"
echo "======================================"
docker-compose exec -T web which mysqldump
docker-compose exec -T web which mysql

# Aplicar migraciones
echo ""
echo "======================================"
echo "APLICANDO MIGRACIONES"
echo "======================================"
docker-compose exec -T web python manage.py migrate

# Crear directorio de backups
echo ""
echo "======================================"
echo "CREANDO DIRECTORIOS"
echo "======================================"
docker-compose exec -T web mkdir -p backups logs
docker-compose exec -T web chmod 777 backups logs

# Mostrar logs
echo ""
echo "======================================"
echo "LOGS DEL CONTENEDOR WEB"
echo "======================================"
docker-compose logs --tail=50 web

echo ""
echo "======================================"
echo "PROCESO COMPLETADO"
echo "======================================"
echo "El sistema está listo en: http://localhost:8000"
echo "Para ver logs en tiempo real: docker-compose logs -f web"
echo "Para acceder al contenedor: docker-compose exec web bash"

