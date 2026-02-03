import os
import subprocess
import shutil
from datetime import datetime, timedelta
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import JsonResponse, FileResponse
from django.shortcuts import redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import ListView
from apl_euphoria.models import Backup
from apl_euphoria.mixins import PermissionRedirectMixin


def encontrar_mysql_binarios():
    """Busca la ubicación de mysqldump y mysql en el sistema"""
    rutas_comunes = [
        r'C:\Program Files\MySQL\MySQL Server 8.0\bin',
        r'C:\Program Files\MySQL\MySQL Server 5.7\bin',
        r'C:\xampp\mysql\bin',
        r'C:\wamp64\bin\mysql\mysql8.0.30\bin',
        r'C:\wamp64\bin\mysql\mysql8.0.31\bin',
        r'C:\wamp\bin\mysql\mysql8.0.30\bin',
        r'C:\laragon\bin\mysql\mysql-8.0.30-winx64\bin',
    ]

    # Primero buscar en PATH
    mysqldump_path = shutil.which('mysqldump')
    mysql_path = shutil.which('mysql')

    if mysqldump_path and mysql_path:
        return mysqldump_path, mysql_path

    # Buscar en rutas comunes
    for ruta in rutas_comunes:
        mysqldump_exe = os.path.join(ruta, 'mysqldump.exe')
        mysql_exe = os.path.join(ruta, 'mysql.exe')

        if os.path.exists(mysqldump_exe) and os.path.exists(mysql_exe):
            return mysqldump_exe, mysql_exe

    return None, None


class EsAdministradorMixin(UserPassesTestMixin):
    """Mixin para verificar que el usuario es administrador o superusuario"""

    def test_func(self):
        # Permitir acceso a superusuarios y administradores
        return self.request.user.is_superuser or hasattr(self.request.user, 'administrador')

    def handle_no_permission(self):
        messages.error(self.request, "No tienes permisos para acceder a esta funcionalidad.")
        return redirect('apl_euphoria:dashboard')


class BackupListView(LoginRequiredMixin, EsAdministradorMixin, ListView):
    """Vista para listar todos los backups"""
    model = Backup
    template_name = "Respaldosbk/Listar.html"
    context_object_name = 'backups'

    def get_queryset(self):
        """Obtiene y filtra los backups"""
        qs = Backup.objects.all()

        # Filtros
        estado = self.request.GET.get('estado', '').strip()
        tipo = self.request.GET.get('tipo', '').strip()
        desde = self.request.GET.get('desde', '').strip()
        hasta = self.request.GET.get('hasta', '').strip()

        if estado:
            qs = qs.filter(estado=estado)
        if tipo:
            qs = qs.filter(tipo=tipo)
        if desde:
            try:
                fecha_desde = datetime.strptime(desde, '%Y-%m-%d').date()
                qs = qs.filter(fecha_creacion__date__gte=fecha_desde)
            except ValueError:
                pass
        if hasta:
            try:
                fecha_hasta = datetime.strptime(hasta, '%Y-%m-%d').date()
                qs = qs.filter(fecha_creacion__date__lte=fecha_hasta)
            except ValueError:
                pass

        return qs.order_by('-fecha_creacion')


