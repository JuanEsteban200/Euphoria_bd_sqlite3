from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db import transaction
from django.core.mail import EmailMessage
from django.conf import settings
from apl_euphoria.models import Venta, DetalleVenta

from .models import Carrito, ItemCarrito, PedidoCarrito, DetallePedidoCarrito
from apl_euphoria.models import Producto, Cliente
from .forms import CheckoutForm


# ==================================================================
# NOTIFICACIÓN AL ADMIN - CON TODOS LOS DATOS
# ==================================================================
def notificar_pedido_admin(pedido, comprobante_file=None):
    """
    Envía un correo al administrador con todos los datos del pedido.
    Si se pasa comprobante_file, lo adjunta.
    """
    try:
        asunto = f"Nuevo pedido recibido: {pedido.numero_pedido}"
        if comprobante_file:
            asunto = f"Comprobante recibido - Pedido #{pedido.numero_pedido}"

        mensaje = f"""
🛒 Nuevo pedido recibido

📦 Número de pedido: {pedido.numero_pedido}
👤 Cliente: {pedido.nombre_completo}
📞 Teléfono: {pedido.telefono}
✉️ Correo: {pedido.email}

🏠 Dirección principal: {pedido.direccion}
🏡 Dirección secundaria: {pedido.direccion_secundaria or 'No especificada'}
🏙️ Ciudad: {pedido.ciudad}
🗺️ Departamento: {pedido.departamento}
📮 Código postal: {pedido.codigo_postal or 'No especificado'}

💰 Total: ${pedido.total:,.0f} COP
📅 Fecha: {pedido.fecha_creacion.strftime('%d/%m/%Y %H:%M')}
📝 Notas: {pedido.notas or 'Sin notas'}

Método de pago: {'Contraentrega' if pedido.metodo_pago == 'CO' else 'Transferencia (pendiente de aprobación)'}
        """.strip()

        email = EmailMessage(
            asunto,
            mensaje,
            settings.DEFAULT_FROM_EMAIL,
            ['soporteuphoria@gmail.com'],
        )

        if comprobante_file:
            email.attach(comprobante_file.name, comprobante_file.read(), comprobante_file.content_type)

        email.send(fail_silently=False)
        print("✅ Correo enviado al administrador correctamente")

    except Exception as e:
        print(f"❌ Error al enviar correo al admin: {e}")


