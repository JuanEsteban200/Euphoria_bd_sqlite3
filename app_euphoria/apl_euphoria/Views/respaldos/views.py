import os
import subprocess
import shutil
import logging
from datetime import datetime, timedelta
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db import connection, models, transaction, IntegrityError
from django.http import JsonResponse, FileResponse
from django.shortcuts import redirect, get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST, require_http_methods
from django.views.generic import ListView
from apl_euphoria.models import Respaldo
from .forms import SubirRespaldoForm, RestaurarRespaldoForm
from apl_euphoria.backup_utils import (
    RespaldoManager,
    RespaldoValidator,
    RespaldoEncryption
)

# Configurar logger
logger = logging.getLogger(__name__)


def encontrar_mysql_binarios():
    """
    Busca la ubicación de mysqldump y mysql en el sistema.
    Soporta tanto entornos Docker como instalaciones locales de Windows.
    """
    # Primero intentar buscar en PATH (funciona en Docker y Linux)
    mysqldump_path = shutil.which('mysqldump')
    mysql_path = shutil.which('mysql')

    if mysqldump_path and mysql_path:
        logger.info(f"MySQL binarios encontrados en PATH: {mysqldump_path}, {mysql_path}")
        return mysqldump_path, mysql_path

    # Si estamos en Windows, buscar en rutas comunes
    if os.name == 'nt':  # Windows
        rutas_comunes = [
            r'C:\Program Files\MySQL\MySQL Server 8.0\bin',
            r'C:\Program Files\MySQL\MySQL Server 5.7\bin',
            r'C:\xampp\mysql\bin',
            r'C:\wamp64\bin\mysql\mysql8.0.30\bin',
            r'C:\wamp64\bin\mysql\mysql8.0.31\bin',
            r'C:\wamp\bin\mysql\mysql8.0.30\bin',
            r'C:\laragon\bin\mysql\mysql-8.0.30-winx64\bin',
        ]

        for ruta in rutas_comunes:
            mysqldump_exe = os.path.join(ruta, 'mysqldump.exe')
            mysql_exe = os.path.join(ruta, 'mysql.exe')

            if os.path.exists(mysqldump_exe) and os.path.exists(mysql_exe):
                logger.info(f"MySQL binarios encontrados en Windows: {ruta}")
                return mysqldump_exe, mysql_exe

    logger.error("No se encontraron los binarios de MySQL en el sistema")
    return None, None


class EsAdministradorMixin(UserPassesTestMixin):
    """Mixin para verificar que el usuario es administrador o superusuario"""

    def test_func(self):
        # Permitir acceso a superusuarios y administradores
        return self.request.user.is_superuser or hasattr(self.request.user, 'administrador')

    def handle_no_permission(self):
        messages.error(self.request, "No tienes permisos para acceder a esta funcionalidad.")
        return redirect('apl_euphoria:dashboard')


class RespaldoListView(LoginRequiredMixin, EsAdministradorMixin, ListView):
    """Vista para listar todos los respaldos con filtros avanzados"""
    model = Respaldo
    template_name = "Respaldosbk/Listar.html"
    context_object_name = 'respaldos'
    paginate_by = 20

    def get_queryset(self):
        """Obtiene y filtra los respaldos"""
        qs = Respaldo.objects.all()

        # Filtros
        estado = self.request.GET.get('estado', '').strip()
        tipo = self.request.GET.get('tipo', '').strip()
        origen = self.request.GET.get('origen', '').strip()
        desde = self.request.GET.get('desde', '').strip()
        hasta = self.request.GET.get('hasta', '').strip()

        if estado:
            qs = qs.filter(estado=estado)
        if tipo:
            qs = qs.filter(tipo=tipo)
        if origen:
            qs = qs.filter(origen=origen)
        if desde:
            try:
                fecha_desde = datetime.strptime(desde, '%Y-%m-%d').date()
                qs = qs.filter(fecha_creacion__date__gte=fecha_desde)
            except ValueError:
                logger.warning(f"Fecha 'desde' inválida: {desde}")
        if hasta:
            try:
                fecha_hasta = datetime.strptime(hasta, '%Y-%m-%d').date()
                qs = qs.filter(fecha_creacion__date__lte=fecha_hasta)
            except ValueError:
                logger.warning(f"Fecha 'hasta' inválida: {hasta}")

        return qs.order_by('-fecha_creacion')

    def get_context_data(self, **kwargs):
        from apl_euphoria.models import RestauracionPendiente

        context = super().get_context_data(**kwargs)
        # Estadísticas
        context['total_respaldos'] = Respaldo.objects.count()
        context['respaldos_completados'] = Respaldo.objects.filter(estado='C').count()
        context['respaldos_fallidos'] = Respaldo.objects.filter(estado='F').count()
        context['respaldos_antiguos'] = Respaldo.objects.filter(
            fecha_creacion__lt=timezone.now() - timedelta(days=30)
        ).count()

        # Calcular espacio total usado
        total_size = sum(b.tamanio for b in Respaldo.objects.filter(estado='C'))
        context['espacio_total_mb'] = round(total_size / (1024 * 1024), 2)
        
        # Estadísticas de versionado
        context['ultima_version'] = Respaldo.objects.aggregate(models.Max('version'))['version__max'] or 0

        # CAMBIO: Respaldos restaurados en lugar de encriptados
        context['respaldos_restaurados'] = Respaldo.objects.filter(estado='R').count()

        # Respaldos validados = aquellos que tienen checksum_sha256
        context['respaldos_validados'] = Respaldo.objects.exclude(checksum_sha256__isnull=True).exclude(checksum_sha256='').count()

        # Version Django actual
        import django
        context['django_version_actual'] = django.get_version()

        # Contar restauraciones pendientes
        context['restauraciones_pendientes_count'] = RestauracionPendiente.objects.filter(estado='P').count()

        return context


