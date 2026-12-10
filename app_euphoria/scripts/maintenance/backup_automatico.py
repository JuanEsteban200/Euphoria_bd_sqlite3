"""
Script para crear backups automáticos de la base de datos
Este script puede ser ejecutado por Task Scheduler en Windows

Uso desde app_euphoria:
    python scripts/maintenance/backup_automatico.py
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

import subprocess
from datetime import datetime
from django.conf import settings
from apl_euphoria.models import Backup


def crear_backup_automatico():
    """Crea un backup automático de la base de datos"""
    try:
        # Crear directorio de backups si no existe
        backup_dir = os.path.join(settings.BASE_DIR, 'backups')
        os.makedirs(backup_dir, exist_ok=True)

        # Generar nombre del archivo
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'backup_auto_{timestamp}.sql'
        filepath = os.path.join(backup_dir, filename)

        print(f"Iniciando backup automático: {filename}")

        # Crear registro de backup
        backup = Backup.objects.create(
            nombre_archivo=filename,
            ruta_archivo=filepath,
            estado='P',
            tipo='A',
            usuario=None,  # Sistema
            descripcion='Backup automático del sistema',
            tamanio=0
        )

        # Obtener configuración de la base de datos
        db_config = settings.DATABASES['default']
        db_name = db_config['NAME']
        db_user = db_config['USER']
        db_password = db_config['PASSWORD']
        db_host = db_config['HOST']
        db_port = db_config['PORT']

        # Comando mysqldump
        cmd = [
            'mysqldump',
            f'--host={db_host}',
            f'--port={db_port}',
            f'--user={db_user}',
            f'--password={db_password}',
            '--single-transaction',
            '--routines',
            '--triggers',
            '--events',
            '--skip-ssl',  # Desactivar SSL para evitar errores de certificados autofirmados
            db_name
        ]

        # Ejecutar el comando
        with open(filepath, 'w', encoding='utf-8') as f:
            result = subprocess.run(
                cmd,
                stdout=f,
                stderr=subprocess.PIPE,
                text=True
            )

        if result.returncode == 0:
            # Obtener tamaño del archivo
            file_size = os.path.getsize(filepath)

            # Actualizar registro
            backup.estado = 'C'
            backup.tamanio = file_size
            backup.save()

            print(f"✓ Backup creado exitosamente: {filename}")
            print(f"  Tamaño: {backup.tamanio_mb} MB")

            # Limpiar backups antiguos
            limpiar_backups_antiguos()

            return True
        else:
            # Error al crear backup
            backup.estado = 'F'
            backup.mensaje_error = result.stderr
            backup.save()

            print(f"✗ Error al crear backup: {result.stderr}")
            return False

    except Exception as e:
        if 'backup' in locals():
            backup.estado = 'F'
            backup.mensaje_error = str(e)
            backup.save()

        print(f"✗ Error inesperado: {str(e)}")
        return False


def limpiar_backups_antiguos():
    """Elimina backups con más de 30 días"""
    from datetime import timedelta
    from django.utils import timezone

    try:
        fecha_limite = timezone.now() - timedelta(days=30)
        backups_antiguos = Backup.objects.filter(fecha_creacion__lt=fecha_limite)

        contador = 0
        for backup in backups_antiguos:
            try:
                # Eliminar archivo físico si existe
                if os.path.exists(backup.ruta_archivo):
                    os.remove(backup.ruta_archivo)

                # Eliminar registro
                backup.delete()
                contador += 1
            except Exception as e:
                print(f"  Error al eliminar backup {backup.id_backup}: {str(e)}")

        if contador > 0:
            print(f"  Limpieza: Se eliminaron {contador} backups antiguos (>30 días)")

        return contador
    except Exception as e:
        print(f"  Error en limpieza automática: {str(e)}")
        return 0


if __name__ == '__main__':
    print("="*60)
    print("BACKUP AUTOMÁTICO DE BASE DE DATOS")
    print("="*60)
    print(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("")

    resultado = crear_backup_automatico()

    print("")
    print("="*60)
    if resultado:
        print("PROCESO COMPLETADO EXITOSAMENTE")
    else:
        print("PROCESO COMPLETADO CON ERRORES")
    print("="*60)

    sys.exit(0 if resultado else 1)

