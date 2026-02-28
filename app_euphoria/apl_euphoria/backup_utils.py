"""
Utilidades para manejo de respaldos de la base de datos
Incluye funcionalidades de creación, restauración, validación y encriptación
"""

import os
import subprocess
import hashlib
import logging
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
        """
        Encripta un archivo usando openssl

        Args:
            archivo_origen: Ruta del archivo a encriptar
            archivo_destino: Ruta donde guardar el archivo encriptado
            password: Contraseña para encriptar

        Returns:
            dict: {'exito': bool, 'mensaje': str}
        """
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
            else:
                return {'exito': False, 'mensaje': f'Error al encriptar: {result.stderr}'}

        except Exception as e:
            return {'exito': False, 'mensaje': f'Error al encriptar archivo: {str(e)}'}

    @staticmethod
    def desencriptar_archivo(archivo_origen, archivo_destino, password):
        """
        Desencripta un archivo usando openssl

        Args:
            archivo_origen: Ruta del archivo encriptado
            archivo_destino: Ruta donde guardar el archivo desencriptado
            password: Contraseña para desencriptar

        Returns:
            dict: {'exito': bool, 'mensaje': str}
        """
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
            else:
                return {'exito': False, 'mensaje': f'Error al desencriptar: {result.stderr}'}

        except Exception as e:
            return {'exito': False, 'mensaje': f'Error al desencriptar archivo: {str(e)}'}


class RespaldoValidator:
    """Clase para validar la integridad y compatibilidad de respaldos"""

    @staticmethod
    def calcular_checksum(archivo):
        """
        Calcula el checksum SHA256 de un archivo

        Args:
            archivo: Ruta del archivo

        Returns:
            str: Checksum del archivo
        """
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
        """
        Valida la integridad de un respaldo comparando su checksum

        Args:
            respaldo: Instancia del modelo Respaldo

        Returns:
            dict: {'valido': bool, 'mensaje': str}
        """
        try:
            if not os.path.exists(respaldo.ruta_archivo):
                return {'valido': False, 'mensaje': 'El archivo de respaldo no existe'}

            # Verificar si tiene checksum_sha256 o checksum
            checksum_guardado = respaldo.checksum_sha256 or respaldo.checksum

            if not checksum_guardado:
                return {'valido': False, 'mensaje': 'El respaldo no tiene checksum registrado'}

            checksum_actual = RespaldoValidator.calcular_checksum(respaldo.ruta_archivo)

            # Comparar con el checksum completo si está disponible
            if respaldo.checksum_sha256 and checksum_actual == respaldo.checksum_sha256:
                return {'valido': True, 'mensaje': 'Integridad verificada correctamente'}
            # Fallback: comparar con los primeros 32 caracteres si solo hay checksum corto
            elif respaldo.checksum and checksum_actual[:32] == respaldo.checksum:
                return {'valido': True, 'mensaje': 'Integridad verificada correctamente'}
            else:
                return {'valido': False, 'mensaje': 'El checksum no coincide, el archivo puede estar corrupto'}

        except Exception as e:
            return {'valido': False, 'mensaje': f'Error al validar integridad: {str(e)}'}


