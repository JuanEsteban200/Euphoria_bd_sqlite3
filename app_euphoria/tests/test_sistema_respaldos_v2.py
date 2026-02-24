"""
Script de Prueba para el Sistema de Respaldos v2.0
Verifica que los backups excluyan django_migrations correctamente

Ejecutar desde el directorio raíz del proyecto:
    python app_euphoria/test_sistema_respaldos_v2.py
"""

import os
import sys
import django

# Configurar Django
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings')
django.setup()

from django.core.management import call_command
from django.conf import settings
from apl_euphoria.models import Backup


def print_header(titulo):
    """Imprime un encabezado formateado"""
    print("\n" + "=" * 70)
    print(f"  {titulo}")
    print("=" * 70 + "\n")


def test_backups_existentes():
    """Verifica los backups existentes en la base de datos"""
    print_header("TEST 1: Verificar Backups Existentes")

    total = Backup.objects.count()
    completados = Backup.objects.filter(estado='C').count()
    fallidos = Backup.objects.filter(estado='F').count()

    print(f"📊 Estadísticas de Backups:")
    print(f"   • Total: {total}")
    print(f"   • Completados: {completados}")
    print(f"   • Fallidos: {fallidos}")

    if total > 0:
        print("\n✅ Hay backups registrados en la base de datos")

        # Mostrar los últimos 5 backups
        ultimos = Backup.objects.all().order_by('-fecha_creacion')[:5]
        print("\n📋 Últimos 5 backups:")
        for i, backup in enumerate(ultimos, 1):
            estado_emoji = "✅" if backup.estado == 'C' else "❌"
            print(f"   {i}. {estado_emoji} {backup.nombre_archivo}")
            print(f"      Fecha: {backup.fecha_creacion.strftime('%Y-%m-%d %H:%M')}")
            print(f"      Tamaño: {backup.tamanio_mb} MB")
            print(f"      Tipo: {'Manual' if backup.tipo == 'M' else 'Automático'}")
    else:
        print("⚠️  No hay backups registrados aún")

    return total > 0


def test_directorio_backups():
    """Verifica que el directorio de backups existe y tiene archivos"""
    print_header("TEST 2: Verificar Directorio de Backups")

    backup_dir = os.path.join(settings.BASE_DIR, '../backups')

    if not os.path.exists(backup_dir):
        print(f"⚠️  El directorio de backups no existe: {backup_dir}")
        print("   Se creará automáticamente al generar el primer backup")
        return False

    print(f"✅ Directorio de backups encontrado: {backup_dir}")

    # Listar archivos .sql
    archivos_sql = [f for f in os.listdir(backup_dir) if f.endswith('.sql')]

    print(f"\n📁 Archivos .sql encontrados: {len(archivos_sql)}")

    if archivos_sql:
        # Calcular tamaño total
        tamanio_total = sum(
            os.path.getsize(os.path.join(backup_dir, f))
            for f in archivos_sql
        ) / (1024 * 1024)

        print(f"💾 Espacio total usado: {tamanio_total:.2f} MB")

        # Mostrar los 5 más recientes
        archivos_con_fecha = [
            (f, os.path.getmtime(os.path.join(backup_dir, f)))
            for f in archivos_sql
        ]
        archivos_con_fecha.sort(key=lambda x: x[1], reverse=True)

        print("\n📋 Archivos más recientes:")
        for i, (archivo, _) in enumerate(archivos_con_fecha[:5], 1):
            ruta_completa = os.path.join(backup_dir, archivo)
            tamanio_mb = os.path.getsize(ruta_completa) / (1024 * 1024)
            print(f"   {i}. {archivo} ({tamanio_mb:.2f} MB)")
    else:
        print("⚠️  No hay archivos .sql en el directorio")

    return len(archivos_sql) > 0


