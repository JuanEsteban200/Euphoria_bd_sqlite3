@echo off
cls
echo ========================================================================
echo               INSTALACION DE MEJORAS - CARRITO DE COMPRAS
echo ========================================================================
echo.
echo Este script configurara automaticamente las mejoras implementadas.
echo.
echo Presiona cualquier tecla para continuar...
pause > nul
cls

echo ========================================================================
echo PASO 1: Creando migraciones para el carrito...
echo ========================================================================
cd "C:\Users\Juan Carlos 12082006\Downloads\Euphoria_bd_sqlite3\app_euphoria"
python manage.py makemigrations carrito
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] No se pudieron crear las migraciones.
    echo Verifica que Python este instalado correctamente.
    pause
    exit /b 1
)
echo.
echo [OK] Migraciones creadas exitosamente!
echo.
timeout /t 2 > nul

echo ========================================================================
echo PASO 2: Aplicando migraciones a la base de datos...
echo ========================================================================
python manage.py migrate
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] No se pudieron aplicar las migraciones.
    pause
    exit /b 1
)
echo.
echo [OK] Migraciones aplicadas exitosamente!
echo.
timeout /t 2 > nul

echo ========================================================================
echo PASO 3: Verificando instalacion...
echo ========================================================================
python manage.py check
if %errorlevel% neq 0 (
    echo.
    echo [ADVERTENCIA] Se encontraron algunos problemas.
    echo Puedes continuar, pero revisa los mensajes anteriores.
    echo.
) else (
    echo.
    echo [OK] Todo funciona correctamente!
    echo.
)
timeout /t 2 > nul

cls
echo ========================================================================
echo                    INSTALACION COMPLETADA!
echo ========================================================================
echo.
echo Las siguientes mejoras han sido instaladas:
echo.
echo [1] Alerta elegante de inicio de sesion con SweetAlert2
echo     - Modal profesional con botones "Iniciar Sesion" y "Cancelar"
echo     - Sin redireccion automatica
echo.
echo [2] Checkout en panel de cliente (NO en admin)
echo     - Diseño personalizado para clientes
echo     - Modulo "Mis Compras" creado
echo     - Accesible desde menu de usuario
echo.
echo ========================================================================
echo PROXIMOS PASOS:
echo ========================================================================
echo.
echo 1. Iniciar el servidor de desarrollo:
echo    python manage.py runserver
echo.
echo 2. Abrir el navegador en: http://localhost:8000
echo.
echo 3. Probar la funcionalidad:
echo    a) Ver productos en la pagina principal
echo    b) Agregar productos al carrito
echo    c) Click en icono del carrito
echo    d) Click en "Ir a pagar"
echo    e) Si no estas logeado: Veras alerta SweetAlert2
echo    f) Si estas logeado: Iras al checkout del cliente
echo.
echo 4. Revisar "Mis Compras":
echo    - Menu de usuario ^> "Mis Compras"
echo    - O menu de usuario ^> "Historial"
echo.
echo ========================================================================
echo.
echo Deseas iniciar el servidor ahora? (S/N)
set /p respuesta=
if /i "%respuesta%"=="S" (
    echo.
    echo Iniciando servidor de desarrollo...
    echo Presiona Ctrl+C para detenerlo cuando termines.
    echo.
    timeout /t 3 > nul
    python manage.py runserver
) else (
    echo.
    echo Para iniciar el servidor manualmente, ejecuta:
    echo python manage.py runserver
    echo.
)

echo.
echo Presiona cualquier tecla para salir...
pause > nul