# ==================================================================
# CARRITO Y PRODUCTOS
# ==================================================================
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

        # Validar stock - USA cantidades (del primer código)
        if cantidad > producto.cantidades:
            return JsonResponse({
                'success': False,
                'message': f'Stock insuficiente. Solo hay {producto.cantidades} unidades disponibles.'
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
            if nueva_cantidad > producto.cantidades:
                return JsonResponse({
                    'success': False,
                    'message': f'No puedes agregar más. Stock máximo: {producto.cantidades}'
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

        # Validar stock - USA cantidades
        if nueva_cantidad > item.producto.cantidades:
            return JsonResponse({
                'success': False,
                'message': f'Stock insuficiente. Solo hay {item.producto.cantidades} unidades disponibles.'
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


# ==================================================================
# CHECKOUT - VERSIÓN MEJORADA CON COMPROBANTE
# ==================================================================
@login_required
def checkout(request):
    """Vista para el proceso de checkout (solo usuarios autenticados)"""
    viene_de_comprobante = request.GET.get('de_comprobante') == '1'

    carrito = obtener_o_crear_carrito(request)
    items = carrito.items.all().select_related('producto')

    # Permitir entrar aunque carrito vacío si viene de comprobante
    if not items.exists() and not viene_de_comprobante:
        messages.warning(request, 'Tu carrito está vacío')
        return redirect('index')

    # Validar que existe un cliente asociado
    try:
        cliente = Cliente.objects.get(user=request.user)
    except Cliente.DoesNotExist:
        messages.error(request, 'Debes completar tu perfil antes de realizar una compra')
        return redirect('index')

    # Buscar si ya hay un pedido en transferencia pendiente con comprobante
    pedido_pendiente = None
    if not items.exists():
        pedido_pendiente = PedidoCarrito.objects.filter(
            cliente=cliente,
            metodo_pago='TR',
            estado_pago='pendiente_aprobacion',
            comprobante__isnull=False
        ).first()

    # ====== MANEJO DEL POST ======
    if request.method == 'POST':
        # CASO 1: Confirmar pedido pendiente con comprobante
        if pedido_pendiente:
            try:
                asunto = f"Comprobante recibido - Pedido #{pedido_pendiente.numero_pedido}"
                mensaje = f"""
🛒 Pedido Confirmado con Comprobante

📦 Número de pedido: {pedido_pendiente.numero_pedido}
👤 Cliente: {pedido_pendiente.nombre_completo}
📞 Teléfono: {pedido_pendiente.telefono}
✉️ Correo: {pedido_pendiente.email}

🏠 Dirección principal: {pedido_pendiente.direccion}
🏡 Dirección secundaria: {pedido_pendiente.direccion_secundaria or 'No especificada'}
🏙️ Ciudad: {pedido_pendiente.ciudad}
🗺️ Departamento: {pedido_pendiente.departamento}
📮 Código postal: {pedido_pendiente.codigo_postal or 'No especificado'}

💰 Total: ${pedido_pendiente.total:,.0f} COP
📅 Fecha: {pedido_pendiente.fecha_creacion.strftime('%d/%m/%Y %H:%M')}
📝 Notas: {pedido_pendiente.notas or 'Sin notas'}

Método de pago: Transferencia (pendiente de aprobación)
                """.strip()

                email = EmailMessage(
                    asunto,
                    mensaje,
                    settings.DEFAULT_FROM_EMAIL,
                    ['soporteuphoria@gmail.com'],
                )

                # Adjuntar el comprobante desde la ruta del archivo
                if pedido_pendiente.comprobante:
                    email.attach_file(pedido_pendiente.comprobante.path)

                email.send(fail_silently=False)
                print("✅ Correo con comprobante enviado correctamente")
                
                crear_venta_desde_pedido(pedido_pendiente)

                messages.success(request,
                                 f'¡Pedido {pedido_pendiente.numero_pedido} confirmado! Pronto revisaremos tu pago.')
                return redirect('carrito:confirmacion_pedido', pedido_id=pedido_pendiente.id)

            except Exception as e:
                print(f"❌ Error al enviar correo: {e}")
                messages.error(request, 'Hubo un error al enviar la notificación, pero tu pedido fue guardado.')
                return redirect('carrito:confirmacion_pedido', pedido_id=pedido_pendiente.id)

        # CASO 2: Crear nuevo pedido desde el formulario
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Crear el pedido
                    pedido = form.save(commit=False)
                    pedido.cliente = cliente
                    pedido.total = carrito.get_total()

                    metodo_pago = form.cleaned_data['metodo_pago']
                    pedido.estado_pago = 'pendiente' if metodo_pago == 'CO' else 'pendiente_aprobacion'
                    pedido.save()

                    # Crear los detalles del pedido y actualizar stock
                    for item in items:
                        # Verificar stock nuevamente - USA cantidades
                        if item.cantidad > item.producto.cantidades:
                            raise ValueError(f'Stock insuficiente para {item.producto.nombre}')

                        DetallePedidoCarrito.objects.create(
                            pedido=pedido,
                            producto=item.producto,
                            cantidad=item.cantidad,
                            precio_unitario=item.producto.precio,
                            subtotal=item.get_subtotal()
                        )

                        # Actualizar stock del producto - USA cantidades
                        item.producto.cantidades -= item.cantidad
                        item.producto.save()

                    # Vaciar el carrito
                    carrito.items.all().delete()

                    # Si es contraentrega, enviar correo inmediatamente
                    if metodo_pago == 'CO':
                        notificar_pedido_admin(pedido)
                        
                        crear_venta_desde_pedido(pedido)
                        
                        messages.success(request,
                                         f'¡Pedido {pedido.numero_pedido} realizado exitosamente! Pagarás al recibir.')
                        return redirect('carrito:confirmacion_pedido', pedido_id=pedido.id)

                    # Si es transferencia, devolver JSON para modal de pago
                    else:
                        
                        crear_venta_desde_pedido(pedido)
                        
                        return JsonResponse({
                            'success': True,
                            'pedido_id': pedido.id,
                            'total': str(pedido.total)
                        })

            except ValueError as e:
                messages.error(request, str(e))
            except Exception as e:
                messages.error(request, f'Error al procesar el pedido: {str(e)}')
        else:
            messages.error(request, 'Por favor corrige los errores en el formulario')

    # ====== GET REQUEST ======
    else:
        # Pre-llenar el formulario con los datos del cliente o pedido pendiente
        if pedido_pendiente:
            initial_data = {
                'nombre_completo': pedido_pendiente.nombre_completo,
                'telefono': pedido_pendiente.telefono,
                'email': pedido_pendiente.email,
                'direccion': pedido_pendiente.direccion,
                'direccion_secundaria': pedido_pendiente.direccion_secundaria,
                'ciudad': pedido_pendiente.ciudad,
                'departamento': pedido_pendiente.departamento,
                'codigo_postal': pedido_pendiente.codigo_postal,
                'notas': pedido_pendiente.notas,
                'metodo_pago': 'TR'
            }
        else:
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
        'total': carrito.get_total() if items.exists() else (pedido_pendiente.total if pedido_pendiente else 0),
        'cliente': cliente,
        'pedido_pendiente': pedido_pendiente,
        'viene_de_comprobante': viene_de_comprobante
    }

    return render(request, 'carrito/checkout.html', context)


# ==================================================================
# CONFIRMACIÓN DE PEDIDO
# ==================================================================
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


# ==================================================================
# MIS PEDIDOS
# ==================================================================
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


# ==================================================================
# SUBIR COMPROBANTE DE PAGO (TRANSFERENCIA) → SOLO GUARDA
# ==================================================================
@login_required
def subir_comprobante(request):
    """Guarda el comprobante de pago sin enviar correo todavía"""
    if request.method == 'POST' and request.FILES.get('comprobante'):
        pedido_id = request.POST.get('pedido_id')
        pedido = get_object_or_404(PedidoCarrito, id=pedido_id, cliente__user=request.user)

        if pedido.metodo_pago != 'TR':
            return JsonResponse({'error': 'Este pedido no requiere comprobante'}, status=400)

        comprobante = request.FILES['comprobante']
        pedido.comprobante = comprobante
        pedido.estado_pago = 'pendiente_aprobacion'
        pedido.save()

        # SOLO GUARDAMOS - No enviamos correo aquí
        return JsonResponse({
            'status': 'ok',
            'message': '¡Comprobante guardado! Confirma tu pedido para enviarlo.',
            'comprobante_url': pedido.comprobante.url if pedido.comprobante else None
        })

    return JsonResponse({'error': 'Método no permitido'}, status=400)

# ==================================================================
# FUNCIÓN: Crear automáticamente una Venta cuando se crea un PedidoCarrito
# ==================================================================
def crear_venta_desde_pedido(pedido):
    """
    Crea un registro en el modelo Venta (apl_euphoria) cuando se crea un PedidoCarrito
    Así aparece en tu lista de ventas actual
    """
    # Evitar crear duplicados
    if hasattr(pedido, 'venta_relacionada') and pedido.venta_relacionada:
        return

    # Determinar estado de pago
    if pedido.metodo_pago == 'CO':
        estado_pago = 'PA'  # Pagado (contraentrega)
    else:
        estado_pago = 'PP'  # Pendiente aprobación (transferencia)

    # Crear la venta
    venta = Venta.objects.create(
        id_vendedor=None,  # Puedes asignar uno por defecto si quieres
        id_cliente=pedido.cliente,
        id_pedido=pedido,  # ← ESTA ES LA CLAVE que hace que aparezca en tu lista
        metodo_pago=pedido.metodo_pago,
        estado_pago=estado_pago,
        total=pedido.total,
        fecha=pedido.fecha_creacion,
    )

    # Copiar todos los detalles
    for detalle in pedido.detalles.all():
        DetalleVenta.objects.create(
            id_venta=venta,
            id_producto=detalle.producto,
            cantidad=detalle.cantidad,
            precio_unitario=detalle.precio_unitario,
            subtotal=detalle.subtotal
        )