@login_required
@require_POST
def crear_respaldo(request):
    """Vista para crear un respaldo manual de la base de datos con versionado y validaciones"""

    # Verificar permisos
    if not (request.user.is_superuser or hasattr(request.user, 'administrador')):
        logger.warning(f"Usuario {request.user.username} intentó crear respaldo sin permisos")
        return JsonResponse({
            'success': False,
            'message': 'Solo los administradores pueden crear respaldos.'
        }, status=403)

    try:
        # Obtener administrador si existe
        administrador = None
        if hasattr(request.user, 'administrador'):
            administrador = request.user.administrador

        nombre_usuario = administrador.nombre if administrador else request.user.username

        # Obtener parámetros opcionales
        encriptar = request.POST.get('encriptar', 'false').lower() == 'true'
        password = request.POST.get('password', '')
        descripcion = request.POST.get('descripcion', f'respaldo manual creado por {nombre_usuario}')

        # Validar password si se solicita encriptación
        if encriptar and not password:
            return JsonResponse({
                'success': False,
                'message': 'Debe proporcionar un password para encriptar el respaldo'
            }, status=400)

        logger.info(f"Iniciando creación de respaldo por usuario {nombre_usuario} (encriptar: {encriptar})")

        # Usar el nuevo RespaldoManager
        resultado = RespaldoManager.crear_respaldo_completo(
            descripcion=descripcion,
            usuario=administrador,
            encriptar=encriptar,
            password=password if encriptar else None
        )

        if resultado['exito']:
            respaldo = resultado['respaldo']
            logger.info(f"Respaldo {respaldo.id_respaldo} v{respaldo.version} creado exitosamente. Tamaño: {resultado['tamanio_mb']} MB")

            # Limpiar respaldos antiguos en segundo plano
            try:
                limpiar_respaldos_antiguos()
            except Exception as e:
                logger.warning(f"Error al limpiar respaldos antiguos: {e}")

            return JsonResponse({
                'success': True,
                'message': resultado['mensaje'],
                'respaldo_id': respaldo.id_respaldo,
                'version': respaldo.version,
                'filename': respaldo.nombre_archivo,
                'size_mb': resultado['tamanio_mb'],
                'checksum': resultado['checksum'],
                'django_version': respaldo.django_version,
                'git_commit': respaldo.git_commit[:8] if respaldo.git_commit else None,
                'encriptado': respaldo.encriptado
            })
        else:
            logger.error(f"Fallo al crear respaldo: {resultado['mensaje']}")
            return JsonResponse({
                'success': False,
                'message': resultado['mensaje']
            }, status=500)

    except Exception as e:
        error_message = str(e)

        logger.exception(f"Error inesperado al crear respaldo: {error_message}")

        return JsonResponse({
            'success': False,
            'message': f'Error inesperado: {error_message}'
        }, status=500)


