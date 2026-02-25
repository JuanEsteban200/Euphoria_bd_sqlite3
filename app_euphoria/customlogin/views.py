"""
Vistas centralizadas de autenticación para customlogin.
Maneja login, registro, logout y gestión de perfil de cliente.
"""
import logging
import traceback

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login as auth_login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction

from apl_euphoria.models import Cliente
from apl_euphoria.forms import ClienteExtraForm
from .models import UserRole
from customlogin.signals import ensure_user_role, ensure_cliente_profile

# Configurar logger para debug
logger = logging.getLogger(__name__)

# También imprimir en consola para debug inmediato
def debug_log(message, level='INFO'):
    """Helper para logging y print simultáneo"""
    print(f"🔍 [DEBUG-{level}] {message}")
    if level == 'ERROR':
        logger.error(message)
    elif level == 'WARNING':
        logger.warning(message)
    else:
        logger.info(message)


# ============================================
# VISTA DE LOGIN
# ============================================

def login_view(request):
    """
    Vista de inicio de sesión.
    Permite login con username o email.
    Redirige según el rol del usuario.
    """
    debug_log("=" * 50)
    debug_log("INICIO login_view")
    debug_log(f"Método: {request.method}")
    debug_log(f"Usuario autenticado: {request.user.is_authenticated}")

    if request.user.is_authenticated:
        debug_log(f"Usuario ya autenticado: {request.user.username}, redirigiendo...")
        return _redirect_by_role(request.user)

    if request.method == "POST":
        identifier = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        debug_log(f"POST recibido - identifier: {identifier}")

        if not identifier or not password:
            debug_log("Campos vacíos detectados", "WARNING")
            messages.error(request, "Por favor ingresa usuario y contraseña")
            return render(request, "account/login.html")

        debug_log("Intentando autenticar usuario...")
        user = _authenticate_user(request, identifier, password)

        if user is not None:
            debug_log(f"✅ Usuario autenticado exitosamente: {user.username} (ID: {user.id})")

            auth_login(request, user)
            debug_log("✅ Sesión iniciada con auth_login")



            messages.success(request, f"Bienvenido {user.username}")
            debug_log("Redirigiendo por rol...")
            return _redirect_by_role(user)

        debug_log("❌ Autenticación fallida - usuario o contraseña incorrectos", "WARNING")
        messages.error(request, "Usuario o contraseña incorrectos")
        return render(request, "account/login.html")

    debug_log("Mostrando formulario de login (GET)")
    return render(request, "account/login.html")


def _authenticate_user(request, identifier, password):
    """
    Intenta autenticar al usuario por username o email.

    Args:
        request: HttpRequest
        identifier: Username o email
        password: Contraseña

    Returns:
        User o None
    """
    debug_log(f"  _authenticate_user - identifier: {identifier}")

    # Intentar login por username
    user = authenticate(request, username=identifier, password=password)
    debug_log(f"  Intento por username: {'✅ Éxito' if user else '❌ Fallido'}")

    if user is None:
        # Intentar login por email
        debug_log("  Intentando autenticar por email...")
        try:
            user_obj = User.objects.get(email=identifier)
            debug_log(f"  Usuario encontrado por email: {user_obj.username}")
            user = authenticate(request, username=user_obj.username, password=password)
            debug_log(f"  Intento por email: {'✅ Éxito' if user else '❌ Fallido'}")
        except User.DoesNotExist:
            debug_log("  No se encontró usuario con ese email", "WARNING")

    return user


