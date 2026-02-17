@echo off
:: ========================================================================
:: SCRIPT DE INICIO - Sistema Euphoria
:: Correcciones de Modales y Carga de Imagenes - APLICADAS
:: ========================================================================

echo.
echo ╔═══════════════════════════════════════════════════════════════╗
echo ║                                                               ║
echo ║   ✅ SISTEMA EUPHORIA - CORRECCIONES APLICADAS              ║
echo ║                                                               ║
echo ╚═══════════════════════════════════════════════════════════════╝
echo.
echo 📋 CORRECCIONES IMPLEMENTADAS:
echo    ✓ Modal de productos relacionados (detalle_producto.html)
echo    ✓ Modal en productos destacados (prodestacados.html)
echo    ✓ Modal en página de productos (productos.html)
echo    ✓ Carga de imágenes con sistema seguro y fallback
echo    ✓ API backend mejorada con manejo de errores
echo.
echo ═══════════════════════════════════════════════════════════════════
echo.

:: Cambiar al directorio de la aplicación
cd /d "%~dp0app_euphoria"

echo 🔍 Verificando el proyecto...
python manage.py check
if errorlevel 1 (
    echo.
    echo ❌ ERROR: Hay problemas en el proyecto Django
    echo    Por favor, revisa los errores arriba
    pause
    exit /b 1
)

echo.
echo ✅ Verificación completada - No hay errores
echo.
echo ═══════════════════════════════════════════════════════════════════
echo.
echo 🚀 Iniciando servidor Django en http://localhost:8000
echo.
echo 📌 CÓMO PROBAR LAS CORRECCIONES:
echo.
echo    1. Abre tu navegador en: http://localhost:8000
echo.
echo    2. Prueba sin iniciar sesión:
echo       - Ve a Productos Destacados
echo       - Haz clic en el botón "Ver" de cualquier producto
echo       - El modal debe abrir con imágenes e información
echo.
echo    3. Inicia sesión como Cliente:
echo       - Ve a http://localhost:8000/accounts/login/
echo       - Prueba los modales en diferentes páginas
echo       - Las imágenes deben cargar correctamente
echo.
echo    4. Prueba en Detalle de Producto:
echo       - Entra a cualquier producto
echo       - Baja hasta "Productos Relacionados"
echo       - Haz clic en "Ver" - debe funcionar sin errores
echo.
echo ═══════════════════════════════════════════════════════════════════
echo.
echo 📚 DOCUMENTACIÓN DISPONIBLE:
echo    - CORRECCION_MODAL_PRODUCTOS_COMPLETA.md
echo    - PRUEBA_CORRECCION_MODALES.md
echo    - RESUMEN_EJECUTIVO_CORRECCIONES.txt
echo.
echo ═══════════════════════════════════════════════════════════════════
echo.
echo ⚡ Presiona Ctrl+C para detener el servidor
echo.
echo ════════════════════════════════════════════════════════════════════
echo.

:: Iniciar el servidor
python manage.py runserver

pause