@login_required
def descargar_respaldo(request, respaldo_id):
    """Vista para descargar un backup - ENCRIPTADO AUTOMÁTICAMENTE"""

    # Verificar permisos
    if not (request.user.is_superuser or hasattr(request.user, 'administrador')):
        messages.error(request, 'Solo los administradores pueden descargar respaldos.')
        return redirect('apl_euphoria:respaldo_lista')

    respaldo = get_object_or_404(Respaldo, id_respaldo=respaldo_id)

    if not os.path.exists(respaldo.ruta_archivo):
        logger.error(f"Archivo de respaldo {respaldo_id} no existe en {respaldo.ruta_archivo}")
        messages.error(request, 'El archivo de respaldo no existe en el sistema.')
        return redirect('apl_euphoria:respaldo_lista')

    try:
        from apl_euphoria.encryption_system import RespaldoEncryptionSystem, INTERNAL_DOWNLOAD_PASSWORD

        logger.info(f"Usuario {request.user.username} descargando respaldo {respaldo_id}")

        # Crear archivo temporal encriptado
        archivo_original = respaldo.ruta_archivo
        archivo_encriptado = archivo_original + '.encrypted.tmp'

        # Encriptar con contraseña interna
        logger.info(f"Encriptando respaldo {respaldo_id} con contraseña interna...")
        resultado = RespaldoEncryptionSystem.encrypt_file(
            archivo_original,
            archivo_encriptado,
            password=INTERNAL_DOWNLOAD_PASSWORD
        )

        if not resultado['exito']:
            logger.error(f"Error al encriptar respaldo {respaldo_id}: {resultado['mensaje']}")
            messages.error(request, f'Error al preparar descarga: {resultado["mensaje"]}')
            return redirect('apl_euphoria:respaldo_lista')

        # Guardar hash de encriptación
        respaldo.hash_descarga = resultado['hash']
        respaldo.descargado_encriptado = True
        respaldo.save()

        logger.info(f"Respaldo {respaldo_id} encriptado exitosamente. Hash: {resultado['hash'][:16]}...")

        # Enviar archivo encriptado
        response = FileResponse(
            open(archivo_encriptado, 'rb'),
            as_attachment=True,
            filename=f"{respaldo.nombre_archivo}.encrypted"
        )
        response['Content-Length'] = os.path.getsize(archivo_encriptado)
        response['Content-Type'] = 'application/octet-stream'

        # Agregar header con información de encriptación
        response['X-Encrypted'] = 'true'
        response['X-Encryption-Method'] = 'AES-256-CBC'
        response['X-Key-Derivation'] = 'PBKDF2-SHA256'
        response['X-File-Hash'] = resultado['hash']

        # Limpiar archivo temporal después de la descarga (se hará en segundo plano)
        import threading
        def cleanup():
            import time
            time.sleep(10)  # Esperar 10 segundos
            try:
                if os.path.exists(archivo_encriptado):
                    os.remove(archivo_encriptado)
                    logger.info(f"Archivo temporal encriptado eliminado: {archivo_encriptado}")
            except Exception as e:
                logger.error(f"Error al eliminar archivo temporal: {e}")

        threading.Thread(target=cleanup, daemon=True).start()

        messages.success(request, f'⚠️ IMPORTANTE: El archivo está ENCRIPTADO. Contraseña: {INTERNAL_DOWNLOAD_PASSWORD}')

        return response

    except Exception as e:
        logger.exception(f"Error al descargar respaldo {respaldo_id}: {e}")
        messages.error(request, f'Error al descargar el respaldo: {str(e)}')
        return redirect('apl_euphoria:respaldo_lista')


@login_required
@require_POST
def eliminar_respaldo(request, respaldo_id):
    """Vista para eliminar un backup - ELIMINA ARCHIVO FÍSICO Y REGISTRO"""

    # Verificar permisos
    if not (request.user.is_superuser or hasattr(request.user, 'administrador')):
        logger.warning(f"Usuario {request.user.username} intentó eliminar respaldo sin permisos")
        return JsonResponse({
            'success': False,
            'message': 'Solo los administradores pueden eliminar respaldos.'
        }, status=403)

    respaldo = get_object_or_404(Respaldo, id_respaldo=respaldo_id)
    nombre = respaldo.nombre_archivo
    ruta = respaldo.ruta_archivo

    try:
        archivos_eliminados = []
        archivos_no_encontrados = []

        # 1. Eliminar archivo principal
        if os.path.exists(ruta):
            try:
                os.remove(ruta)
                archivos_eliminados.append(ruta)
                logger.info(f"✅ Archivo principal eliminado: {ruta}")
            except Exception as e:
                logger.error(f"❌ Error al eliminar archivo principal {ruta}: {e}")
                raise
        else:
            archivos_no_encontrados.append(ruta)
            logger.warning(f"⚠️ Archivo principal no encontrado: {ruta}")

        # 2. Eliminar posibles archivos temporales relacionados
        archivos_temp = [
            ruta + '.tmp',
            ruta + '.temp',
            ruta.replace('.enc', '') if ruta.endswith('.enc') else None,  # Versión sin encriptar
        ]

        for archivo_temp in archivos_temp:
            if archivo_temp and os.path.exists(archivo_temp):
                try:
                    os.remove(archivo_temp)
                    archivos_eliminados.append(archivo_temp)
                    logger.info(f"✅ Archivo temporal eliminado: {archivo_temp}")
                except Exception as e:
                    logger.warning(f"⚠️ No se pudo eliminar archivo temporal {archivo_temp}: {e}")

        # 3. Eliminar registro de la base de datos PERMANENTEMENTE
        respaldo.delete()
        logger.info(f"✅ Registro de respaldo {respaldo_id} ({nombre}) eliminado de la base de datos")

        # 4. Log final
        logger.info(f"🗑️ Respaldo {respaldo_id} ELIMINADO COMPLETAMENTE por {request.user.username}")
        logger.info(f"   - Archivos eliminados: {len(archivos_eliminados)}")
        logger.info(f"   - Archivos no encontrados: {len(archivos_no_encontrados)}")

        mensaje = f'Respaldo "{nombre}" eliminado exitosamente.'
        if archivos_no_encontrados:
            mensaje += f' (Nota: {len(archivos_no_encontrados)} archivo(s) ya no existía(n))'

        return JsonResponse({
            'success': True,
            'message': mensaje,
            'archivos_eliminados': len(archivos_eliminados),
            'archivos_no_encontrados': len(archivos_no_encontrados)
        })

    except Exception as e:
        logger.exception(f"❌ Error al eliminar respaldo {respaldo_id}: {e}")
        return JsonResponse({
            'success': False,
            'message': f'Error al eliminar el respaldo: {str(e)}'
        }, status=500)


