from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import Carrito, ItemCarrito, PedidoCarrito, DetallePedidoCarrito
from apl_euphoria.models import Producto, Cliente
from .forms import CheckoutForm
from django.db import transaction
from django.core.mail import send_mail
import json
from django.conf import settings
from django.views.decorators.http import require_POST





# 🔹 Función para enviar correo al administrador cuando se crea un pedido
def notificar_pedido_admin(pedido):
    """Envía una notificación por correo al administrador con los datos del pedido."""
    try:
        asunto = f"🛒 Nuevo pedido recibido: {pedido.numero_pedido}"
        mensaje = (
            f"Se ha recibido un nuevo pedido.\n\n"
            f"📦 Número de pedido: {pedido.numero_pedido}\n"
            f"👤 Cliente: {pedido.nombre_completo}\n"
            f"📞 Teléfono: {pedido.telefono}\n"
            f"✉️ Correo: {pedido.email}\n"
            f"🏠 Dirección principal: {pedido.direccion}\n"
            f"🏠 Dirección secundaria: {pedido.direccion_secundaria or 'No especificada'}\n"
            f"🏙️ Ciudad: {pedido.ciudad}\n"
            f"🗺️ Departamento: {pedido.departamento}\n"
            f"💰 Total: ${pedido.total}\n"
            f"📅 Fecha: {pedido.fecha_creacion.strftime('%d/%m/%Y %H:%M')}\n"
            f"📝 Notas: {pedido.notas or 'Sin notas'}\n\n"
            f"Puedes gestionarlo desde el panel de administración."
        )

        send_mail(
            asunto,
            mensaje,
            settings.DEFAULT_FROM_EMAIL,
            ['soporteuphoria@gmail.com'],  # ✅ ahora llega al correo real
            fail_silently=False,
        )
        print("✅ Correo enviado correctamente al administrador")

    except Exception as e:
        print(f"❌ Error al enviar correo de notificación: {e}")



def obtener_o_crear_carrito(request):
    """Obtiene o crea un carrito para el usuario o sesión"""
    if request.user.is_authenticated:
        carrito, created = Carrito.objects.get_or_create(user=request.user)
        # Si el usuario acaba de loguearse y tenía un carrito de sesión, migrarlo
        session_key = request.session.session_key
        if session_key:
            carrito_sesion = Carrito.objects.filter(session_key=session_key, user__isnull=True).first()
            if carrito_sesion:
                # Migrar items del carrito de sesión al carrito del usuario
                for item in carrito_sesion.items.all():
                    item_existente = carrito.items.filter(producto=item.producto).first()
                    if item_existente:
                        item_existente.cantidad += item.cantidad
                        item_existente.save()
                    else:
                        item.carrito = carrito
                        item.save()
                carrito_sesion.delete()
    else:
        # Usuario no autenticado - usar sesión
        if not request.session.session_key:
            request.session.create()
        session_key = request.session.session_key
        carrito, created = Carrito.objects.get_or_create(session_key=session_key, user__isnull=True)

    return carrito


@require_POST
def agregar_al_carrito(request, producto_id):
    """Agrega un producto al carrito"""
    try:
        producto = get_object_or_404(Producto, id_producto=producto_id)
        cantidad = int(request.POST.get('cantidad', 1))

        # Validar stock
        if cantidad > producto.stock:
            return JsonResponse({
                'success': False,
                'message': f'Stock insuficiente. Solo hay {producto.stock} unidades disponibles.'
            })

        carrito = obtener_o_crear_carrito(request)

        # Obtener o crear el item en el carrito
        item, created = ItemCarrito.objects.get_or_create(
            carrito=carrito,
            producto=producto,
            defaults={'cantidad': cantidad}
        )

        if not created:
            # Si ya existía, aumentar la cantidad
            nueva_cantidad = item.cantidad + cantidad
            if nueva_cantidad > producto.stock:
                return JsonResponse({
                    'success': False,
                    'message': f'No puedes agregar más. Stock máximo: {producto.stock}'
                })
            item.cantidad = nueva_cantidad
            item.save()

        return JsonResponse({
            'success': True,
            'message': f'{producto.nombre} agregado al carrito',
            'carrito_count': carrito.get_cantidad_items(),
            'carrito_total': str(carrito.get_total())
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error al agregar al carrito: {str(e)}'
        })


def ver_carrito(request):
    """Vista para mostrar el contenido del carrito"""
    carrito = obtener_o_crear_carrito(request)
    items = carrito.items.all().select_related('producto')

    context = {
        'carrito': carrito,
        'items': items,
        'total': carrito.get_total(),
        'cantidad_items': carrito.get_cantidad_items()
    }

    return render(request, 'carrito/ver_carrito.html', context)


def obtener_carrito_json(request):
    """Devuelve el contenido del carrito en formato JSON para AJAX"""
    carrito = obtener_o_crear_carrito(request)
    items = carrito.items.all().select_related('producto')

    items_data = []
    for item in items:
        imagen_url = item.producto.imagen.url if item.producto.imagen else ''
        items_data.append({
            'id': item.id,
            'producto_id': item.producto.id_producto,
            'nombre': item.producto.nombre,
            'precio': str(item.producto.precio),
            'cantidad': item.cantidad,
            'subtotal': str(item.get_subtotal()),
            'imagen': imagen_url
        })

    return JsonResponse({
        'items': items_data,
        'total': str(carrito.get_total()),
        'cantidad_items': carrito.get_cantidad_items()
    })