def test_verificar_sin_migraciones():
    """Verifica que los backups no contengan django_migrations"""
    print_header("TEST 3: Verificar Exclusión de django_migrations")

    backup_dir = os.path.join(settings.BASE_DIR, '../backups')

    if not os.path.exists(backup_dir):
        print("⚠️  No hay directorio de backups para verificar")
        return None

    archivos_sql = [f for f in os.listdir(backup_dir) if f.endswith('.sql')]

    if not archivos_sql:
        print("⚠️  No hay archivos .sql para verificar")
        return None

    # Verificar los 3 backups más recientes
    archivos_con_fecha = [
        (f, os.path.getmtime(os.path.join(backup_dir, f)))
        for f in archivos_sql
    ]
    archivos_con_fecha.sort(key=lambda x: x[1], reverse=True)

    backups_a_verificar = archivos_con_fecha[:3]

    print(f"🔍 Verificando {len(backups_a_verificar)} backup(s) más reciente(s)...\n")

    resultados = {'validos': 0, 'con_migraciones': 0, 'errores': 0}

    for i, (archivo, _) in enumerate(backups_a_verificar, 1):
        ruta_completa = os.path.join(backup_dir, archivo)

        print(f"[{i}/{len(backups_a_verificar)}] Verificando: {archivo}")

        try:
            encontro_migraciones = False

            with open(ruta_completa, 'r', encoding='utf-8', errors='ignore') as f:
                # Leer las primeras 1000 líneas (suficiente para detectar)
                for num_linea, linea in enumerate(f, 1):
                    if num_linea > 1000:
                        break

                    if 'django_migrations' in linea.lower():
                        encontro_migraciones = True
                        break

            if encontro_migraciones:
                print(f"   ❌ CONTIENE django_migrations (backup antiguo)")
                resultados['con_migraciones'] += 1
            else:
                print(f"   ✅ NO contiene django_migrations (backup nuevo)")
                resultados['validos'] += 1

        except Exception as e:
            print(f"   ⚠️  Error al verificar: {e}")
            resultados['errores'] += 1

    # Resumen
    print("\n" + "-" * 70)
    print("📊 Resumen de Verificación:")
    print(f"   ✅ Backups válidos (sin migraciones): {resultados['validos']}")
    print(f"   ⚠️  Backups con migraciones (sistema antiguo): {resultados['con_migraciones']}")
    print(f"   ❌ Errores: {resultados['errores']}")

    if resultados['validos'] == len(backups_a_verificar):
        print("\n🎉 ¡Perfecto! Todos los backups verificados excluyen django_migrations")
        return True
    elif resultados['con_migraciones'] > 0:
        print("\n⚠️  Algunos backups fueron creados con el sistema antiguo")
        print("   Crea un nuevo backup para verificar el sistema actualizado")
        return False
    else:
        print("\n❌ No se pudieron verificar los backups correctamente")
        return None


