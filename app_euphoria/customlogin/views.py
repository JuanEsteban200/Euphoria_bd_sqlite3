"""
Vistas centralizadas de autenticación para customlogin.
Maneja login, registro, logout y gestión de perfil de cliente.
"""
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login as auth_login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction

from apl_euphoria.models import Cliente
from apl_euphoria.forms import ClienteExtraForm
from .models import UserRole
from .signals import ensure_user_role, ensure_cliente_profile


# ============================================
# VISTA DE LOGIN
# ============================================

def login_view(request):
    """
    Vista de inicio de sesión.
    Permite login con username o email.
    Redirige según el rol del usuario.
    """
    if request.user.is_authenticated:
        return _redirect_by_role(request.user)

    if request.method == "POST":
        identifier = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        if not identifier or not password:
            messages.error(request, "Por favor ingresa usuario y contraseña")
            return render(request, "account/login.html")

        user = _authenticate_user(request, identifier, password)

        if user is not None:
            auth_login(request, user)

            # Asegurar que tenga rol y perfil
            ensure_user_role(user, 'CLIENTE')
            ensure_cliente_profile(user)

            messages.success(request, f"Bienvenido {user.username}")
            return _redirect_by_role(user)

        messages.error(request, "Usuario o contraseña incorrectos")
        return render(request, "account/login.html")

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
    # Intentar login por username
    user = authenticate(request, username=identifier, password=password)

    if user is None:
        # Intentar login por email
        try:
            user_obj = User.objects.get(email=identifier)
            user = authenticate(request, username=user_obj.username, password=password)
        except User.DoesNotExist:
            pass

    return user


def _redirect_by_role(user):
    """
    Redirige al usuario según su rol.

    Args:
        user: Instancia de User

    Returns:
        HttpResponseRedirect
    """
    if user.is_superuser:
        return redirect("apl_euphoria:dashboard")

    try:
        user_role = UserRole.objects.get(user=user)

        if user_role.is_admin() or user_role.is_vendedor():
            return redirect("apl_euphoria:dashboard")
        else:
            return redirect("index")

    except UserRole.DoesNotExist:
        # Si no tiene rol, asignar cliente y redirigir a index
        UserRole.objects.create(user=user, role='CLIENTE')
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
    if request.user.is_authenticated:
        return redirect('index')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        password_confirm = request.POST.get('password_confirm', '')

        # Validaciones
        errors = _validate_registration(username, email, password, password_confirm)
        if errors:
            return render(request, 'account/login.html', {
                'error': errors[0],
                'show_register': True,
                'username': username,
                'email': email
            })

        try:
            with transaction.atomic():
                # Crear usuario
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password
                )

                # Asignar rol de CLIENTE
                ensure_user_role(user, 'CLIENTE')

                # Crear perfil de cliente
                ensure_cliente_profile(user)

            # Autenticar e iniciar sesión
            user = authenticate(request, username=username, password=password)
            if user is not None:
                auth_login(request, user)
                messages.success(
                    request,
                    f'¡Bienvenido {username}! Tu cuenta ha sido creada exitosamente.'
                )
                return redirect('customlogin:perfil_cliente')

            messages.success(request, 'Registro exitoso. Por favor, inicia sesión.')
            return redirect('customlogin:login')

        except Exception as e:
            print(f"❌ Error en registro: {e}")
            return render(request, 'account/login.html', {
                'error': 'Ocurrió un error al crear la cuenta. Inténtalo de nuevo.',
                'show_register': True,
                'username': username,
                'email': email
            })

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

