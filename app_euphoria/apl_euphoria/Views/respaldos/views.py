import os
import shutil
import hashlib
import logging
import threading
import time
import json
from datetime import datetime, timedelta
import django

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db import models, transaction
from django.http import JsonResponse, FileResponse
from django.shortcuts import redirect, get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_POST, require_http_methods
from django.views.generic import ListView

from apl_euphoria.models import Respaldo, RestauracionPendiente
from apl_euphoria.backup_utils import RespaldoManager
from apl_euphoria.restauracion_historial import RestauracionHistorial
from .forms import SubirRespaldoForm, RestaurarRespaldoForm

logger = logging.getLogger(__name__)

# ============================================================
# FUNCIONES AUXILIARES
# ============================================================
def encontrar_mysql_binarios():
    """Busca la ubicación de mysqldump y mysql en el sistema."""
    mysqldump_path = shutil.which('mysqldump')
    mysql_path = shutil.which('mysql')

    if mysqldump_path and mysql_path:
        logger.info(f"MySQL binarios encontrados en PATH: {mysqldump_path}, {mysql_path}")
        return mysqldump_path, mysql_path

    if os.name == 'nt':  # Windows
        rutas_comunes = [
            r'C:\Program Files\MySQL\MySQL Server 8.0\bin',
            r'C:\Program Files\MySQL\MySQL Server 5.7\bin',
            r'C:\xampp\mysql\bin',
            r'C:\wamp64\bin\mysql\mysql8.0.30\bin',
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

def _es_admin(user):
    """Verifica si el usuario tiene permisos de administrador."""
    return user.is_superuser or hasattr(user, 'administrador')

def _eliminar_archivos_fisicos(ruta_principal):
    """Elimina el archivo principal y sus variantes temporales."""
    eliminados = 0
    archivos = [ruta_principal, ruta_principal + '.tmp', ruta_principal + '.temp']
    
    if ruta_principal.endswith('.enc'):
        archivos.append(ruta_principal.replace('.enc', ''))

    for archivo in archivos:
        if archivo and os.path.exists(archivo):
            try:
                os.remove(archivo)
                eliminados += 1
            except Exception as e:
                logger.warning(f"No se pudo eliminar {archivo}: {e}")
                
    return eliminados

class EsAdministradorMixin(UserPassesTestMixin):
    """Mixin para verificar que el usuario es administrador o superusuario."""
    def test_func(self):
        return _es_admin(self.request.user)

    def handle_no_permission(self):
        messages.error(self.request, "No tienes permisos para acceder a esta funcionalidad.")
        return redirect('apl_euphoria:dashboard')


# ============================================================
# VISTAS DE RESPALDO
# ============================================================
class RespaldoListView(LoginRequiredMixin, EsAdministradorMixin, ListView):
    """Vista para listar todos los respaldos con filtros avanzados."""
    model = Respaldo
    template_name = "Respaldosbk/Listar.html"
    context_object_name = 'respaldos'
    paginate_by = 20

    def get_queryset(self):
        qs = Respaldo.objects.all()
        
        estado = self.request.GET.get('estado', '').strip()
        tipo = self.request.GET.get('tipo', '').strip()
        origen = self.request.GET.get('origen', '').strip()
        desde = self.request.GET.get('desde', '').strip()
        hasta = self.request.GET.get('hasta', '').strip()

        if estado: qs = qs.filter(estado=estado)
        if tipo: qs = qs.filter(tipo=tipo)
        if origen: qs = qs.filter(origen=origen)
        
        try:
            if desde: qs = qs.filter(fecha_creacion__date__gte=datetime.strptime(desde, '%Y-%m-%d').date())
            if hasta: qs = qs.filter(fecha_creacion__date__lte=datetime.strptime(hasta, '%Y-%m-%d').date())
        except ValueError:
            logger.warning("Formato de fecha inválido en los filtros")

        return qs.order_by('-fecha_creacion')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_respaldos'] = Respaldo.objects.count()
        context['respaldos_completados'] = Respaldo.objects.filter(estado='C').count()
        context['respaldos_fallidos'] = Respaldo.objects.filter(estado='F').count()
        context['respaldos_antiguos'] = Respaldo.objects.filter(
            fecha_creacion__lt=timezone.now() - timedelta(days=30)
        ).count()

        total_size = sum(b.tamanio for b in Respaldo.objects.filter(estado='C'))
        context['espacio_total_mb'] = round(total_size / (1024 * 1024), 2)
        context['ultima_version'] = Respaldo.objects.aggregate(models.Max('version'))['version__max'] or 0
        context['respaldos_restaurados'] = Respaldo.objects.filter(estado='R').count()
        context['respaldos_validados'] = Respaldo.objects.exclude(checksum_sha256__isnull=True).exclude(checksum_sha256='').count()
        context['django_version_actual'] = django.get_version()
        context['restauraciones_pendientes_count'] = RestauracionPendiente.objects.filter(estado='P').count()

        return context


@login_required
@require_POST
def crear_respaldo(request):
    """Vista para crear un respaldo manual de la base de datos."""
    if not _es_admin(request.user):
        logger.warning(f"Usuario {request.user.username} intentó crear respaldo sin permisos")
        return JsonResponse({'success': False, 'message': 'Solo los administradores pueden crear respaldos.'}, status=403)

    try:
        administrador = getattr(request.user, 'administrador', None)
        nombre_usuario = administrador.nombre if administrador else request.user.username

        encriptar = request.POST.get('encriptar', 'false').lower() == 'true'
        password = request.POST.get('password', '')
        descripcion = request.POST.get('descripcion', f'respaldo manual creado por {nombre_usuario}')

        if encriptar and not password:
            return JsonResponse({'success': False, 'message': 'Debe proporcionar un password para encriptar el respaldo'}, status=400)

        logger.info(f"Iniciando creación de respaldo por usuario {nombre_usuario} (encriptar: {encriptar})")

        resultado = RespaldoManager.crear_respaldo_completo(
            descripcion=descripcion,
            usuario=administrador,
            encriptar=encriptar,
            password=password if encriptar else None
        )

        if resultado['exito']:
            respaldo = resultado['respaldo']
            logger.info(f"Respaldo {respaldo.id_respaldo} v{respaldo.version} creado exitosamente.")
            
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
            return JsonResponse({'success': False, 'message': resultado['mensaje']}, status=500)

    except Exception as e:
        logger.exception(f"Error inesperado al crear respaldo: {str(e)}")
        return JsonResponse({'success': False, 'message': f'Error inesperado: {str(e)}'}, status=500)


@login_required
def descargar_respaldo(request, respaldo_id):
    """Vista para descargar un backup - ENCRIPTADO AUTOMÁTICAMENTE."""
    if not _es_admin(request.user):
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

        archivo_original = respaldo.ruta_archivo
        archivo_encriptado = archivo_original + '.encrypted.tmp'

        resultado = RespaldoEncryptionSystem.encrypt_file(
            archivo_original, archivo_encriptado, password=INTERNAL_DOWNLOAD_PASSWORD
        )

        if not resultado['exito']:
            logger.error(f"Error al encriptar respaldo {respaldo_id}: {resultado['mensaje']}")
            messages.error(request, f'Error al preparar descarga: {resultado["mensaje"]}')
            return redirect('apl_euphoria:respaldo_lista')

        respaldo.hash_descarga = resultado['hash']
        respaldo.descargado_encriptado = True
        respaldo.save()

        response = FileResponse(
            open(archivo_encriptado, 'rb'),
            as_attachment=True,
            filename=f"{respaldo.nombre_archivo}.encrypted"
        )
        response['Content-Length'] = os.path.getsize(archivo_encriptado)
        response['Content-Type'] = 'application/octet-stream'
        response['X-Encrypted'] = 'true'
        response['X-Encryption-Method'] = 'AES-256-CBC'
        response['X-Key-Derivation'] = 'PBKDF2-SHA256'
        response['X-File-Hash'] = resultado['hash']

        # Limpiar archivo temporal después de la descarga
        def cleanup():
            time.sleep(10)
            if os.path.exists(archivo_encriptado):
                try: os.remove(archivo_encriptado)
                except: pass
                
        threading.Thread(target=cleanup, daemon=True).start()
        return response

    except Exception as e:
        logger.exception(f"Error al descargar respaldo {respaldo_id}: {e}")
        messages.error(request, f'Error al descargar el respaldo: {str(e)}')
        return redirect('apl_euphoria:respaldo_lista')


@login_required
@require_POST
def eliminar_respaldo(request, respaldo_id):
    """Vista para eliminar un backup - ELIMINA ARCHIVO FÍSICO Y REGISTRO."""
    if not _es_admin(request.user):
        return JsonResponse({'success': False, 'message': 'Solo los administradores pueden eliminar respaldos.'}, status=403)

    respaldo = get_object_or_404(Respaldo, id_respaldo=respaldo_id)
    nombre = respaldo.nombre_archivo
    
    try:
        eliminados = _eliminar_archivos_fisicos(respaldo.ruta_archivo)
        respaldo.delete()
        
        logger.info(f"🗑️ Respaldo {respaldo_id} ({nombre}) eliminado completamente por {request.user.username}")
        return JsonResponse({
            'success': True,
            'message': f'Respaldo "{nombre}" eliminado exitosamente.',
            'archivos_eliminados': eliminados
        })

    except Exception as e:
        logger.exception(f"❌ Error al eliminar respaldo {respaldo_id}: {e}")
        return JsonResponse({'success': False, 'message': f'Error al eliminar el respaldo: {str(e)}'}, status=500)


@login_required
@require_http_methods(["GET", "POST"])
def restaurar_respaldo(request, respaldo_id):
    """Vista para restaurar un backup - SIN USAR LA BASE DE DATOS."""
    if not _es_admin(request.user):
        if request.method == 'POST':
            return JsonResponse({'success': False, 'message': 'Solo los administradores pueden restaurar respaldos.'}, status=403)
        messages.error(request, 'Solo los administradores pueden restaurar respaldos.')
        return redirect('apl_euphoria:respaldo_lista')

    respaldo = get_object_or_404(Respaldo, id_respaldo=respaldo_id)

    if request.method == 'GET':
        validacion = RespaldoManager.validar_respaldo_completo(respaldo_id)
        context = {
            'respaldo': respaldo,
            'validacion': validacion,
            'form': RestaurarRespaldoForm(initial={'respaldo_id': respaldo_id})
        }
        return render(request, 'Respaldosbk/validar_restauracion.html', context)

    # POST - EJECUTAR RESTAURACIÓN
    form = RestaurarRespaldoForm(request.POST)

    if not form.is_valid():
        errores = [f"{field}: {err}" for field, errs in form.errors.items() for err in errs]
        logger.error(f"Errores de validación en restaurar: {errores}")
        return JsonResponse({
            'success': False,
            'message': f'Formulario inválido: {", ".join(errores)}',
            'errores': errores
        }, status=400)

    try:
        if not form.cleaned_data.get('confirmar', False):
            return JsonResponse({'success': False, 'message': 'Debe marcar el checkbox de confirmación'}, status=400)

        if form.cleaned_data.get('confirmacion_texto', '').strip().upper() != 'CONFIRMAR':
            return JsonResponse({'success': False, 'message': 'Debe escribir exactamente "CONFIRMAR"'}, status=400)

        usuario_nombre = getattr(getattr(request.user, 'administrador', None), 'nombre', request.user.username)
        logger.info(f"🚀 RESTAURACIÓN iniciada por {usuario_nombre} para respaldo {respaldo_id}")

        archivo_restaurar = respaldo.ruta_archivo
        archivo_temp_creado = None

        if respaldo.encriptado:
            password = form.cleaned_data.get('password')
            if not password:
                return JsonResponse({'success': False, 'message': 'El respaldo está encriptado. Debe proporcionar la contraseña.'}, status=400)

            logger.info("🔓 Desencriptando respaldo...")
            archivo_temp_creado = os.path.join(
                os.path.dirname(respaldo.ruta_archivo),
                f'temp_restore_{respaldo.id_respaldo}_{int(timezone.now().timestamp())}.sql'
            )

            from apl_euphoria.encryption_system import RespaldoEncryptionSystem
            resultado_desc = RespaldoEncryptionSystem.decrypt_file(respaldo.ruta_archivo, archivo_temp_creado, password)

            if not resultado_desc['exito']:
                return JsonResponse({'success': False, 'message': f"Error al desencriptar: {resultado_desc.get('mensaje')}"}, status=400)

            archivo_restaurar = archivo_temp_creado

        registro_id = RestauracionHistorial.registrar_inicio_restauracion(
            respaldo_id=respaldo.id_respaldo,
            respaldo_nombre=respaldo.nombre_archivo,
            usuario=usuario_nombre,
            archivo_respaldo=archivo_restaurar
        )
        logger.info(f"✅ Registro JSON creado: ID {registro_id}")

        logger.info("⚠️ Ejecutando RESTORE - La BD será sobrescrita")
        resultado = RespaldoManager.restaurar_respaldo(
            respaldo_id=respaldo.id_respaldo,
            password=None,
            forzar=True,
            archivo_temporal=archivo_restaurar
        )

        if resultado['exito']:
            logger.info(f"✅ RESTAURACIÓN COMPLETADA EXITOSAMENTE")
            RestauracionHistorial.registrar_fin_restauracion(registro_id, True, resultado.get('mensaje'))
            respaldo.estado = 'R'
            respaldo.save()
            success = True
            mensaje_final = f"✅ {resultado.get('mensaje')}"
        else:
            logger.error(f"❌ RESTORE FALLÓ: {resultado.get('mensaje')}")
            RestauracionHistorial.registrar_fin_restauracion(registro_id, False, resultado.get('mensaje'))
            success = False
            mensaje_final = f"❌ {resultado.get('mensaje')}"

        if archivo_temp_creado and os.path.exists(archivo_temp_creado):
            try: os.remove(archivo_temp_creado)
            except: pass

        return JsonResponse({'success': success, 'message': mensaje_final, 'registro_id': registro_id})

    except Exception as e:
        logger.exception(f"❌ Error inesperado durante restauración del respaldo {respaldo_id}")
        if 'archivo_temp_creado' in locals() and archivo_temp_creado and os.path.exists(archivo_temp_creado):
            try: os.remove(archivo_temp_creado)
            except: pass
        return JsonResponse({'success': False, 'message': f'Error inesperado: {str(e)}'}, status=500)


def limpiar_respaldos_antiguos():
    """Elimina respaldos con más de 30 días."""
    try:
        fecha_limite = timezone.now() - timedelta(days=30)
        respaldos_antiguos = Respaldo.objects.filter(fecha_creacion__lt=fecha_limite)
        
        contador = 0
        for respaldo in respaldos_antiguos:
            _eliminar_archivos_fisicos(respaldo.ruta_archivo)
            respaldo.delete()
            contador += 1

        if contador > 0:
            logger.info(f"🗑️ Se eliminaron {contador} respaldos antiguos")
        return contador
    except Exception as e:
        logger.exception(f"❌ Error en limpieza automática: {e}")
        return 0


@login_required
@require_POST
def eliminar_respaldos_masivo(request):
    """Elimina múltiples respaldos seleccionados."""
    if not _es_admin(request.user):
        return JsonResponse({'success': False, 'message': 'Solo los administradores pueden eliminar respaldos.'}, status=403)

    try:
        ids = json.loads(request.body).get('ids', [])
    except:
        ids = request.POST.getlist('ids')

    if not ids:
        return JsonResponse({'success': False, 'message': 'No se seleccionaron respaldos.'}, status=400)

    eliminados = 0
    errores = []

    for respaldo_id in ids:
        try:
            respaldo = Respaldo.objects.get(id_respaldo=respaldo_id)
            _eliminar_archivos_fisicos(respaldo.ruta_archivo)
            respaldo.delete()
            eliminados += 1
        except Respaldo.DoesNotExist:
            errores.append(f"ID {respaldo_id} no encontrado")
        except Exception as e:
            errores.append(f"ID {respaldo_id}: {str(e)}")

    if eliminados == 0:
        return JsonResponse({'success': False, 'message': f'No se pudo eliminar ninguno. Errores: {", ".join(errores)}'}, status=500)

    mensaje = f'Se eliminaron {eliminados} respaldo(s) exitosamente.'
    if errores:
        mensaje += f' Con errores en: {", ".join(errores)}'

    return JsonResponse({'success': True, 'message': mensaje, 'eliminados': eliminados, 'errores': errores})


@login_required
def limpiar_respaldos_manual(request):
    """Vista manual para limpiar respaldos antiguos."""
    if not _es_admin(request.user):
        messages.error(request, 'Solo los administradores pueden realizar esta acción.')
        return redirect('apl_euphoria:respaldo_lista')

    logger.info(f"Usuario {request.user.username} ejecutando limpieza manual")
    contador = limpiar_respaldos_antiguos()

    if contador > 0:
        messages.success(request, f'Se eliminaron {contador} respaldos antiguos.')
    else:
        messages.info(request, 'No se encontraron respaldos antiguos para eliminar.')

    return redirect('apl_euphoria:respaldo_lista')


@login_required
def subir_respaldo(request):
    """Vista para subir un archivo de respaldo existente."""
    from apl_euphoria.encryption_system import RespaldoEncryptionSystem, validate_upload_password

    if not _es_admin(request.user):
        messages.error(request, 'Solo los administradores pueden subir respaldos.')
        return redirect('apl_euphoria:respaldo_lista')

    if request.method == 'POST':
        form = SubirRespaldoForm(request.POST, request.FILES)
        if form.is_valid():
            archivo = request.FILES['archivo_respaldo']
            descripcion = form.cleaned_data.get('descripcion', '')
            password = form.cleaned_data.get('password_desencriptacion', '')
            administrador = getattr(request.user, 'administrador', None)
            nombre_usuario = administrador.nombre if administrador else request.user.username

            if archivo.size == 0:
                messages.error(request, '⚠️ El archivo está vacío.')
                return redirect('apl_euphoria:respaldo_lista')

            if not password or not validate_upload_password(password):
                messages.error(request, '❌ Contraseña de desencriptación incorrecta o no proporcionada.')
                return redirect('apl_euphoria:respaldo_lista')

            backup_dir = os.path.join(settings.BASE_DIR, 'backups')
            os.makedirs(backup_dir, exist_ok=True)
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filepath_encrypted = os.path.join(backup_dir, f'backup_encrypted_{timestamp}.enc')
            filepath_decrypted = os.path.join(backup_dir, f'backup_subido_{timestamp}.sql')

            try:
                with open(filepath_encrypted, 'wb+') as destination:
                    for chunk in archivo.chunks():
                        destination.write(chunk)

                resultado = RespaldoEncryptionSystem.decrypt_file(filepath_encrypted, filepath_decrypted, password=password)
                
                if os.path.exists(filepath_encrypted):
                    os.remove(filepath_encrypted)

                if not resultado['exito']:
                    if os.path.exists(filepath_decrypted):
                        os.remove(filepath_decrypted)
                    messages.error(request, f'❌ Error al desencriptar: {resultado["mensaje"]}')
                    return redirect('apl_euphoria:respaldo_lista')

                # Validar que sea un SQL válido
                with open(filepath_decrypted, 'r', encoding='utf-8', errors='ignore') as f:
                    content = "".join([f.readline().lower() for _ in range(50)])
                    is_valid = any(x in content for x in ['mysql dump', 'create table', 'insert into', '-- mysql'])

                    if not is_valid:
                        os.remove(filepath_decrypted)
                        messages.error(request, 'El archivo no parece ser un dump de MySQL válido.')
                        return redirect('apl_euphoria:respaldo_lista')

                # Checksum y guardado en BD
                sha256_hash = hashlib.sha256()
                with open(filepath_decrypted, 'rb') as f:
                    for byte_block in iter(lambda: f.read(4096), b""):
                        sha256_hash.update(byte_block)
                checksum = sha256_hash.hexdigest()

                Respaldo.objects.create(
                    nombre_archivo=os.path.basename(filepath_decrypted),
                    ruta_archivo=filepath_decrypted,
                    estado='C', tipo='M', origen='S',
                    usuario=administrador,
                    descripcion=descripcion or f'Respaldo subido por {nombre_usuario}',
                    tamanio=os.path.getsize(filepath_decrypted),
                    checksum_sha256=checksum,
                    checksum=checksum[:32]
                )

                messages.success(request, f'✅ Copia de seguridad subida y desencriptada exitosamente.')
                return redirect('apl_euphoria:respaldo_lista')

            except Exception as e:
                logger.exception(f"Error al subir respaldo: {e}")
                messages.error(request, f'Error al subir la copia: {str(e)}')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{error}')

    return redirect('apl_euphoria:respaldo_lista')


@login_required
def historial_restauraciones(request):
    """Muestra el historial de restauraciones desde archivo JSON."""
    if not _es_admin(request.user):
        messages.error(request, 'Solo los administradores pueden acceder a esta funcionalidad.')
        return redirect('apl_euphoria:respaldo_lista')

    historial = RestauracionHistorial.cargar_historial()
    historial_ordenado = sorted(historial, key=lambda x: x.get('fecha_inicio', ''), reverse=True)

    context = {
        'historial': historial_ordenado[:50],
        'total': len(historial)
    }

    return render(request, 'Respaldosbk/historial_restauraciones.html', context)