from django.http import HttpResponse
from apl_euphoria.models import *
from django.contrib.auth.models import User
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login as auth_login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from apl_euphoria.forms import ClienteExtraForm
from django.contrib.auth.hashers import make_password


def index(request):
    """
    Vista principal que maneja tanto la página de inicio 
    como el formulario de completar datos del cliente
    """
    context = {
        'form': None,
        'cliente': None,
    }
    
    # Si el usuario está autenticado, preparar contexto para el modal
    if request.user.is_authenticated:
        # Obtener o crear cliente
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
        
        # Si es POST, procesar formulario
        if request.method == 'POST':
            form = ClienteExtraForm(request.POST, instance=cliente)
            if form.is_valid():
                cliente_actualizado = form.save()
                
                # Sincronizar datos con User si es necesario
                user_updated = False
                if cliente_actualizado.email != request.user.email:
                    request.user.email = cliente_actualizado.email
                    user_updated = True
                
                if user_updated:
                    request.user.save()
                
                messages.success(request, "¡Datos actualizados correctamente!")
                return redirect('index')
            else:
                messages.error(request, "Por favor corrige los errores en el formulario.")
        else:
            # GET: crear formulario con datos actuales
            form = ClienteExtraForm(instance=cliente)
        
        context.update({
            'form': form,
            'cliente': cliente,
        })
    
    return render(request, 'Pagina_Ventas/Pagina-Ventas.html', context)


def gestion(request):
    return render(request, 'pagina_ventas/home.html')


def login(request):
    """Renombrada para evitar conflicto con la función login de Django"""
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)

        if user is not None:
            auth_login(request, user)

            # Redirigir según el tipo de usuario
            if hasattr(user, "cliente"):
                return redirect("index")
            elif hasattr(user, "proveedor"):
                return redirect("dashboard_proveedor")
            elif hasattr(user, "vendedor"):
                return redirect("dashboard_vendedor")
            else:
                return redirect("index")  # genérico
        else:
            messages.error(request, "Usuario o contraseña incorrectos")
            return render(request, "account/login.html")

    return render(request, "account/login.html")


def productos(request):
    return render(request,'Pagina_ventas/productos.html')


def ubicacion(request):
    return render(request,'Pagina_ventas/ubicacion.html')


def registro(request):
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

        # Crear el User (el signal se encarga de crear el Cliente)
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        messages.success(request, 'Registro exitoso. Ahora puedes iniciar sesión.')
        return redirect('login/')

    return render(request, 'account/login.html', {'show_register': True})


@login_required
def completar_datos_cliente(request):
    """
    Vista dedicada solo para completar datos (opcional)
    Puedes usar esta si quieres una página separada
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


# Vista auxiliar para debugging
def debug_cliente(request):
    """Vista para debug - eliminar en producción"""
    if request.user.is_authenticated:
        try:
            cliente = Cliente.objects.get(user=request.user)
            debug_info = {
                'user_email': request.user.email,
                'user_username': request.user.username,
                'cliente_email': cliente.email,
                'cliente_username': cliente.username,
                'cliente_nombre': cliente.nombre_completo,
            }
        except Cliente.DoesNotExist:
            debug_info = {'error': 'Cliente no existe'}
        
        return HttpResponse(f"<pre>{debug_info}</pre>")
    
    return HttpResponse("Usuario no autenticado")