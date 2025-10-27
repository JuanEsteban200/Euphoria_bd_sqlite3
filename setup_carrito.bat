@echo off
echo ==================================
echo CONFIGURANDO CARRITO DE COMPRAS
echo ==================================
echo.

cd "C:\Users\Juan Carlos 12082006\Downloads\Euphoria_bd_sqlite3\app_euphoria"

echo [1/3] Creando migraciones...
python manage.py makemigrations carrito

echo.
echo [2/3] Aplicando migraciones...
python manage.py migrate

echo.
echo [3/3] Verificando instalacion...
python manage.py check

echo.
echo ==================================
echo INSTALACION COMPLETADA!
echo ==================================
echo.
echo Para iniciar el servidor ejecuta:
echo python manage.py runserver
echo.
pause