def test_migraciones_actuales():
    """Verifica el estado de las migraciones"""
    print_header("TEST 4: Verificar Estado de Migraciones")

    try:
        from django.db import connection

        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM django_migrations")
            total_migraciones = cursor.fetchone()[0]

        print(f"✅ Tabla django_migrations existe y contiene {total_migraciones} registro(s)")

        # Mostrar las últimas 5 migraciones
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT app, name 
                FROM django_migrations 
                ORDER BY id DESC 
                LIMIT 5
            """)
            ultimas_migraciones = cursor.fetchall()

        if ultimas_migraciones:
            print("\n📋 Últimas 5 migraciones aplicadas:")
            for i, (app, name) in enumerate(ultimas_migraciones, 1):
                print(f"   {i}. {app}.{name}")

        return True

    except Exception as e:
        print(f"❌ Error al verificar migraciones: {e}")
        return False


def test_configuracion_mysql():
    """Verifica la configuración de MySQL"""
    print_header("TEST 5: Verificar Configuración de Base de Datos")

    db_config = settings.DATABASES['default']

    print("📊 Configuración de Base de Datos:")
    print(f"   • Engine: {db_config['ENGINE']}")
    print(f"   • Nombre: {db_config['NAME']}")
    print(f"   • Host: {db_config.get('HOST', 'localhost')}")
    print(f"   • Puerto: {db_config.get('PORT', '3306')}")
    print(f"   • Usuario: {db_config['USER']}")

    if 'mysql' in db_config['ENGINE'].lower():
        print("\n✅ Configurado para usar MySQL")
        return True
    else:
        print(f"\n⚠️  Base de datos no es MySQL: {db_config['ENGINE']}")
        print("   El sistema de respaldos está optimizado para MySQL")
        return False


def ejecutar_todas_las_pruebas():
    """Ejecuta todas las pruebas y muestra un resumen"""
    print("\n" + "=" * 70)
    print("  SISTEMA DE PRUEBAS - RESPALDOS V2.0")
    print("  Sistema de Respaldos Euphoria")
    print("=" * 70)

    resultados = []

    # Test 1
    resultados.append(('Backups Existentes', test_backups_existentes()))

    # Test 2
    resultados.append(('Directorio de Backups', test_directorio_backups()))

    # Test 3
    resultado_migraciones = test_verificar_sin_migraciones()
    resultados.append(('Exclusión de Migraciones', resultado_migraciones))

    # Test 4
    resultados.append(('Estado de Migraciones', test_migraciones_actuales()))

    # Test 5
    resultados.append(('Configuración MySQL', test_configuracion_mysql()))

    # Resumen final
    print_header("RESUMEN FINAL DE PRUEBAS")

    tests_exitosos = sum(1 for _, resultado in resultados if resultado is True)
    tests_fallidos = sum(1 for _, resultado in resultados if resultado is False)
    tests_indeterminados = sum(1 for _, resultado in resultados if resultado is None)

    for nombre, resultado in resultados:
        if resultado is True:
            print(f"   ✅ {nombre}")
        elif resultado is False:
            print(f"   ❌ {nombre}")
        else:
            print(f"   ⚠️  {nombre} (no verificado)")

    print("\n" + "-" * 70)
    print(f"📊 Resultado: {tests_exitosos}/{len(resultados)} pruebas exitosas")

    if tests_fallidos > 0:
        print(f"⚠️  {tests_fallidos} prueba(s) fallaron")

    if tests_indeterminados > 0:
        print(f"⚠️  {tests_indeterminados} prueba(s) no se pudieron verificar")

    print("\n" + "=" * 70)

    if tests_exitosos == len(resultados):
        print("🎉 ¡Todos los tests pasaron exitosamente!")
        print("   El sistema de respaldos v2.0 está funcionando correctamente.")
    elif tests_exitosos >= len(resultados) - 1:
        print("✅ La mayoría de tests pasaron.")
        print("   El sistema está listo para crear nuevos backups.")
    else:
        print("⚠️  Algunos tests fallaron.")
        print("   Revisa la configuración o crea un nuevo backup para verificar.")

    print("\n💡 Próximos pasos:")
    print("   1. Crea un nuevo backup desde la interfaz web")
    print("   2. Ejecuta: python verificar_backups_sin_migraciones.py backups/")
    print("   3. Verifica que el nuevo backup NO contenga django_migrations")
    print("   4. Prueba restaurar el backup para confirmar que funciona")
    print("=" * 70 + "\n")

    return tests_exitosos, tests_fallidos, tests_indeterminados


if __name__ == '__main__':
    try:
        exitosos, fallidos, indeterminados = ejecutar_todas_las_pruebas()

        # Código de salida
        if fallidos > 0:
            sys.exit(1)
        elif indeterminados > 0:
            sys.exit(2)
        else:
            sys.exit(0)

    except KeyboardInterrupt:
        print("\n\n⚠️  Pruebas canceladas por el usuario")
        sys.exit(130)

    except Exception as e:
        print(f"\n❌ Error inesperado durante las pruebas: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