class RespaldoManager:
    """Clase principal para gestionar respaldos de la base de datos"""

    @staticmethod
    def crear_respaldo_completo(descripcion='', usuario=None, encriptar=False, password=None):
        """
        Crea un respaldo completo de la base de datos

        Args:
            descripcion: Descripción del respaldo
            usuario: Usuario que crea el respaldo
            encriptar: Si el respaldo debe ser encriptado
            password: Contraseña para encriptar (requerida si encriptar=True)

        Returns:
            dict: {'exito': bool, 'mensaje': str, 'respaldo': Respaldo, 'tamanio_mb': float, 'checksum': str}
        """
        try:
            # Crear directorio de respaldos si no existe
            respaldos_dir = os.path.join(settings.BASE_DIR, 'backups')
            os.makedirs(respaldos_dir, exist_ok=True)

            # Generar nombre del archivo
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'backup_{timestamp}.sql'
            if encriptar:
                filename += '.enc'

            filepath = os.path.join(respaldos_dir, filename)
            filepath_temp = filepath + '.tmp'

            # Obtener versión (siguiente número de versión)
            ultima_version = Respaldo.objects.aggregate(models.Max('version'))['version__max'] or 0
            nueva_version = ultima_version + 1

            # Crear registro de respaldo
            respaldo = Respaldo.objects.create(
                nombre_archivo=filename,
                ruta_archivo=filepath,
                estado='P',  # En proceso
                tipo='M' if usuario else 'A',  # Manual o Automático
                origen='W',  # Web
                usuario=usuario,
                descripcion=descripcion or f'Respaldo creado el {datetime.now().strftime("%d/%m/%Y %H:%M")}',
                tamanio=0,
                version=nueva_version,
                encriptado=encriptar
            )

            # Obtener configuración de la base de datos
            db_config = settings.DATABASES['default']
            db_name = db_config['NAME']
            db_user = db_config['USER']
            db_password = db_config['PASSWORD']
            db_host = db_config.get('HOST', 'localhost')
            db_port = db_config.get('PORT', '3306')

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
                '--add-drop-database',
                '--skip-ssl',  # Desactivar SSL para evitar errores de certificados autofirmados
                '--databases',
                db_name
            ]

            # Ejecutar mysqldump
            archivo_sql = filepath_temp if encriptar else filepath

            with open(archivo_sql, 'w', encoding='utf-8') as f:
                result = subprocess.run(
                    cmd,
                    stdout=f,
                    stderr=subprocess.PIPE,
                    text=True
                )

            if result.returncode != 0:
                respaldo.estado = 'F'  # Fallido
                respaldo.save()
                return {
                    'exito': False,
                    'mensaje': f'Error al crear respaldo: {result.stderr}'
                }

            # Calcular checksum del archivo SQL ANTES de encriptar
            checksum_sql = RespaldoValidator.calcular_checksum(archivo_sql)
            file_size_sql = os.path.getsize(archivo_sql)

            # Encriptar si es necesario
            if encriptar:
                resultado_enc = RespaldoEncryption.encriptar_archivo(
                    archivo_sql, filepath, password
                )

                # Eliminar archivo temporal
                if os.path.exists(archivo_sql):
                    os.remove(archivo_sql)

                if not resultado_enc['exito']:
                    respaldo.estado = 'F'
                    respaldo.save()
                    return {
                        'exito': False,
                        'mensaje': resultado_enc['mensaje']
                    }

                # Después de encriptar, actualizar el tamaño al del archivo encriptado
                file_size = os.path.getsize(filepath)
            else:
                file_size = file_size_sql

            # Actualizar registro con checksum del SQL (no del encriptado)
            respaldo.estado = 'C'  # Completado
            respaldo.tamanio = file_size
            respaldo.checksum_sha256 = checksum_sql  # Guardar checksum completo del SQL
            respaldo.checksum = checksum_sql[:32]  # Guardar también versión corta
            respaldo.save()

            tamanio_mb = round(file_size / (1024 * 1024), 2)

            logger.info(f"Respaldo {respaldo.id_respaldo} creado exitosamente. Tamaño: {tamanio_mb} MB, Checksum: {checksum_sql[:16]}...")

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

            return {
                'exito': False,
                'mensaje': f'Error inesperado al crear respaldo: {str(e)}'
            }

    @staticmethod
    def validar_respaldo_completo(respaldo_id):
        """
        Valida un respaldo antes de restaurar

        Args:
            respaldo_id: ID del respaldo a validar

        Returns:
            dict: Información de validación
        """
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

            # Validar integridad
            if validaciones['archivo_existe']:
                resultado_integridad = RespaldoValidator.validar_integridad(respaldo)
                validaciones['integridad'] = resultado_integridad['valido']

                if not resultado_integridad['valido']:
                    validaciones['errores'].append(resultado_integridad['mensaje'])
            else:
                validaciones['errores'].append('El archivo de respaldo no existe')

            # Advertencias
            if respaldo.encriptado:
                validaciones['advertencias'].append('Este respaldo está encriptado, necesitará la contraseña correcta')

            # Calcular días de antigüedad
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
            return {
                'valido': False,
                'errores': ['El respaldo no existe']
            }
        except Exception as e:
            logger.exception(f"Error al validar respaldo: {str(e)}")
            return {
                'valido': False,
                'errores': [f'Error al validar: {str(e)}']
            }

    @staticmethod
    def restaurar_respaldo(respaldo_id, password=None, forzar=False, archivo_temporal=None):
        """
        Restaura un respaldo de la base de datos

        Args:
            respaldo_id: ID del respaldo a restaurar
            password: Contraseña para desencriptar (si es necesario)
            forzar: Forzar restauración incluso con advertencias
            archivo_temporal: Ruta a archivo ya desencriptado (para restauraciones pendientes)

        Returns:
            dict: {'exito': bool, 'mensaje': str, 'respaldo_seguridad': Respaldo}
        """
        archivo_temp_creado = None
        try:
            respaldo = Respaldo.objects.get(id_respaldo=respaldo_id)

            # Validar que el archivo existe
            if not os.path.exists(respaldo.ruta_archivo):
                return {
                    'exito': False,
                    'mensaje': f'El archivo de respaldo no existe en la ruta: {respaldo.ruta_archivo}'
                }

            # Validar respaldo si no se está forzando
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

            logger.info(f"Iniciando restauración de respaldo {respaldo_id} v{respaldo.version}")

            # Determinar archivo a restaurar
            archivo_restaurar = None

            # Caso 1: Hay archivo temporal (respaldo encriptado ya desencriptado)
            if archivo_temporal and os.path.exists(archivo_temporal):
                archivo_restaurar = archivo_temporal
                logger.info(f"✅ Usando archivo temporal desencriptado: {archivo_temporal}")

            # Caso 2: Respaldo encriptado pero no hay archivo temporal
            elif respaldo.encriptado:
                if not password:
                    return {
                        'exito': False,
                        'mensaje': 'El respaldo está encriptado y no se proporcionó contraseña ni archivo temporal'
                    }

                logger.info("🔓 Desencriptando respaldo...")
                archivo_temp_creado = os.path.join(
                    os.path.dirname(respaldo.ruta_archivo),
                    f'temp_restore_{respaldo.id_respaldo}_{int(timezone.now().timestamp())}.sql'
                )

                from apl_euphoria.encryption_system import RespaldoEncryptionSystem
                resultado_desc = RespaldoEncryptionSystem.decrypt_file(
                    respaldo.ruta_archivo,
                    archivo_temp_creado,
                    password
                )

                if not resultado_desc['exito']:
                    return {
                        'exito': False,
                        'mensaje': f"Error al desencriptar: {resultado_desc.get('mensaje', 'Contraseña incorrecta')}"
                    }

                archivo_restaurar = archivo_temp_creado
                logger.info(f"✅ Respaldo desencriptado: {archivo_temp_creado}")

            # Caso 3: Respaldo no encriptado
            else:
                archivo_restaurar = respaldo.ruta_archivo
                logger.info(f"📄 Usando archivo original: {respaldo.ruta_archivo}")

            # Verificar que el archivo SQL existe
            if not archivo_restaurar or not os.path.exists(archivo_restaurar):
                return {
                    'exito': False,
                    'mensaje': f'Error: el archivo SQL no existe en la ruta: {archivo_restaurar}'
                }

            # Obtener configuración de la base de datos
            db_config = settings.DATABASES['default']
            db_engine = db_config.get('ENGINE', '')

            # Verificar si es MySQL
            if 'mysql' not in db_engine.lower():
                logger.error(f"Motor de base de datos no soportado: {db_engine}")
                return {
                    'exito': False,
                    'mensaje': f'La restauración solo está disponible para MySQL. Motor actual: {db_engine}'
                }

            # Configuración MySQL
            db_name = db_config['NAME']
            db_user = db_config.get('USER', 'root')
            db_password = db_config.get('PASSWORD', '')
            db_host = db_config.get('HOST', 'localhost')
            db_port = db_config.get('PORT', '3306')

            logger.info(f"Restaurando en MySQL: {db_host}:{db_port}/{db_name}")

            # Construir comando MySQL
            cmd = [
                'mysql',
                f'--host={db_host}',
                f'--port={db_port}',
                f'--user={db_user}',
            ]

            if db_password:
                cmd.append(f'--password={db_password}')

            # Desactivar SSL en desarrollo para evitar errores de certificados
            try:
                from django.conf import settings as dj_settings
                if getattr(dj_settings, 'DEBUG', False):
                    # Detectar soporte de --ssl-mode
                    try:
                        help_out = subprocess.run(
                            ['mysql', '--help'],
                            stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE,
                            text=True,
                            timeout=5
                        )
                        help_text = (help_out.stdout or '') + (help_out.stderr or '')
                        if '--ssl-mode' in help_text:
                            cmd.append('--ssl-mode=DISABLED')
                            logger.info("✅ Usando --ssl-mode=DISABLED")
                        else:
                            # Fallback para clientes antiguos (MariaDB, MySQL < 5.7)
                            cmd.append('--skip-ssl')
                            logger.info("✅ Usando --skip-ssl (fallback)")
                    except Exception as e:
                        # Si fallo al detectar, usar fallback más amplio
                        cmd.append('--skip-ssl')
                        logger.warning(f"⚠️ Error al detectar soporte SSL, usando --skip-ssl: {e}")
            except Exception:
                pass

            cmd.extend([
                '--default-character-set=utf8mb4',
                '--force',  # Continuar aunque haya errores menores
                db_name
            ])

            logger.info("Ejecutando restauración...")

            # Ejecutar restauración
            try:
                with open(archivo_restaurar, 'r', encoding='utf-8', errors='ignore') as f:
                    result = subprocess.run(
                        cmd,
                        stdin=f,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        timeout=300  # Timeout de 5 minutos
                    )
            except subprocess.TimeoutExpired:
                return {
                    'exito': False,
                    'mensaje': 'La restauración tardó demasiado tiempo (timeout de 5 minutos)'
                }

            # Limpiar archivo temporal si se creó
            if archivo_temp_creado and os.path.exists(archivo_temp_creado):
                try:
                    os.remove(archivo_temp_creado)
                    logger.info("Archivo temporal eliminado")
                except Exception as e:
                    logger.warning(f"No se pudo eliminar archivo temporal: {e}")

            # Verificar resultado
            if result.returncode != 0:
                error_msg = result.stderr.strip() if result.stderr else 'Error desconocido'
                logger.error(f"Error en restauración: {error_msg}")
                return {
                    'exito': False,
                    'mensaje': f'Error al restaurar: {error_msg[:500]}'  # Limitar tamaño del mensaje
                }

            logger.info(f"✅ Respaldo {respaldo_id} v{respaldo.version} restaurado exitosamente")

            return {
                'exito': True,
                'mensaje': f'Respaldo v{respaldo.version} restaurado exitosamente'
            }

        except Respaldo.DoesNotExist:
            logger.error(f"Respaldo {respaldo_id} no existe")
            return {
                'exito': False,
                'mensaje': f'El respaldo con ID {respaldo_id} no existe'
            }
        except Exception as e:
            logger.exception(f"Error inesperado al restaurar respaldo {respaldo_id}")

            # Limpiar archivo temporal si existe
            if archivo_temp_creado and os.path.exists(archivo_temp_creado):
                try:
                    os.remove(archivo_temp_creado)
                except:
                    pass

            return {
                'exito': False,
                'mensaje': f'Error inesperado: {str(e)[:500]}'
            }