@login_required
@require_http_methods(["GET", "POST"])
def restaurar_respaldo(request, respaldo_id):
    """Vista para restaurar un backup - SIN USAR LA BASE DE DATOS"""
    from apl_euphoria.restauracion_historial import RestauracionHistorial
    import json

    # Verificar permisos
    if not (request.user.is_superuser or hasattr(request.user, 'administrador')):
        logger.warning(f"Usuario {request.user.username} intentó restaurar respaldo sin permisos")
        if request.method == 'POST':
            return JsonResponse({
                'success': False,
                'message': 'Solo los administradores pueden restaurar respaldos.'
            }, status=403)
        else:
            messages.error(request, 'Solo los administradores pueden restaurar respaldos.')
            return redirect('apl_euphoria:respaldo_lista')

    respaldo = get_object_or_404(Respaldo, id_respaldo=respaldo_id)

    if request.method == 'GET':
        # Mostrar página de validación antes de restaurar
        validacion = RespaldoManager.validar_respaldo_completo(respaldo_id)

        context = {
            'respaldo': respaldo,
            'validacion': validacion,
            'form': RestaurarRespaldoForm(initial={'respaldo_id': respaldo_id})
        }

        return render(request, 'Respaldosbk/validar_restauracion.html', context)

    # POST - EJECUTAR RESTAURACIÓN DIRECTAMENTE (SIN GUARDAR EN BD)
    form = RestaurarRespaldoForm(request.POST)

    if not form.is_valid():
        errores_detallados = []
        for field, errors in form.errors.items():
            for error in errors:
                errores_detallados.append(f"{field}: {error}")
                logger.error(f"Error de validación en campo '{field}': {error}")

        logger.error(f"Datos recibidos en POST: {request.POST}")
        logger.error(f"Errores de validación: {errores_detallados}")

        return JsonResponse({
            'success': False,
            'message': f'Formulario inválido. Errores: {", ".join(errores_detallados)}',
            'errores': errores_detallados
        }, status=400)

    try:
        # ============================================================
        # PASO 1: VALIDACIONES (SIN TOCAR LA BD)
        # ============================================================

        # Validar que el checkbox esté marcado
        if not form.cleaned_data.get('confirmar', False):
            return JsonResponse({
                'success': False,
                'message': 'Debe marcar el checkbox de confirmación para continuar'
            }, status=400)

        confirmacion = form.cleaned_data.get('confirmacion_texto', '').strip().upper()
        if confirmacion != 'CONFIRMAR':
            return JsonResponse({
                'success': False,
                'message': 'Debe escribir exactamente "CONFIRMAR" para confirmar la operación'
            }, status=400)

        password = form.cleaned_data.get('password')
        forzar = form.cleaned_data.get('forzar_restauracion', False)

        usuario_nombre = request.user.username
        if hasattr(request.user, 'administrador'):
            usuario_nombre = request.user.administrador.nombre

        logger.info(f"🚀 RESTAURACIÓN DIRECTA iniciada por {usuario_nombre} para respaldo {respaldo_id}")

        # ============================================================
        # PASO 2: PREPARAR ARCHIVO (SIN TOCAR LA BD)
        # ============================================================

        archivo_restaurar = None
        archivo_temp_creado = None

        if respaldo.encriptado:
            if not password:
                return JsonResponse({
                    'success': False,
                    'message': 'El respaldo está encriptado. Debe proporcionar la contraseña.'
                }, status=400)

            logger.info("🔓 Desencriptando respaldo...")
            archivo_temp = os.path.join(
                os.path.dirname(respaldo.ruta_archivo),
                f'temp_restore_{respaldo.id_respaldo}_{int(timezone.now().timestamp())}.sql'
            )

            from apl_euphoria.encryption_system import RespaldoEncryptionSystem
            resultado_desc = RespaldoEncryptionSystem.decrypt_file(
                respaldo.ruta_archivo,
                archivo_temp,
                password
            )

            if not resultado_desc['exito']:
                logger.error(f"❌ Error al desencriptar: {resultado_desc.get('mensaje')}")
                return JsonResponse({
                    'success': False,
                    'message': f"Error al desencriptar: {resultado_desc.get('mensaje', 'Contraseña incorrecta')}"
                }, status=400)

            archivo_restaurar = archivo_temp
            archivo_temp_creado = archivo_temp
            logger.info(f"✅ Respaldo desencriptado: {archivo_restaurar}")
        else:
            archivo_restaurar = respaldo.ruta_archivo
            logger.info(f"📄 Usando archivo original: {archivo_restaurar}")

        # ============================================================
        # PASO 3: REGISTRAR EN HISTORIAL JSON (NO EN BD)
        # ============================================================

        logger.info("📝 Registrando en historial JSON...")
        registro_id = RestauracionHistorial.registrar_inicio_restauracion(
            respaldo_id=respaldo.id_respaldo,
            respaldo_nombre=respaldo.nombre_archivo,
            usuario=usuario_nombre,
            archivo_respaldo=archivo_restaurar
        )
        logger.info(f"✅ Registro JSON creado: ID {registro_id}")

        # ============================================================
        # PASO 4: EJECUTAR RESTORE - ÚLTIMO PASO ABSOLUTO
        # ============================================================

        logger.info("⚠️ IMPORTANTE: Ejecutando RESTORE - La BD será sobrescrita")
        logger.info("🔄 RESTORE en proceso...")

        resultado = RespaldoManager.restaurar_respaldo(
            respaldo_id=respaldo.id_respaldo,
            password=None,  # Ya desencriptado
            forzar=True,  # Siempre forzar tras confirmación
            archivo_temporal=archivo_restaurar
        )

        # ============================================================
        # PASO 5: REGISTRAR RESULTADO (DESPUÉS DEL RESTORE)
        # ============================================================

        if resultado['exito']:
            logger.info(f"✅ RESTAURACIÓN COMPLETADA EXITOSAMENTE")
            RestauracionHistorial.registrar_fin_restauracion(
                registro_id=registro_id,
                exito=True,
                mensaje=resultado.get('mensaje', 'Restauración completada')
            )

            # Cambiar el estado del respaldo a Restaurado
            respaldo.estado = 'R'
            respaldo.save()
            logger.info(f"✅ Estado del respaldo {respaldo_id} cambiado a 'Restaurado'")

            mensaje_final = f"✅ {resultado.get('mensaje', 'Respaldo restaurado exitosamente')}"
            success = True
        else:
            logger.error(f"❌ RESTORE FALLÓ: {resultado.get('mensaje')}")
            RestauracionHistorial.registrar_fin_restauracion(
                registro_id=registro_id,
                exito=False,
                mensaje=resultado.get('mensaje', 'Error desconocido')
            )
            mensaje_final = f"❌ {resultado.get('mensaje', 'Error al restaurar')}"
            success = False

        # Limpiar archivo temporal si se creó
        if archivo_temp_creado and os.path.exists(archivo_temp_creado):
            try:
                os.remove(archivo_temp_creado)
                logger.info("🗑️ Archivo temporal eliminado")
            except Exception as e:
                logger.warning(f"⚠️ No se pudo eliminar archivo temporal: {e}")

        return JsonResponse({
            'success': success,
            'message': mensaje_final,
            'registro_id': registro_id
        })

    except Exception as e:
        logger.exception(f"❌ Error inesperado durante restauración del respaldo {respaldo_id}")

        # Limpiar archivo temporal si existe
        if 'archivo_temp_creado' in locals() and archivo_temp_creado and os.path.exists(archivo_temp_creado):
            try:
                os.remove(archivo_temp_creado)
            except:
                pass

        return JsonResponse({
            'success': False,
            'message': f'Error inesperado: {str(e)}'
        }, status=500)

    except Exception as e:
        logger.exception(f"❌ Error al crear restauración pendiente para el respaldo {respaldo_id}")

        return JsonResponse({
            'success': False,
            'message': f'Error inesperado: {str(e)}'
        }, status=500)