def _redirect_by_role(user):
    """
    Redirige al usuario según su rol.

    Args:
        user: Instancia de User

    Returns:
        HttpResponseRedirect
    """
    debug_log(f"  _redirect_by_role para: {user.username}")
    debug_log(f"  Es superuser: {user.is_superuser}")

    if user.is_superuser:
        debug_log("  → Redirigiendo a dashboard (superuser)")
        return redirect("apl_euphoria:dashboard")

    try:
        user_role = UserRole.objects.get(user=user)
        debug_log(f"  UserRole encontrado: {user_role.role}")
        debug_log(f"  is_admin: {user_role.is_admin()}, is_vendedor: {user_role.is_vendedor()}")

        if user_role.is_admin() or user_role.is_vendedor():
            debug_log("  → Redirigiendo a dashboard (admin/vendedor)")
            return redirect("apl_euphoria:dashboard")
        else:
            debug_log("  → Redirigiendo a index (cliente)")
            return redirect("index")

    except UserRole.DoesNotExist:
        debug_log("  ⚠️ UserRole NO existe, creando rol CLIENTE...", "WARNING")
        # Si no tiene rol, asignar cliente y redirigir a index
        new_role = UserRole.objects.create(user=user, role='CLIENTE')
        debug_log(f"  ✅ Rol CLIENTE creado: {new_role}")
        return redirect("index")


# ============================================
# VISTA DE LOGOUT
# ============================================

def logout_view(request):
    """
    Cierra la sesión del usuario y redirige al index.
    """
    logout(request)
    messages.success(request, "Has cerrado sesión exitosamente.")
    return redirect('index')


# ============================================
# VISTA DE REGISTRO
# ============================================

def registro_view(request):
    """
    Vista de registro de nuevos usuarios.
    Crea el usuario, asigna rol CLIENTE y crea perfil automáticamente.
    """
    debug_log("=" * 50)
    debug_log("INICIO registro_view")
    debug_log(f"Método: {request.method}")

    if request.user.is_authenticated:
        debug_log("Usuario ya autenticado, redirigiendo a index")
        return redirect('index')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        password_confirm = request.POST.get('password_confirm', '')

        debug_log(f"Datos recibidos - username: {username}, email: {email}")

        # Validaciones
        debug_log("Ejecutando validaciones...")
        errors = _validate_registration(username, email, password, password_confirm)
        if errors:
            debug_log(f"❌ Validación fallida: {errors}", "WARNING")
            return render(request, 'account/login.html', {
                'error': errors[0],
                'show_register': True,
                'username': username,
                'email': email
            })

        debug_log("✅ Validaciones pasadas")

        try:
            debug_log("Iniciando transacción atómica...")
            with transaction.atomic():
                # Crear usuario
                debug_log(f"Creando User: {username}...")
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password
                )
                debug_log(f"✅ User creado - ID: {user.id}, username: {user.username}")

                # Asignar rol de CLIENTE
                debug_log("Llamando ensure_user_role...")
                try:
                    role = ensure_user_role(user, 'CLIENTE')
                    debug_log(f"✅ ensure_user_role completado: {role}")
                    debug_log(f"   Rol asignado: {role.role if role else 'None'}")
                except Exception as e:
                    debug_log(f"❌ ERROR en ensure_user_role: {e}", "ERROR")
                    traceback.print_exc()
                    raise

                # Crear perfil de cliente
                debug_log("Llamando ensure_cliente_profile...")
                try:
                    cliente = ensure_cliente_profile(user)
                    debug_log(f"✅ ensure_cliente_profile completado: {cliente}")
                    debug_log(f"   Cliente ID: {cliente.id_cliente if cliente else 'None'}")
                except Exception as e:
                    debug_log(f"❌ ERROR en ensure_cliente_profile: {e}", "ERROR")
                    traceback.print_exc()
                    raise

            debug_log("✅ Transacción atómica completada")

            # Verificar que el rol se guardó correctamente
            debug_log("Verificando rol guardado...")
            try:
                saved_role = UserRole.objects.get(user=user)
                debug_log(f"✅ Rol verificado en BD: {saved_role.role}")
            except UserRole.DoesNotExist:
                debug_log("❌ ERROR: UserRole NO existe después de ensure_user_role!", "ERROR")

            # Autenticar e iniciar sesión
            debug_log("Autenticando usuario recién creado...")
            user = authenticate(request, username=username, password=password)
            if user is not None:
                debug_log(f"✅ Autenticación exitosa para: {user.username}")
                auth_login(request, user)
                debug_log("✅ Sesión iniciada")
                messages.success(
                    request,
                    f'¡Bienvenido {username}! Tu cuenta ha sido creada exitosamente.'
                )
                debug_log("Redirigiendo a perfil_cliente...")
                return redirect('customlogin:perfil_cliente')
            else:
                debug_log("⚠️ Autenticación fallida post-registro", "WARNING")

            messages.success(request, 'Registro exitoso. Por favor, inicia sesión.')
            return redirect('customlogin:login')

        except Exception as e:
            debug_log(f"❌ ERROR CRÍTICO en registro: {e}", "ERROR")
            traceback.print_exc()
            return render(request, 'account/login.html', {
                'error': 'Ocurrió un error al crear la cuenta. Inténtalo de nuevo.',
                'show_register': True,
                'username': username,
                'email': email
            })

    debug_log("Mostrando formulario de registro (GET)")
    return render(request, 'account/login.html', {'show_register': True})