@login_required
@require_POST
def crear_backup(request):
    """Vista para crear un backup manual"""

    # Verificar que el usuario es administrador o superusuario
    if not (request.user.is_superuser or hasattr(request.user, 'administrador')):
        return JsonResponse({
            'success': False,
            'message': 'Solo los administradores pueden crear respaldos.'
        }, status=403)

    try:
        # Buscar mysqldump
        mysqldump_path, _ = encontrar_mysql_binarios()

        if not mysqldump_path:
            return JsonResponse({
                'success': False,
                'message': 'No se encontró mysqldump. Por favor, instala MySQL o agrega MySQL al PATH del sistema. '
                          'Rutas comunes: C:\\Program Files\\MySQL\\MySQL Server X.X\\bin o C:\\xampp\\mysql\\bin'
            }, status=500)

        # Obtener administrador si existe, o None para superusuarios
        administrador = None
        if hasattr(request.user, 'administrador'):
            administrador = request.user.administrador

        # Nombre de usuario para la descripción
        nombre_usuario = administrador.nombre if administrador else request.user.username

        # Crear directorio de backups si no existe
        backup_dir = os.path.join(settings.BASE_DIR, 'backups')
        os.makedirs(backup_dir, exist_ok=True)

        # Generar nombre del archivo
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'backup_{timestamp}.sql'
        filepath = os.path.join(backup_dir, filename)

        # Crear registro de backup
        backup = Backup.objects.create(
            nombre_archivo=filename,
            ruta_archivo=filepath,
            estado='P',
            tipo='M',
            origen='C',  # Creado
            usuario=administrador,
            descripcion=f'Backup manual creado por {nombre_usuario}',
            tamanio=0
        )

        # Obtener configuración de la base de datos
        db_config = settings.DATABASES['default']
        db_name = db_config['NAME']
        db_user = db_config['USER']
        db_password = db_config['PASSWORD']
        db_host = db_config['HOST']
        db_port = db_config['PORT']

        # Comando mysqldump para crear el backup
        cmd = [
            mysqldump_path,
            f'--host={db_host}',
            f'--port={db_port}',
            f'--user={db_user}',
            f'--password={db_password}',
            '--single-transaction',
            '--routines',
            '--triggers',
            '--events',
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

            # Limpiar backups antiguos
            limpiar_backups_antiguos()

            return JsonResponse({
                'success': True,
                'message': f'respaldo creado exitosamente. Tamaño: {backup.tamanio_mb} MB',
                'backup_id': backup.id_backup,
                'filename': filename,
                'size_mb': backup.tamanio_mb
            })
        else:
            # Error al crear backup
            backup.estado = 'F'
            backup.mensaje_error = result.stderr
            backup.save()

            return JsonResponse({
                'success': False,
                'message': f'Error al crear respaldo: {result.stderr}'
            }, status=500)

    except Exception as e:
        error_message = str(e)
        if 'backup' in locals():
            backup.estado = 'F'
            backup.mensaje_error = error_message
            backup.save()

        return JsonResponse({
            'success': False,
            'message': f'Error inesperado: {error_message}'
        }, status=500)


@login_required
def descargar_backup(request, backup_id):
    """Vista para descargar un backup"""

    # Verificar que el usuario es administrador o superusuario
    if not (request.user.is_superuser or hasattr(request.user, 'administrador')):
        messages.error(request, 'Solo los administradores pueden descargar respaldos.')
        return redirect('apl_euphoria:backup_lista')

    backup = get_object_or_404(Backup, id_backup=backup_id)

    if not os.path.exists(backup.ruta_archivo):
        messages.error(request, 'El archivo de respaldo no existe.')
        return redirect('apl_euphoria:backup_lista')

    try:
        response = FileResponse(
            open(backup.ruta_archivo, 'rb'),
            as_attachment=True,
            filename=backup.nombre_archivo
        )
        return response
    except Exception as e:
        messages.error(request, f'Error al descargar el respaldo: {str(e)}')
        return redirect('apl_euphoria:backup_lista')


@login_required
@require_POST
def eliminar_backup(request, backup_id):
    """Vista para eliminar un backup"""

    # Verificar que el usuario es administrador o superusuario
    if not (request.user.is_superuser or hasattr(request.user, 'administrador')):
        return JsonResponse({
            'success': False,
            'message': 'Solo los administradores pueden eliminar respaldos.'
        }, status=403)

    backup = get_object_or_404(Backup, id_backup=backup_id)

    try:
        # Eliminar archivo físico si existe
        if os.path.exists(backup.ruta_archivo):
            os.remove(backup.ruta_archivo)

        # Eliminar registro
        nombre = backup.nombre_archivo
        backup.delete()

        return JsonResponse({
            'success': True,
            'message': f'respaldo {nombre} eliminado exitosamente.'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error al eliminar el respaldo: {str(e)}'
        }, status=500)


@login_required
@require_POST
def restaurar_backup(request, backup_id):
    """Vista para restaurar un backup"""

    # Verificar que el usuario es administrador o superusuario
    if not (request.user.is_superuser or hasattr(request.user, 'administrador')):
        return JsonResponse({
            'success': False,
            'message': 'Solo los administradores pueden restaurar respaldos.'
        }, status=403)

    backup = get_object_or_404(Backup, id_backup=backup_id)

    if not os.path.exists(backup.ruta_archivo):
        return JsonResponse({
            'success': False,
            'message': 'El archivo de respaldo no existe.'
        }, status=404)

    try:
        # Buscar mysql
        _, mysql_path = encontrar_mysql_binarios()

        if not mysql_path:
            return JsonResponse({
                'success': False,
                'message': 'No se encontró mysql. Por favor, instala MySQL o agrega MySQL al PATH del sistema.'
            }, status=500)

        # ============================================
        # GUARDAR SESIÓN ACTUAL ANTES DE RESTAURAR
        # ============================================
        from django.contrib.sessions.models import Session

        # Guardar información de la sesión actual
        session_key = request.session.session_key
        session_data = None

        if session_key:
            try:
                current_session = Session.objects.get(session_key=session_key)
                session_data = {
                    'session_key': current_session.session_key,
                    'session_data': current_session.session_data,
                    'expire_date': current_session.expire_date
                }
            except Session.DoesNotExist:
                pass

        # Obtener configuración de la base de datos
        db_config = settings.DATABASES['default']
        db_name = db_config['NAME']
        db_user = db_config['USER']
        db_password = db_config['PASSWORD']
        db_host = db_config['HOST']
        db_port = db_config['PORT']

        # Comando mysql para restaurar
        cmd = [
            mysql_path,
            f'--host={db_host}',
            f'--port={db_port}',
            f'--user={db_user}',
            f'--password={db_password}',
            db_name
        ]

        # Ejecutar el comando
        with open(backup.ruta_archivo, 'r', encoding='utf-8') as f:
            result = subprocess.run(
                cmd,
                stdin=f,
                stderr=subprocess.PIPE,
                stdout=subprocess.PIPE,
                text=True
            )

        if result.returncode == 0:
            # ============================================
            # RESTAURAR SESIÓN DESPUÉS DE RESTAURAR BD
            # ============================================
            if session_data:
                try:
                    # Recrear la sesión con los mismos datos
                    Session.objects.update_or_create(
                        session_key=session_data['session_key'],
                        defaults={
                            'session_data': session_data['session_data'],
                            'expire_date': session_data['expire_date']
                        }
                    )
                except Exception as session_error:
                    # Si hay error al restaurar sesión, continuar de todos modos
                    print(f"Advertencia: No se pudo restaurar la sesión: {session_error}")

            # Actualizar el estado del backup a Completado
            backup.estado = 'C'
            backup.mensaje_error = None
            backup.save()

            return JsonResponse({
                'success': True,
                'message': f'Backup {backup.nombre_archivo} restaurado exitosamente. Tu sesión se ha mantenido activa.'
            })
        else:
            # Actualizar el estado del backup a Fallido
            backup.estado = 'F'
            backup.mensaje_error = result.stderr
            backup.save()

            return JsonResponse({
                'success': False,
                'message': f'Error al restaurar respaldo: {result.stderr}'
            }, status=500)

    except Exception as e:
        # Actualizar el estado del backup a Fallido
        try:
            backup.estado = 'F'
            backup.mensaje_error = str(e)
            backup.save()
        except:
            pass

        return JsonResponse({
            'success': False,
            'message': f'Error inesperado al restaurar: {str(e)}'
        }, status=500)


@login_required
@require_POST
def cambiar_estado_backup(request, backup_id):
    """Vista para cambiar el estado de un backup"""

    # Verificar que el usuario es administrador o superusuario
    if not (request.user.is_superuser or hasattr(request.user, 'administrador')):
        return JsonResponse({
            'success': False,
            'message': 'Solo los administradores pueden cambiar el estado de respaldos.'
        }, status=403)

    backup = get_object_or_404(Backup, id_backup=backup_id)
    nuevo_estado = request.POST.get('estado')

    if nuevo_estado not in ['P', 'C', 'F']:
        return JsonResponse({
            'success': False,
            'message': 'Estado inválido.'
        }, status=400)

    try:
        backup.estado = nuevo_estado
        backup.save()

        estados_texto = {'P': 'Pendiente', 'C': 'Completado', 'F': 'Fallido'}
        mensaje = f'Estado del respaldo cambiado a {estados_texto.get(nuevo_estado, "desconocido")}.'

        return JsonResponse({
            'success': True,
            'message': mensaje
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error al cambiar el estado: {str(e)}'
        }, status=500)


def limpiar_backups_antiguos():
    """Función para eliminar backups con más de 30 días"""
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
                print(f"Error al eliminar respaldo {backup.id_backup}: {str(e)}")

        if contador > 0:
            print(f"Se eliminaron {contador} respaldos antiguos.")

        return contador
    except Exception as e:
        print(f"Error en limpieza automática: {str(e)}")
        return 0


@login_required
def limpiar_backups_manual(request):
    """Vista para limpiar manualmente los backups antiguos"""

    # Verificar que el usuario es administrador o superusuario
    if not (request.user.is_superuser or hasattr(request.user, 'administrador')):
        messages.error(request, 'Solo los administradores pueden realizar esta acción.')
        return redirect('apl_euphoria:backup_lista')

    contador = limpiar_backups_antiguos()

    if contador > 0:
        messages.success(request, f'Se eliminaron {contador} respaldos antiguos (más de 30 días).')
    else:
        messages.info(request, 'No se encontraron respaldos antiguos para eliminar.')

    return redirect('apl_euphoria:backup_lista')


@login_required
def subir_backup(request):
    """Vista para subir un archivo de backup existente"""
    from apl_euphoria.forms import SubirBackupForm

    # Verificar que el usuario es administrador o superusuario
    if not (request.user.is_superuser or hasattr(request.user, 'administrador')):
        messages.error(request, 'Solo los administradores pueden subir respaldos.')
        return redirect('apl_euphoria:backup_lista')

    if request.method == 'POST':
        form = SubirBackupForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                archivo = request.FILES['archivo_backup']
                descripcion = form.cleaned_data.get('descripcion', '')

                # Obtener administrador si existe, o None para superusuarios
                administrador = None
                if hasattr(request.user, 'administrador'):
                    administrador = request.user.administrador

                # Nombre de usuario para la descripción
                nombre_usuario = administrador.nombre if administrador else request.user.username

                # Crear directorio de backups si no existe
                backup_dir = os.path.join(settings.BASE_DIR, 'backups')
                os.makedirs(backup_dir, exist_ok=True)

                # Generar nombre único para el archivo
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                nombre_original = os.path.splitext(archivo.name)[0]
                filename = f'backup_subido_{timestamp}.sql'
                filepath = os.path.join(backup_dir, filename)

                # Guardar el archivo
                with open(filepath, 'wb+') as destination:
                    for chunk in archivo.chunks():
                        destination.write(chunk)

                # Obtener tamaño del archivo
                file_size = os.path.getsize(filepath)

                # Crear registro de backup
                backup = Backup.objects.create(
                    nombre_archivo=filename,
                    ruta_archivo=filepath,
                    estado='C',
                    tipo='M',
                    origen='S',  # Subido
                    usuario=administrador,
                    descripcion=descripcion or f'Backup subido por {nombre_usuario}',
                    tamanio=file_size
                )

                messages.success(
                    request,
                    f'Copia de seguridad subida exitosamente. Tamaño: {backup.tamanio_mb} MB'
                )
                return redirect('apl_euphoria:backup_lista')

            except Exception as e:
                messages.error(request, f'Error al subir la copia de seguridad: {str(e)}')
        else:
            # Mostrar errores del formulario
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{error}')
    else:
        form = SubirBackupForm()

    return redirect('apl_euphoria:backup_lista')
