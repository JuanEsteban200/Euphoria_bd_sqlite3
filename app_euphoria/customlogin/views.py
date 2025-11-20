from allauth.account.views import email
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login as auth_login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from apl_euphoria.models import Cliente
from apl_euphoria.forms import ClienteExtraForm
from .models import UserRole


from django.contrib.auth import authenticate, login as auth_login
from django.contrib import messages
from django.shortcuts import redirect, render
from django.contrib.auth.models import User

def login_view(request):
    if request.method == "POST":
        identifier = request.POST.get("username")  # Puede ser email o username
        password = request.POST.get("password")

        user = None

        # 1. Intentar login por username directo
        user = authenticate(request, username=identifier, password=password)

        # 2. Si falla, intentar login por email
        if user is None:
            try:
                user_obj = User.objects.get(email=identifier)
                user = authenticate(request, username=user_obj.username, password=password)
            except User.DoesNotExist:
                user = None

        # 3. Si el usuario existe
        if user is not None:
            auth_login(request, user)

            # Superusuario
            if user.is_superuser:
                messages.success(request, f"Bienvenido Administrador {user.username}")
                return redirect("apl_euphoria:dashboard")

            # Roles
            try:
                user_role = user.role

                if user_role.is_admin():
                    messages.success(request, f"Bienvenido Administrador {user.username}")
                    return redirect("apl_euphoria:dashboard")
                elif user_role.is_vendedor():
                    messages.success(request, f"Bienvenido Vendedor {user.username}")
                    return redirect("apl_euphoria:dashboard")
                elif user_role.is_cliente():
                    messages.success(request, f"Bienvenido {user.username}")
                    return redirect("index")
                elif user_role.is_proveedor():
                    messages.success(request, f"Bienvenido Proveedor {user.username}")
                    return redirect("apl_euphoria:dashboard")
                else:
                    return redirect("index")

            except UserRole.DoesNotExist:
                # Crear rol por defecto
                if user.is_staff or user.is_superuser:
                    UserRole.objects.create(user=user, role='ADMIN')
                    return redirect("apl_euphoria:dashboard")
                else:
                    UserRole.objects.create(user=user, role='CLIENTE')
                    return redirect("index")

        # Si el login falla
        messages.error(request, "Usuario o contraseña incorrectos")
        return render(request, "account/login.html")

    return render(request, "account/login.html")

def logout_view(request):
    """Cerrar la sesión del usuario directamente y redirigir al index."""
    try:
        logout(request)
        messages.success(request, "Has cerrado sesión exitosamente.")
    except Exception:
        pass
    return redirect('index')



def registro_view(request):
    """Vista de registro de nuevos usuarios"""
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')

        if password != password_confirm:
            return render(request, 'account/login.html', {
                'error': 'Las contraseñas no coinciden',
                'show_register': True
            })

        if User.objects.filter(username=username).exists():
            return render(request, 'account/login.html', {
                'error': 'El nombre de usuario ya está en uso',
                'show_register': True
            })

        if User.objects.filter(email=email).exists():
            return render(request, 'account/login.html', {
                'error': 'El correo electrónico ya está registrado',
                'show_register': True
            })

        # Crear el User (el signal se encarga de crear el Cliente y UserRole)
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        # Autenticar y loguear automáticamente
        user = authenticate(request, username=username, password=password)
        if user is not None:
            auth_login(request, user)
            messages.success(request, f'¡Bienvenido {username}! Tu cuenta ha sido creada exitosamente.')
            # Redirigir al perfil del cliente
            return redirect('customlogin:perfil_cliente')

        messages.success(request, 'Registro exitoso. Ahora puedes iniciar sesión.')
        return redirect('customlogin:login')

    return render(request, 'account/login.html', {'show_register': True})


@login_required
def completar_datos_cliente(request):
    """
    Vista dedicada solo para completar datos del cliente
    """
    # obtiene o crea el perfil cliente si no existe
    cliente, created = Cliente.objects.get_or_create(
        user=request.user,
        defaults={
            'username': request.user.username,
            'nombre_completo': request.user.get_full_name() or request.user.username,
            'email': request.user.email or '',
            'Tipo_documento': '',
            'numero_documento': f"TEMP-{request.user.id}",
            'numero_telefono': '',
        }
    )

    if request.method == 'POST':
        form = ClienteExtraForm(request.POST, instance=cliente)
        if form.is_valid():
            cliente_actualizado = form.save()

            # Sincronizar con User
            if cliente_actualizado.email != request.user.email:
                request.user.email = cliente_actualizado.email
                request.user.save()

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


@login_required
def perfil_cliente(request):
    """
    Vista del panel de perfil del cliente
    """
    user = request.user

    # Crear o obtener el cliente usando el campo correcto (user)
    cliente, created = Cliente.objects.get_or_create(
        user=user,
        defaults={
            'nombre_completo': user.get_full_name() or user.username,
            'Tipo_documento': '',
            'numero_documento': f"TEMP-{user.id}",
            'numero_telefono': '',
        }
    )

    # Verificar si el perfil está completo
    perfil_completo = (
        cliente.nombre_completo and
        cliente.Tipo_documento and
        cliente.numero_documento and
        not cliente.numero_documento.startswith('TEMP-') and
        cliente.numero_telefono
    )

    context = {
        'cliente': cliente,
        'perfil_completo': perfil_completo,
        'user': user,
    }

    return render(request, 'customlogin/perfil_cliente.html', context)


@login_required
def mis_compras(request):
    """
    Vista para mostrar las compras del cliente
    """
    from carrito.models import PedidoCarrito

    try:
        cliente = Cliente.objects.get(user=request.user)
        pedidos = PedidoCarrito.objects.filter(cliente=cliente).prefetch_related('detalles__producto').order_by('-fecha_creacion')
    except Cliente.DoesNotExist:
        pedidos = []
        cliente = None

    context = {
        'cliente': cliente,
        'pedidos': pedidos,
        'user': request.user,
    }

    return render(request, 'customlogin/mis_compras.html', context)