def limpiar_respaldos_antiguos():
    """Función para eliminar respaldos con más de 30 días - ELIMINA ARCHIVOS Y REGISTROS"""
    try:
        fecha_limite = timezone.now() - timedelta(days=30)
        respaldos_antiguos = Respaldo.objects.filter(fecha_creacion__lt=fecha_limite)

        contador = 0
        archivos_eliminados_total = 0

        for respaldo in respaldos_antiguos:
            try:
                ruta = respaldo.ruta_archivo

                # 1. Eliminar archivo principal
                if os.path.exists(ruta):
                    os.remove(ruta)
                    archivos_eliminados_total += 1
                    logger.info(f"✅ Archivo antiguo eliminado: {ruta}")

                # 2. Eliminar archivos temporales relacionados
                archivos_temp = [
                    ruta + '.tmp',
                    ruta + '.temp',
                    ruta.replace('.enc', '') if ruta.endswith('.enc') else None,
                ]

                for archivo_temp in archivos_temp:
                    if archivo_temp and os.path.exists(archivo_temp):
                        try:
                            os.remove(archivo_temp)
                            archivos_eliminados_total += 1
                            logger.info(f"✅ Archivo temporal antiguo eliminado: {archivo_temp}")
                        except Exception as e:
                            logger.warning(f"⚠️ No se pudo eliminar archivo temporal {archivo_temp}: {e}")

                # 3. Eliminar registro PERMANENTEMENTE
                respaldo.delete()
                contador += 1

            except Exception as e:
                logger.error(f"❌ Error al eliminar respaldo antiguo {respaldo.id_respaldo}: {e}")

        if contador > 0:
            logger.info(f"🗑️ Se eliminaron {contador} respaldos antiguos (más de 30 días) - {archivos_eliminados_total} archivo(s) físico(s)")

        return contador

    except Exception as e:
        logger.exception(f"❌ Error en limpieza automática de respaldos: {e}")
        return 0




