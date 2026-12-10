"""
Script de prueba para verificar la instalación del módulo de backups
Ejecutar: python test_backups.py
"""

import os
import sys
import django
from pathlib import Path

# Configurar el entorno de Django
BASE_DIR = Path(__file__).resolve().parent
sys.path.append(str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings')
django.setup()

from apl_euphoria.models import Backup, Administrador
from django.contrib.auth.models import User

def test_modelo_backup():
    """Verifica que el modelo Backup esté correctamente creado"""
    print("1. Verificando modelo Backup...")
    try:
        # Intentar contar backups
        count = Backup.objects.count()
        print(f"   ✓ Modelo Backup OK - {count} backups en la BD")
        return True
    except Exception as e:
        print(f"   ✗ Error en modelo Backup: {e}")
        return False

def test_directorios():
    """Verifica que los directorios necesarios existan"""
    print("\n2. Verificando directorios...")

    backup_dir = os.path.join(BASE_DIR, '../backups')
    templates_dir = os.path.join(BASE_DIR, '../apl_euphoria', 'templates', 'Respaldosbk')
    views_dir = os.path.join(BASE_DIR, '../apl_euphoria', 'Views', 'respaldos')

    dirs = {
        'Directorio de backups': backup_dir,
        'Templates': templates_dir,
        'Views': views_dir
    }

    all_ok = True
    for name, path in dirs.items():
        if os.path.exists(path):
            print(f"   ✓ {name}: {path}")
        else:
            print(f"   ✗ {name} NO EXISTE: {path}")
            all_ok = False

    return all_ok

def test_archivos_clave():
    """Verifica que los archivos clave existan"""
    print("\n3. Verificando archivos clave...")

    files = {
        'Views': os.path.join(BASE_DIR, '../apl_euphoria', 'Views', 'respaldos', 'views.py'),
        'Template Listar': os.path.join(BASE_DIR, '../apl_euphoria', 'templates', 'Respaldosbk', 'Listar.html'),
        'Script automático': os.path.join(BASE_DIR, '../scripts/maintenance/backup_automatico.py'),
        'Configurador PS': os.path.join(BASE_DIR, 'configurar_backup_automatico.ps1'),
    }

    all_ok = True
    for name, path in files.items():
        if os.path.exists(path):
            size = os.path.getsize(path)
            print(f"   ✓ {name}: OK ({size} bytes)")
        else:
            print(f"   ✗ {name} NO EXISTE")
            all_ok = False

    return all_ok

def test_permisos_administrador():
    """Verifica que exista al menos un administrador"""
    print("\n4. Verificando administradores...")
    try:
        admin_count = Administrador.objects.count()
        if admin_count > 0:
            print(f"   ✓ Hay {admin_count} administrador(es) registrado(s)")
            return True
        else:
            print(f"   ⚠ No hay administradores registrados")
            print(f"     Debes crear un administrador para usar backups")
            return False
    except Exception as e:
        print(f"   ✗ Error al verificar administradores: {e}")
        return False

def test_mysql_disponible():
    """Verifica que mysqldump esté disponible"""
    print("\n5. Verificando MySQL tools...")
    import subprocess

    tools = {
        'mysqldump': ['mysqldump', '--version'],
        'mysql': ['mysql', '--version']
    }

    all_ok = True
    for tool_name, cmd in tools.items():
        try:
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                version = result.stdout.strip().split('\n')[0]
                print(f"   ✓ {tool_name}: {version}")
            else:
                print(f"   ✗ {tool_name}: Error al ejecutar")
                all_ok = False
        except FileNotFoundError:
            print(f"   ✗ {tool_name}: NO ENCONTRADO en PATH")
            print(f"     Agrega MySQL al PATH del sistema")
            all_ok = False
        except Exception as e:
            print(f"   ✗ {tool_name}: Error - {e}")
            all_ok = False

    return all_ok

def main():
    print("="*60)
    print("TEST DE INSTALACIÓN - MÓDULO DE BACKUPS")
    print("="*60)
    print()

    tests = [
        test_modelo_backup,
        test_directorios,
        test_archivos_clave,
        test_permisos_administrador,
        test_mysql_disponible
    ]

    resultados = []
    for test in tests:
        try:
            resultado = test()
            resultados.append(resultado)
        except Exception as e:
            print(f"   ✗ Error inesperado: {e}")
            resultados.append(False)

    print("\n" + "="*60)
    print("RESUMEN")
    print("="*60)

    total = len(resultados)
    exitosos = sum(resultados)

    print(f"Tests ejecutados: {total}")
    print(f"Tests exitosos: {exitosos}")
    print(f"Tests fallidos: {total - exitosos}")

    if all(resultados):
        print("\n✅ TODOS LOS TESTS PASARON")
        print("\nEl módulo de backups está listo para usar!")
        print("Accede a: http://localhost:8000/backups/")
    else:
        print("\n⚠️ ALGUNOS TESTS FALLARON")
        print("\nRevisa los errores arriba y corrígelos antes de usar el módulo.")

    print("="*60)

if __name__ == '__main__':
    main()