@require_POST
def actualizar_cantidad(request, item_id):
    """Actualiza la cantidad de un item en el carrito"""
    try:
        carrito = obtener_o_crear_carrito(request)
        item = get_object_or_404(ItemCarrito, id=item_id, carrito=carrito)

        nueva_cantidad = int(request.POST.get('cantidad', 1))

        if nueva_cantidad <= 0:
            item.delete()
            return JsonResponse({
                'success': True,
                'message': 'Producto eliminado del carrito',
                'carrito_count': carrito.get_cantidad_items(),
                'carrito_total': str(carrito.get_total())
            })

        if nueva_cantidad > item.producto.stock:
            return JsonResponse({
                'success': False,
                'message': f'Stock insuficiente. Solo hay {item.producto.stock} unidades disponibles.'
            })

        item.cantidad = nueva_cantidad
        item.save()

        return JsonResponse({
            'success': True,
            'message': 'Cantidad actualizada',
            'item_subtotal': str(item.get_subtotal()),
            'carrito_count': carrito.get_cantidad_items(),
            'carrito_total': str(carrito.get_total())
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error al actualizar: {str(e)}'
        })


@require_POST
def eliminar_del_carrito(request, item_id):
    """Elimina un item del carrito"""
    try:
        carrito = obtener_o_crear_carrito(request)
        item = get_object_or_404(ItemCarrito, id=item_id, carrito=carrito)
        producto_nombre = item.producto.nombre
        item.delete()

        return JsonResponse({
            'success': True,
            'message': f'{producto_nombre} eliminado del carrito',
            'carrito_count': carrito.get_cantidad_items(),
            'carrito_total': str(carrito.get_total())
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error al eliminar: {str(e)}'
        })


def vaciar_carrito(request):
    """Vacía todo el carrito"""
    try:
        carrito = obtener_o_crear_carrito(request)
        carrito.items.all().delete()

        return JsonResponse({
            'success': True,
            'message': 'Carrito vaciado',
            'carrito_count': 0,
            'carrito_total': '0'
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error al vaciar carrito: {str(e)}'
        })


@login_required
def checkout(request):
    """Vista para el proceso de checkout (solo usuarios autenticados)"""
    carrito = obtener_o_crear_carrito(request)
    items = carrito.items.all().select_related('producto')

    # Validar que el carrito no esté vacío
    if not items.exists():
        messages.warning(request, 'Tu carrito está vacío')
        return redirect('index')

    # Validar que existe un cliente asociado
    try:
        cliente = Cliente.objects.get(user=request.user)
    except Cliente.DoesNotExist:
        messages.error(request, 'Debes completar tu perfil antes de realizar una compra')
        return redirect('index')

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Crear el pedido
                    pedido = form.save(commit=False)
                    pedido.cliente = cliente
                    pedido.total = carrito.get_total()
                    pedido.save()
                    notificar_pedido_admin(pedido)
                    

                    # Crear los detalles del pedido y actualizar stock
                    for item in items:
                        # Verificar stock nuevamente
                        if item.cantidad > item.producto.stock:
                            raise ValueError(f'Stock insuficiente para {item.producto.nombre}')

                        DetallePedidoCarrito.objects.create(
                            pedido=pedido,
                            producto=item.producto,
                            cantidad=item.cantidad,
                            precio_unitario=item.producto.precio,
                            subtotal=item.get_subtotal()
                        )

                        # Actualizar stock del producto
                        item.producto.stock -= item.cantidad
                        item.producto.save()

                    # Vaciar el carrito
                    carrito.items.all().delete()

                    messages.success(request, f'¡Pedido realizado exitosamente! Número de pedido: {pedido.numero_pedido}')
                    return redirect('carrito:confirmacion_pedido', pedido_id=pedido.id)

            except ValueError as e:
                messages.error(request, str(e))
            except Exception as e:
                messages.error(request, f'Error al procesar el pedido: {str(e)}')
        else:
            messages.error(request, 'Por favor corrige los errores en el formulario')
    else:
        # Pre-llenar el formulario con los datos del cliente
        initial_data = {
            'nombre_completo': cliente.nombre_completo,
            'telefono': cliente.numero_telefono,
            'email': getattr(getattr(cliente, 'user', None), 'email', ''),
        }
        form = CheckoutForm(initial=initial_data)

    context = {
        'form': form,
        'carrito': carrito,
        'items': items,
        'total': carrito.get_total(),
        'cliente': cliente
    }

    return render(request, 'carrito/checkout.html', context)


@login_required
def confirmacion_pedido(request, pedido_id):
    """Vista de confirmación del pedido"""
    pedido = get_object_or_404(PedidoCarrito, id=pedido_id, cliente__user=request.user)
    detalles = pedido.detalles.all().select_related('producto')

    context = {
        'pedido': pedido,
        'detalles': detalles
    }

    return render(request, 'carrito/confirmacion.html', context)


@login_required
def mis_pedidos(request):
    """Vista para ver el historial de pedidos del cliente"""
    try:
        cliente = Cliente.objects.get(user=request.user)
        pedidos = PedidoCarrito.objects.filter(cliente=cliente).prefetch_related('detalles__producto')
    except Cliente.DoesNotExist:
        pedidos = []

    context = {
        'pedidos': pedidos
    }

    return render(request, 'carrito/mis_pedidos.html', context)