def _validate_registration(username, email, password, password_confirm):
    """
    Valida los datos de registro.

    Returns:
        list: Lista de errores (vacía si no hay errores)
    """
    errors = []

    if not username or not email or not password:
        errors.append('Todos los campos son obligatorios')
        return errors

    if password != password_confirm:
        errors.append('Las contraseñas no coinciden')
        return errors

    if len(password) < 6:
        errors.append('La contraseña debe tener al menos 6 caracteres')
        return errors

    if User.objects.filter(username=username).exists():
        errors.append('El nombre de usuario ya está en uso')
        return errors

    if User.objects.filter(email=email).exists():
        errors.append('El correo electrónico ya está registrado')
        return errors

    return errors


# ============================================
# VISTA DE PERFIL DEL CLIENTE
# ============================================

@login_required
def perfil_cliente(request):
    """
    Vista del panel de perfil del cliente.
    Muestra información del cliente y estado del perfil.
    """
    user = request.user

    # Asegurar que tenga rol y perfil
    ensure_user_role(user, 'CLIENTE')
    cliente = ensure_cliente_profile(user)

    # Verificar si el perfil está completo
    perfil_completo = _is_profile_complete(cliente)

    context = {
        'cliente': cliente,
        'perfil_completo': perfil_completo,
        'user': user,
    }

    return render(request, 'customlogin/perfil_cliente.html', context)


def _is_profile_complete(cliente):
    """
    Verifica si el perfil del cliente está completo.

    Args:
        cliente: Instancia de Cliente

    Returns:
        bool: True si está completo
    """
    if not cliente:
        return False

    return (
            cliente.nombre_completo and
            cliente.Tipo_documento and
            cliente.numero_documento and
            not cliente.numero_documento.startswith('TEMP-') and
            cliente.numero_telefono
    )


# ============================================
# VISTA PARA COMPLETAR DATOS DEL CLIENTE
# ============================================

@login_required
def completar_datos_cliente(request):
    """
    Vista para completar o actualizar datos del cliente.
    """
    cliente = ensure_cliente_profile(request.user)

    if request.method == 'POST':
        form = ClienteExtraForm(request.POST, instance=cliente)
        if form.is_valid():
            form.save()
            messages.success(request, "Datos actualizados correctamente.")
            return redirect('index')
        else:
            messages.error(request, "Por favor corrige los errores.")
    else:
        form = ClienteExtraForm(instance=cliente)

    return render(request, 'Pagina_Ventas/completar_datos.html', {
        'form': form,
        'cliente': cliente
    })


# ============================================
# VISTA DE MIS COMPRAS
# ============================================

@login_required
def mis_compras(request):
    """
    Vista para mostrar las compras del cliente.
    """
    from carrito.models import PedidoCarrito

    try:
        cliente = Cliente.objects.get(user=request.user)
        pedidos = PedidoCarrito.objects.filter(
            cliente=cliente
        ).prefetch_related(
            'detalles__producto'
        ).order_by('-fecha_creacion')
    except Cliente.DoesNotExist:
        pedidos = []
        cliente = None

    context = {
        'cliente': cliente,
        'pedidos': pedidos,
        'user': request.user,
    }

    return render(request, 'customlogin/mis_compras.html', context)

