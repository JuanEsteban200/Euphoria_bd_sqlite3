"""Utilidades para manejo de respaldos de la base de datos.
Incluye funcionalidades de creación, restauración, validación y encriptación."""

import os
import subprocess
import hashlib
import logging
import shutil
from datetime import datetime
from django.conf import settings
from django.utils import timezone
from django.db import models
from apl_euphoria.models import Respaldo

logger = logging.getLogger(__name__)


class RespaldoEncryption:
    """Clase para manejar la encriptación y desencriptación de respaldos"""

    @staticmethod
    def encriptar_archivo(archivo_origen, archivo_destino, password):
        try:
            cmd = [
                'openssl', 'enc', '-aes-256-cbc',
                '-salt', '-pbkdf2',
                '-in', archivo_origen,
                '-out', archivo_destino,
                '-pass', f'pass:{password}'
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                return {'exito': True, 'mensaje': 'Archivo encriptado exitosamente'}
            return {'exito': False, 'mensaje': f'Error al encriptar: {result.stderr}'}
        except Exception as e:
            return {'exito': False, 'mensaje': f'Error al encriptar archivo: {str(e)}'}

    @staticmethod
    def desencriptar_archivo(archivo_origen, archivo_destino, password):
        try:
            cmd = [
                'openssl', 'enc', '-aes-256-cbc',
                '-d', '-pbkdf2',
                '-in', archivo_origen,
                '-out', archivo_destino,
                '-pass', f'pass:{password}'
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                return {'exito': True, 'mensaje': 'Archivo desencriptado exitosamente'}
            return {'exito': False, 'mensaje': f'Error al desencriptar: {result.stderr}'}
        except Exception as e:
            return {'exito': False, 'mensaje': f'Error al desencriptar archivo: {str(e)}'}


class RespaldoValidator:
    """Clase para validar la integridad y compatibilidad de respaldos"""

    @staticmethod
    def calcular_checksum(archivo):
        try:
            sha256_hash = hashlib.sha256()
            with open(archivo, "rb") as f:
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            return sha256_hash.hexdigest()
        except Exception as e:
            logger.error(f"Error al calcular checksum: {e}")
            return None

    @staticmethod
    def validar_integridad(respaldo):
        try:
            if not os.path.exists(respaldo.ruta_archivo):
                return {'valido': False, 'mensaje': 'El archivo de respaldo no existe'}

            checksum_guardado = respaldo.checksum_sha256 or respaldo.checksum
            if not checksum_guardado:
                return {'valido': False, 'mensaje': 'El respaldo no tiene checksum registrado'}

            checksum_actual = RespaldoValidator.calcular_checksum(respaldo.ruta_archivo)

            if respaldo.checksum_sha256 and checksum_actual == respaldo.checksum_sha256:
                return {'valido': True, 'mensaje': 'Integridad verificada correctamente'}
            elif respaldo.checksum and checksum_actual[:32] == respaldo.checksum:
                return {'valido': True, 'mensaje': 'Integridad verificada correctamente'}
            
            return {'valido': False, 'mensaje': 'El checksum no coincide, el archivo puede estar corrupto'}
        except Exception as e:
            return {'valido': False, 'mensaje': f'Error al validar integridad: {str(e)}'}


class RespaldoManager:
    """Clase principal para gestionar respaldos de la base de datos"""

    @staticmethod
    def crear_respaldo_completo(descripcion='', usuario=None, encriptar=False, password=None):
        try:
            respaldos_dir = os.path.join(settings.BASE_DIR, 'backups')
            os.makedirs(respaldos_dir, exist_ok=True)

            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'backup_{timestamp}.sql'
            if encriptar:
                filename += '.enc'

            filepath = os.path.join(respaldos_dir, filename)
            filepath_temp = filepath + '.tmp'

            ultima_version = Respaldo.objects.aggregate(models.Max('version'))['version__max'] or 0
            nueva_version = ultima_version + 1

            respaldo = Respaldo.objects.create(
                nombre_archivo=filename,
                ruta_archivo=filepath,
                estado='P',
                tipo='M' if usuario else 'A',
                origen='W',
                usuario=usuario,
                descripcion=descripcion or f'Respaldo creado el {datetime.now().strftime("%d/%m/%Y %H:%M")}',
                tamanio=0,
                version=nueva_version,
                encriptado=encriptar
            )

            db_config = settings.DATABASES['default']
            db_name = db_config['NAME']
            db_user = db_config['USER']
            db_password = db_config['PASSWORD']
            db_host = db_config.get('HOST', 'localhost')
            db_port = db_config.get('PORT', '3306')

            # Crear archivo temporal para guardar la contraseña de forma segura
            # (Evita que la contraseña aparezca en el listado de procesos del sistema)
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', delete=False) as temp_cnf:
                temp_cnf.write(f"[client]\nuser={db_user}\npassword={db_password}\nhost={db_host}\nport={db_port}\n")
                temp_cnf_path = temp_cnf.name
            os.chmod(temp_cnf_path, 0o600)  # Solo lectura para el dueño

            cmd = [
                'mysqldump',
                f'--defaults-extra-file={temp_cnf_path}',
                '--single-transaction',
                '--routines',
                '--triggers',
                '--events',
                '--add-drop-database',
                '--skip-ssl',
                '--databases',
                db_name
            ]

            archivo_sql = filepath_temp if encriptar else filepath

            try:
                with open(archivo_sql, 'w', encoding='utf-8') as f:
                    result = subprocess.run(cmd, stdout=f, stderr=subprocess.PIPE, text=True)
            finally:
                # Eliminar el archivo temporal de credenciales
                if os.path.exists(temp_cnf_path):
                    os.remove(temp_cnf_path)

            if result.returncode != 0:
                respaldo.estado = 'F'
                respaldo.save()
                return {'exito': False, 'mensaje': f'Error al crear respaldo: {result.stderr}'}

            checksum_sql = RespaldoValidator.calcular_checksum(archivo_sql)
            file_size_sql = os.path.getsize(archivo_sql)

            if encriptar:
                resultado_enc = RespaldoEncryption.encriptar_archivo(archivo_sql, filepath, password)
                if os.path.exists(archivo_sql):
                    os.remove(archivo_sql)

                if not resultado_enc['exito']:
                    respaldo.estado = 'F'
                    respaldo.save()
                    return {'exito': False, 'mensaje': resultado_enc['mensaje']}

                file_size = os.path.getsize(filepath)
            else:
                file_size = file_size_sql

            respaldo.estado = 'C'
            respaldo.tamanio = file_size
            respaldo.checksum_sha256 = checksum_sql
            respaldo.checksum = checksum_sql[:32]
            respaldo.save()

            tamanio_mb = round(file_size / (1024 * 1024), 2)
            logger.info(f"Respaldo {respaldo.id_respaldo} creado exitosamente.")

            return {
                'exito': True,
                'mensaje': f'Respaldo creado exitosamente (v{nueva_version})',
                'respaldo': respaldo,
                'tamanio_mb': tamanio_mb,
                'checksum': checksum_sql
            }

        except Exception as e:
            logger.exception(f"Error al crear respaldo: {str(e)}")
            if 'respaldo' in locals():
                respaldo.estado = 'F'
                respaldo.save()
            return {'exito': False, 'mensaje': f'Error inesperado al crear respaldo: {str(e)}'}

    @staticmethod
    def validar_respaldo_completo(respaldo_id):
        try:
            respaldo = Respaldo.objects.get(id_respaldo=respaldo_id)
            validaciones = {
                'archivo_existe': os.path.exists(respaldo.ruta_archivo),
                'integridad': None,
                'tamanio_valido': respaldo.tamanio > 0,
                'estado_completado': respaldo.estado == 'C',
                'encriptado': respaldo.encriptado,
                'valido': False,
                'advertencias': [],
                'errores': []
            }

            if validaciones['archivo_existe']:
                resultado_integridad = RespaldoValidator.validar_integridad(respaldo)
                validaciones['integridad'] = resultado_integridad['valido']
                if not resultado_integridad['valido']:
                    validaciones['errores'].append(resultado_integridad['mensaje'])
            else:
                validaciones['errores'].append('El archivo de respaldo no existe')

            if respaldo.encriptado:
                validaciones['advertencias'].append('Este respaldo está encriptado, necesitará la contraseña correcta')

            dias_antiguedad = (timezone.now() - respaldo.fecha_creacion).days
            if dias_antiguedad > 30:
                validaciones['advertencias'].append(f'Este respaldo tiene {dias_antiguedad} días de antigüedad')

            validaciones['valido'] = (
                validaciones['archivo_existe'] and
                validaciones['tamanio_valido'] and
                validaciones['estado_completado'] and
                (validaciones['integridad'] is None or validaciones['integridad'])
            )
            return validaciones

        except Respaldo.DoesNotExist:
            return {'valido': False, 'errores': ['El respaldo no existe']}
        except Exception as e:
            logger.exception(f"Error al validar respaldo: {str(e)}")
            return {'valido': False, 'errores': [f'Error al validar: {str(e)}']}

    @staticmethod
    def restaurar_respaldo(respaldo_id, password=None, forzar=False, archivo_temporal=None):
        archivo_temp_creado = None
        try:
            respaldo = Respaldo.objects.get(id_respaldo=respaldo_id)

            if not os.path.exists(respaldo.ruta_archivo):
                return {'exito': False, 'mensaje': f'El archivo de respaldo no existe en la ruta: {respaldo.ruta_archivo}'}

            if not forzar:
                validacion = RespaldoManager.validar_respaldo_completo(respaldo_id)
                if not validacion['valido']:
                    return {
                        'exito': False,
                        'requiere_confirmacion': len(validacion['advertencias']) > 0,
                        'mensaje': 'El respaldo tiene problemas de validación',
                        'errores': validacion['errores'],
                        'advertencias': validacion['advertencias']
                    }

            archivo_restaurar = None

            if archivo_temporal and os.path.exists(archivo_temporal):
                archivo_restaurar = archivo_temporal
            elif respaldo.encriptado:
                if not password:
                    return {'exito': False, 'mensaje': 'El respaldo está encriptado y no se proporcionó contraseña ni archivo temporal'}
                
                archivo_temp_creado = os.path.join(
                    os.path.dirname(respaldo.ruta_archivo),
                    f'temp_restore_{respaldo.id_respaldo}_{int(timezone.now().timestamp())}.sql'
                )
                
                from apl_euphoria.encryption_system import RespaldoEncryptionSystem
                resultado_desc = RespaldoEncryptionSystem.decrypt_file(respaldo.ruta_archivo, archivo_temp_creado, password)

                if not resultado_desc['exito']:
                    return {'exito': False, 'mensaje': f"Error al desencriptar: {resultado_desc.get('mensaje', 'Contraseña incorrecta')}"}
                archivo_restaurar = archivo_temp_creado
            else:
                archivo_restaurar = respaldo.ruta_archivo

            if not archivo_restaurar or not os.path.exists(archivo_restaurar):
                return {'exito': False, 'mensaje': f'Error: el archivo SQL no existe en la ruta: {archivo_restaurar}'}

            db_config = settings.DATABASES['default']
            db_engine = db_config.get('ENGINE', '')

            if 'mysql' not in db_engine.lower():
                return {'exito': False, 'mensaje': f'La restauración solo está disponible para MySQL. Motor actual: {db_engine}'}

            db_name = db_config['NAME']
            db_user = db_config.get('USER', 'root')
            db_password = db_config.get('PASSWORD', '')
            db_host = db_config.get('HOST', 'localhost')
            db_port = db_config.get('PORT', '3306')

            # Crear archivo temporal para la contraseña
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', delete=False) as temp_cnf:
                temp_cnf.write(f"[client]\nuser={db_user}\npassword={db_password}\nhost={db_host}\nport={db_port}\n")
                temp_cnf_path = temp_cnf.name
            os.chmod(temp_cnf_path, 0o600)

            cmd = [
                'mysql',
                f'--defaults-extra-file={temp_cnf_path}',
                '--default-character-set=utf8mb4',
                '--force'
            ]

            # Desactivar SSL en desarrollo de forma segura
            if getattr(settings, 'DEBUG', False):
                cmd.append('--skip-ssl')

            cmd.append(db_name)

            try:
                # ⚠️ IMPORTANTE: Pasar el archivo directamente (sin leerlo en memoria)
                with open(archivo_restaurar, 'rb') as f:
                    result = subprocess.run(
                        cmd,
                        stdin=f,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        timeout=300
                    )
            except subprocess.TimeoutExpired:
                return {'exito': False, 'mensaje': 'La restauración tardó demasiado tiempo (timeout de 5 minutos)'}
            finally:
                # Limpiar archivo temporal de credenciales
                if os.path.exists(temp_cnf_path):
                    os.remove(temp_cnf_path)

            if archivo_temp_creado and os.path.exists(archivo_temp_creado):
                try:
                    os.remove(archivo_temp_creado)
                except Exception as e:
                    logger.warning(f"No se pudo eliminar archivo temporal: {e}")

            if result.returncode != 0:
                error_msg = result.stderr.decode('utf-8', errors='ignore').strip() if result.stderr else 'Error desconocido'
                return {'exito': False, 'mensaje': f'Error al restaurar: {error_msg[:500]}'}

            return {'exito': True, 'mensaje': f'Respaldo v{respaldo.version} restaurado exitosamente'}

        except Respaldo.DoesNotExist:
            return {'exito': False, 'mensaje': f'El respaldo con ID {respaldo_id} no existe'}
        except Exception as e:
            logger.exception(f"Error inesperado al restaurar respaldo {respaldo_id}")
            if archivo_temp_creado and os.path.exists(archivo_temp_creado):
                try:
                    os.remove(archivo_temp_creado)
                except:
                    pass
            return {'exito': False, 'mensaje': f'Error inesperado: {str(e)[:500]}'}