@login_required
@require_POST
def eliminar_respaldos_masivo(request):
    """Vista para eliminar múltiples respaldos seleccionados a la vez"""

    # Verificar permisos
    if not (request.user.is_superuser or hasattr(request.user, 'administrador')):
        logger.warning(f"Usuario {request.user.username} intentó eliminar respaldos en masa sin permisos")
        return JsonResponse({
            'success': False,
            'message': 'Solo los administradores pueden eliminar respaldos.'
        }, status=403)

    import json as _json
    try:
        body = _json.loads(request.body)
        ids = body.get('ids', [])
    except Exception:
        ids = request.POST.getlist('ids')

    if not ids:
        return JsonResponse({'success': False, 'message': 'No se seleccionaron respaldos para eliminar.'}, status=400)

    eliminados = 0
    errores = []
    archivos_eliminados_total = 0

    for respaldo_id in ids:
        try:
            respaldo = Respaldo.objects.get(id_respaldo=respaldo_id)
            ruta = respaldo.ruta_archivo

            # Eliminar archivo principal
            if os.path.exists(ruta):
                os.remove(ruta)
                archivos_eliminados_total += 1
                logger.info(f"✅ Archivo eliminado (masivo): {ruta}")
            else:
                logger.warning(f"⚠️ Archivo no encontrado (masivo): {ruta}")

            # Eliminar archivos temporales relacionados
            for archivo_temp in [ruta + '.tmp', ruta + '.temp']:
                if os.path.exists(archivo_temp):
                    try:
                        os.remove(archivo_temp)
                        archivos_eliminados_total += 1
                    except Exception:
                        pass

            respaldo.delete()
            eliminados += 1
            logger.info(f"✅ Respaldo {respaldo_id} eliminado (masivo) por {request.user.username}")

        except Respaldo.DoesNotExist:
            errores.append(f"ID {respaldo_id} no encontrado")
            logger.warning(f"⚠️ Respaldo {respaldo_id} no encontrado durante eliminación masiva")
        except Exception as e:
            errores.append(f"ID {respaldo_id}: {str(e)}")
            logger.error(f"❌ Error eliminando respaldo {respaldo_id} (masivo): {e}")

    if eliminados == 0:
        return JsonResponse({
            'success': False,
            'message': f'No se pudo eliminar ningún respaldo. Errores: {", ".join(errores)}'
        }, status=500)

    mensaje = f'Se eliminaron {eliminados} respaldo(s) exitosamente.'
    if errores:
        mensaje += f' Con errores en: {", ".join(errores)}'

    logger.info(f"🗑️ Eliminación masiva completada: {eliminados} respaldos, {archivos_eliminados_total} archivos físicos")
    return JsonResponse({
        'success': True,
        'message': mensaje,
        'eliminados': eliminados,
        'errores': errores
    })


