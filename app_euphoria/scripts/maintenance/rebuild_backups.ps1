# Script de PowerShell para reconstruir y probar el módulo de backups en Windows

$ProjectRoot = Resolve-Path (Join-Path $PSScriptRoot "../..")
Set-Location $ProjectRoot

Write-Host "======================================" -ForegroundColor Cyan
Write-Host "RECONSTRUYENDO CONTENEDORES DE DOCKER" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan

# Detener contenedores
Write-Host "`n→ Deteniendo contenedores..." -ForegroundColor Yellow
docker-compose down

# Reconstruir sin cache
Write-Host "`n→ Reconstruyendo imágenes sin caché..." -ForegroundColor Yellow
docker-compose build --no-cache

# Iniciar contenedores
Write-Host "`n→ Iniciando contenedores..." -ForegroundColor Yellow
docker-compose up -d

# Esperar a que la base de datos esté lista
Write-Host "`n→ Esperando a que la base de datos esté lista..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

# Verificar instalación de mysql-client
Write-Host "`n======================================" -ForegroundColor Cyan
Write-Host "VERIFICANDO MYSQL-CLIENT" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan
Write-Host "`nRuta de mysqldump:" -ForegroundColor Green
docker-compose exec -T web which mysqldump
Write-Host "`nRuta de mysql:" -ForegroundColor Green
docker-compose exec -T web which mysql

# Aplicar migraciones
Write-Host "`n======================================" -ForegroundColor Cyan
Write-Host "APLICANDO MIGRACIONES" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan
docker-compose exec -T web python manage.py migrate

# Crear directorio de backups
Write-Host "`n======================================" -ForegroundColor Cyan
Write-Host "CREANDO DIRECTORIOS" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan
docker-compose exec -T web mkdir -p backups logs
docker-compose exec -T web chmod 777 backups logs

# Mostrar logs
Write-Host "`n======================================" -ForegroundColor Cyan
Write-Host "LOGS DEL CONTENEDOR WEB" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan
docker-compose logs --tail=50 web

Write-Host "`n======================================" -ForegroundColor Green
Write-Host "PROCESO COMPLETADO" -ForegroundColor Green
Write-Host "======================================" -ForegroundColor Green
Write-Host "`nEl sistema está listo en: http://localhost:8000" -ForegroundColor White
Write-Host "Para ver logs en tiempo real: docker-compose logs -f web" -ForegroundColor Gray
Write-Host "Para acceder al contenedor: docker-compose exec web bash" -ForegroundColor Gray