@login_required
def limpiar_respaldos_manual(request):

    # Verificar permisos
    if not (request.user.is_superuser or hasattr(request.user, 'administrador')):
        messages.error(request, 'Solo los administradores pueden realizar esta acción.')
        return redirect('apl_euphoria:respaldo_lista')

    logger.info(f"Usuario {request.user.username} ejecutando limpieza manual de respaldos antiguos")

    contador = limpiar_respaldos_antiguos()

    if contador > 0:
        messages.success(request, f'Se eliminaron {contador} respaldos antiguos (más de 30 días).')
    else:
        messages.info(request, 'No se encontraron respaldos antiguos para eliminar.')

    return redirect('apl_euphoria:respaldo_lista')


@login_required
def subir_respaldo(request):
    """Vista para subir un archivo de respaldo existente - REQUIERE CONTRASEÑA PARA DESENCRIPTAR"""
    from apl_euphoria.encryption_system import RespaldoEncryptionSystem, validate_upload_password

    # Verificar permisos
    if not (request.user.is_superuser or hasattr(request.user, 'administrador')):
        messages.error(request, 'Solo los administradores pueden subir respaldos.')
        return redirect('apl_euphoria:respaldo_lista')

    if request.method == 'POST':
        form = SubirRespaldoForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                archivo = request.FILES['archivo_respaldo']
                descripcion = form.cleaned_data.get('descripcion', '')
                password = form.cleaned_data.get('password_desencriptacion', '')

                # Log información del archivo
                logger.info(f"Archivo recibido: {archivo.name} (Tamaño: {archivo.size} bytes, Tipo: {archivo.content_type})")

                # Validación extra: archivo vacío
                if archivo.size == 0:
                    logger.warning(f"Usuario {request.user.username} intentó subir un archivo vacío: {archivo.name}")
                    messages.error(request, '⚠️ El archivo seleccionado está vacío (0 bytes). No se puede subir un archivo vacío.')
                    return redirect('apl_euphoria:respaldo_lista')

                # Validar contraseña
                if not password:
                    messages.error(request, '⚠️ Debe proporcionar la contraseña de desencriptación.')
                    return redirect('apl_euphoria:respaldo_lista')

                if not validate_upload_password(password):
                    messages.error(request, '❌ Contraseña de desencriptación incorrecta.')
                    logger.warning(f"Usuario {request.user.username} intentó subir respaldo con contraseña incorrecta")
                    return redirect('apl_euphoria:respaldo_lista')

                # Obtener administrador si existe
                administrador = None
                if hasattr(request.user, 'administrador'):
                    administrador = request.user.administrador

                nombre_usuario = administrador.nombre if administrador else request.user.username

                # Crear directorio de backups si no existe
                backup_dir = os.path.join(settings.BASE_DIR, 'backups')
                os.makedirs(backup_dir, exist_ok=True)

                # Generar nombres únicos
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename_encrypted = f'backup_encrypted_{timestamp}.enc'
                filename_decrypted = f'backup_subido_{timestamp}.sql'
                filepath_encrypted = os.path.join(backup_dir, filename_encrypted)
                filepath_decrypted = os.path.join(backup_dir, filename_decrypted)

                # Guardar archivo encriptado temporal
                logger.info(f"Usuario {nombre_usuario} subiendo archivo: {archivo.name}")
                try:
                    with open(filepath_encrypted, 'wb+') as destination:
                        for chunk in archivo.chunks():
                            destination.write(chunk)
                    logger.info(f"Archivo guardado temporalmente en: {filepath_encrypted}")
                except Exception as save_error:
                    logger.error(f"Error al guardar archivo temporal: {save_error}")
                    messages.error(request, f'❌ Error al guardar archivo: {str(save_error)}')
                    return redirect('apl_euphoria:respaldo_lista')

                # Verificar que el archivo se guardó correctamente
                if not os.path.exists(filepath_encrypted):
                    logger.error(f"El archivo temporal no existe después de guardarlo: {filepath_encrypted}")
                    messages.error(request, '❌ Error: No se pudo guardar el archivo temporal.')
                    return redirect('apl_euphoria:respaldo_lista')

                file_size = os.path.getsize(filepath_encrypted)
                logger.info(f"Archivo temporal: {file_size} bytes")

                # Desencriptar archivo
                logger.info(f"Desencriptando respaldo con contraseña proporcionada...")
                resultado = RespaldoEncryptionSystem.decrypt_file(
                    filepath_encrypted,
                    filepath_decrypted,
                    password=password
                )

                # Eliminar archivo encriptado temporal
                if os.path.exists(filepath_encrypted):
                    os.remove(filepath_encrypted)
                    logger.info(f"Archivo temporal encriptado eliminado")

                if not resultado['exito']:
                    logger.error(f"Error al desencriptar: {resultado['mensaje']}")
                    if os.path.exists(filepath_decrypted):
                        os.remove(filepath_decrypted)
                    messages.error(request, f'❌ Error al desencriptar: {resultado["mensaje"]}')
                    return redirect('apl_euphoria:respaldo_lista')

                logger.info(f"Respaldo desencriptado exitosamente. Hash: {resultado['hash'][:16]}...")

                # Validar que sea un archivo SQL válido
                try:
                    with open(filepath_decrypted, 'r', encoding='utf-8', errors='ignore') as f:
                        # Leer más líneas para aumentar la probabilidad de encontrar contenido SQL
                        content = ''
                        for i in range(50):  # Leer hasta 50 líneas
                            line = f.readline()
                            if not line:
                                break
                            content += line.lower()

                        # Buscar indicadores de que es un archivo SQL válido
                        sql_indicators = [
                            'mysql dump',
                            'mysqldump',
                            'create table',
                            'create database',
                            'insert into',
                            'drop table',
                            'use ',
                            '-- mysql',
                            '-- host:',
                            '-- server version'
                        ]

                        is_valid = any(indicator in content for indicator in sql_indicators)

                        if not is_valid:
                            os.remove(filepath_decrypted)
                            logger.warning(f"Archivo subido por {nombre_usuario} no es un dump SQL válido")
                            messages.error(request, 'El archivo no parece ser un dump de MySQL válido.')
                            return redirect('apl_euphoria:respaldo_lista')

                        logger.info(f"Archivo SQL subido por {nombre_usuario} validado correctamente")

                except Exception as e:
                    if os.path.exists(filepath_decrypted):
                        os.remove(filepath_decrypted)
                    logger.error(f"Error al validar archivo subido: {e}")
                    messages.error(request, f'Error al validar el archivo: {str(e)}')
                    return redirect('apl_euphoria:respaldo_lista')

                # Obtener tamaño del archivo
                file_size = os.path.getsize(filepath_decrypted)

                # Calcular checksum SHA256 del archivo SQL desencriptado
                import hashlib
                sha256_hash = hashlib.sha256()
                with open(filepath_decrypted, 'rb') as f:
                    for byte_block in iter(lambda: f.read(4096), b""):
                        sha256_hash.update(byte_block)
                checksum = sha256_hash.hexdigest()
                logger.info(f"Checksum calculado para archivo SQL: {checksum[:16]}...")

                # Crear registro de respaldo
                respaldo_obj = Respaldo.objects.create(
                    nombre_archivo=filename_decrypted,
                    ruta_archivo=filepath_decrypted,
                    estado='C',
                    tipo='M',
                    origen='S',  # Subido
                    usuario=administrador,
                    descripcion=descripcion or f'Respaldo subido por {nombre_usuario}',
                    tamanio=file_size,
                    checksum_sha256=checksum,
                    checksum=checksum[:32]  # Guardar también en checksum por compatibilidad
                )

                logger.info(f"Respaldo subido y desencriptado exitosamente por {nombre_usuario}: {respaldo_obj.id_respaldo}")

                messages.success(
                    request,
                    f'✅ Copia de seguridad subida y desencriptada exitosamente. Tamaño: {respaldo_obj.tamanio_mb} MB'
                )
                return redirect('apl_euphoria:respaldo_lista')

            except Exception as e:
                logger.exception(f"Error al subir respaldo: {e}")
                messages.error(request, f'Error al subir la copia de seguridad: {str(e)}')
        else:
            # Mostrar errores del formulario
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{error}')
    else:
        form = SubirRespaldoForm()

    return redirect('apl_euphoria:respaldo_lista')


# ============================================================================
# VISTA PARA VER HISTORIAL DE RESTAURACIONES (JSON)
# ============================================================================

@login_required
def historial_restauraciones(request):
    """Muestra el historial de restauraciones desde archivo JSON"""
    from apl_euphoria.restauracion_historial import RestauracionHistorial

    # Verificar permisos
    if not (request.user.is_superuser or hasattr(request.user, 'administrador')):
        messages.error(request, 'Solo los administradores pueden acceder a esta funcionalidad.')
        return redirect('apl_euphoria:respaldo_lista')

    # Obtener historial desde JSON
    historial = RestauracionHistorial.cargar_historial()

    # Ordenar por fecha más reciente primero
    historial_ordenado = sorted(historial, key=lambda x: x.get('fecha_inicio', ''), reverse=True)

    context = {
        'historial': historial_ordenado[:50],  # Últimas 50
        'total': len(historial)
    }

    return render(request, 'Respaldosbk/historial_restauraciones.html', context)




