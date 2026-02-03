from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db import transaction
from django.core.mail import EmailMessage, EmailMultiAlternatives
from django.conf import settings
from django.core.mail import send_mail
import mimetypes, os

from .models import Carrito, ItemCarrito, PedidoCarrito, DetallePedidoCarrito
from apl_euphoria.models import Producto, Cliente
from .forms import CheckoutForm


# ==================================================================
# NOTIFICACIÓN AL ADMIN - CON TODOS LOS DATOS Y DISEÑO MEJORADO
# ==================================================================
def notificar_pedido_admin(pedido, comprobante_file=None):
    """
    Envía un correo al administrador con todos los datos del pedido.
    Usa EmailMultiAlternatives para incluir texto y HTML.
    Adjunta comprobante si se proporciona (FieldFile o file-like).
    """
    try:
        asunto = (f"📄 COMPROBANTE RECIBIDO - Pedido #{pedido.numero_pedido}"
                  if comprobante_file or pedido.metodo_pago == 'TR'
                  else f"🛒 NUEVO PEDIDO: {pedido.numero_pedido}")

        detalles = pedido.detalles.all()

        # HTML con estilos unificados (igual apariencia que contraentrega).
        html_content = f"""
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{pedido.numero_pedido} - EUPHORIA</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #f8f5ff;
            margin: 0;
            padding: 20px;
            color: #333;
        }}
        .email-container {{
            max-width: 600px;
            margin: 0 auto;
            background: white;
            border-radius: 16px;
            overflow: hidden;
            box-shadow: 0 6px 25px rgba(130, 86, 200, 0.2);
            border: 1px solid #e2d6fa;
        }}
        .header {{
            background: linear-gradient(135deg, #8148c0, #b785ff);
            color: white;
            padding: 25px 30px;
            text-align: center;
        }}
        .header h1 {{
            margin: 0;
            font-size: 24px;
            font-weight: 700;
        }}
        .content {{
            padding: 30px;
        }}
        .section {{
            margin-bottom: 25px;
            padding-bottom: 25px;
            border-bottom: 1px dashed #e2d6fa;
        }}
        .section-title {{
            color: #8148c0;
            font-size: 18px;
            margin-bottom: 15px;
            font-weight: 600;
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        .info-grid {{
            display: grid;
            grid-template-columns: 1fr;
            gap: 12px;
        }}
        .info-item {{
            display: flex;
            justify-content: space-between;
            padding: 8px 0;
            border-bottom: 1px solid #f0f0f0;
        }}
        .info-label {{
            font-weight: 600;
            color: #555;
            min-width: 180px;
        }}
        .info-value {{
            color: #222;
            text-align: right;
            flex: 1;
        }}
        .total-box {{
            background: linear-gradient(135deg, #f6f1ff, #e8dfff);
            border-radius: 12px;
            padding: 20px;
            text-align: center;
            margin: 25px 0;
            border: 2px solid #9b6ef3;
        }}
        .total-amount {{
            font-size: 32px;
            font-weight: 800;
            color: #8148c0;
            margin: 10px 0;
        }}

        /* UNIFICADO: estilo igual a contraentrega para la etiqueta de método */
        .payment-method {{
            display: inline-block;
            background: #e8f5e9;
            color: #2e7d32;
            padding: 8px 16px;
            border-radius: 20px;
            font-weight: 600;
            font-size: 14px;
            margin-top: 10px;
        }}

        /* COMPROBANTE: solo se muestra si existe, estilo consistente */
        .comprobante-alert {{
            background: #e8f5e9;
            border-left: 5px solid #2e7d32;
            padding: 15px;
            border-radius: 8px;
            margin: 20px 0;
            display: {'block' if comprobante_file or (pedido.comprobante and hasattr(pedido.comprobante, 'path')) else 'none'};
        }}

        .product-table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }}
        .product-table th {{
            background: #8148c0;
            color: white;
            padding: 12px 15px;
            text-align: left;
            font-weight: 600;
        }}
        .product-table td {{
            padding: 12px 15px;
            border-bottom: 1px solid #eee;
        }}
        .product-table tr:hover {{
            background: #f9f7ff;
        }}
        .footer {{
            background: #f4f1fb;
            text-align: center;
            padding: 20px;
            font-size: 14px;
            color: #777;
            border-top: 1px solid #e2d6fa;
        }}
        @media (max-width: 600px) {{
            .content {{
                padding: 20px;
            }}
            .info-item {{
                flex-direction: column;
                gap: 5px;
            }}
            .info-label {{
                min-width: auto;
            }}
            .info-value {{
                text-align: left;
            }}
        }}
    </style>
</head>
<body>
    <div class="email-container">
        <div class="header">
            <h1>{'📄 COMPROBANTE RECIBIDO' if comprobante_file or pedido.metodo_pago == 'TR' else '🛒 NUEVO PEDIDO'}</h1>
        </div>
        
        <div class="content">
            <div class="comprobante-alert">
                <strong>📎 COMPROBANTE ADJUNTO</strong>
                <p style="margin: 8px 0 0 0; font-size: 14px;">
                    Se ha adjuntado el comprobante de pago para verificación.
                </p>
            </div>
            
            <div class="section">
                <div class="section-title">
                    <span>📦 INFORMACIÓN DEL PEDIDO</span>
                </div>
                <div class="info-grid">
                    <div class="info-item">
                        <span class="info-label">Número de pedido:</span>
                        <span class="info-value"><strong>{pedido.numero_pedido}</strong></span>
                    </div>
                    <div class="info-item">
                        <span class="info-label">Cliente:</span>
                        <span class="info-value">{pedido.nombre_completo}</span>
                    </div>
                    <div class="info-item">
                        <span class="info-label">Teléfono:</span>
                        <span class="info-value">{pedido.telefono}</span>
                    </div>
                    <div class="info-item">
                        <span class="info-label">Correo:</span>
                        <span class="info-value">{pedido.email}</span>
                    </div>
                    <div class="info-item">
                        <span class="info-label">Fecha:</span>
                        <span class="info-value">{pedido.fecha_creacion.strftime('%d/%m/%Y %H:%M')}</span>
                    </div>
                </div>
            </div>
            
            {f'''
            <div class="section">
                <div class="section-title">
                    <span>🛍️ PRODUCTOS ({detalles.count()})</span>
                </div>
                <table class="product-table">
                    <thead>
                        <tr>
                            <th>Producto</th>
                            <th>Cantidad</th>
                            <th>Precio</th>
                            <th>Subtotal</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join([f'''
                        <tr>
                            <td>{detalle.producto.nombre}</td>
                            <td>{detalle.cantidad}</td>
                            <td>${detalle.precio_unitario:,.0f} COP</td>
                            <td>${detalle.subtotal:,.0f} COP</td>
                        </tr>
                        ''' for detalle in detalles])}
                    </tbody>
                </table>
            </div>
            ''' if detalles.exists() else ''}
            
            <div class="total-box">
                <div style="font-size: 14px; color: #666;">TOTAL DEL PEDIDO</div>
                <div class="total-amount">${pedido.total:,.0f} COP</div>
                <div class="payment-method">
                    {'💳 Transferencia Bancaria' if pedido.metodo_pago == 'TR' else '💰 Contraentrega'}
                </div>
                {'<div style="margin-top: 10px; color: #c62828; font-size: 14px;">⏳ Pendiente de aprobación</div>' if pedido.metodo_pago == 'TR' else ''}
            </div>
            
            <div class="section">
                <div class="section-title">
                    <span>📝 NOTAS ADICIONALES</span>
                </div>
                <div style="background: #f9f9f9; padding: 15px; border-radius: 8px;">
                    {pedido.notas or 'Sin notas especificadas por el cliente.'}
                </div>
            </div>
        </div>
        
        <div class="footer">
            <p>© 2025 EUPHORIA Beauty Store • Notificación automática</p>
            <p style="font-size: 12px; margin-top: 8px;">ID: {pedido.numero_pedido} • {pedido.fecha_creacion.strftime('%d/%m/%Y %H:%M')}</p>
        </div>
    </div>
</body>
</html>
        """

        text_content = f"""
{'📄 COMPROBANTE RECIBIDO' if comprobante_file or pedido.metodo_pago == 'TR' else '🛒 NUEVO PEDIDO'}

Pedido: {pedido.numero_pedido}
Cliente: {pedido.nombre_completo}
Teléfono: {pedido.telefono}
Email: {pedido.email}
Dirección: {pedido.direccion}
Ciudad: {pedido.ciudad}
Departamento: {pedido.departamento}
Total: ${pedido.total:,.0f} COP
Método: {'Transferencia (pendiente)' if pedido.metodo_pago == 'TR' else 'Contraentrega'}
Fecha: {pedido.fecha_creacion.strftime('%d/%m/%Y %H:%M')}

{'📎 COMPROBANTE ADJUNTO: Sí' if comprobante_file or (hasattr(pedido, 'comprobante') and pedido.comprobante) else ''}
        """.strip()

        msg = EmailMultiAlternatives(
            subject=asunto,
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=['soporteuphoria@gmail.com'],
        )
        msg.attach_alternative(html_content, "text/html")

        # Función helper para adjuntar file-like o FieldFile
        def attach_file_obj(obj, preferred_name=None):
            if hasattr(obj, 'path') and os.path.exists(obj.path):
                filename = os.path.basename(obj.path)
                with open(obj.path, 'rb') as f:
                    data = f.read()
            elif hasattr(obj, 'read'):
                filename = getattr(obj, 'name', preferred_name or 'comprobante')
                # Si es InMemoryUploadedFile/file-like, asegurarse de apuntar al inicio
                try:
                    obj.seek(0)
                except Exception:
                    pass
                data = obj.read()
            else:
                return
            mime = mimetypes.guess_type(filename)[0] or 'application/octet-stream'
            msg.attach(filename, data, mime)

        # Adjuntar comprobante_file (si se pasó) o pedido.comprobante
        if comprobante_file:
            attach_file_obj(comprobante_file)
        elif hasattr(pedido, 'comprobante') and getattr(pedido, 'comprobante'):
            try:
                attach_file_obj(pedido.comprobante)
            except Exception as e:
                print(f"⚠️ No se pudo adjuntar comprobante desde pedido: {e}")

        msg.send(fail_silently=False)
        print(f"✅ Correo HTML enviado correctamente: {asunto}")
        return True

    except Exception as e:
        print(f"❌ Error CRÍTICO al enviar correo HTML: {e}")
        raise

# ==================================================================
# FUNCIÓN SEPARADA para enviar correo simple SOLO si es necesario
# ==================================================================
def notificar_pedido_admin_simple(pedido):
    """Función separada para enviar correo simple SOLO cuando falle el HTML"""
    try:
        simple_subject = f"Nuevo pedido: {pedido.numero_pedido}"
        simple_message = f"""
Nuevo pedido recibido:

Pedido: {pedido.numero_pedido}
Cliente: {pedido.nombre_completo}
Teléfono: {pedido.telefono}
Email: {pedido.email}
Total: ${pedido.total:,.0f} COP
Método: {'Transferencia' if pedido.metodo_pago == 'TR' else 'Contraentrega'}
        """.strip()
        
        send_mail(
            subject=simple_subject,
            message=simple_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=['soporteuphoria@gmail.com'],
            fail_silently=True,
        )
        print(f"✅ Correo simple enviado como fallback")
        return True
    except Exception as e:
        print(f"❌ Error en correo simple también: {e}")
        return False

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

        # Validar que existe un cliente asociado o crear uno temporal para ADMIN/VENDEDOR
    try:
        cliente = Cliente.objects.get(user=request.user)
    except Cliente.DoesNotExist:
        # Verificar si el usuario es ADMIN o VENDEDOR
        from customlogin.models import UserRole
        try:
            user_role = UserRole.objects.get(user=request.user)
            if user_role.role in ['ADMIN', 'VENDEDOR']:
                # Crear un cliente temporal para ADMIN/VENDEDOR si quieren hacer una compra de prueba
                cliente, created = Cliente.objects.get_or_create(
                    user=request.user,
                    defaults={
                        'nombre_completo': request.user.get_full_name() or request.user.username,
                        'Tipo_documento': 'CC',
                        'numero_documento': f"ADMIN-{request.user.id}",
                        'numero_telefono': '0000000000',
                    }
                )
                if created:
                    messages.info(request, 'Se ha creado un perfil temporal para realizar la compra')
            else:
                messages.error(request, 'Debes completar tu perfil antes de realizar una compra')
                return redirect('index')
        except UserRole.DoesNotExist:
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
                # Eliminado: envío duplicado (EmailMessage simple)
                # Ahora sólo enviamos el correo HTML bonito que maneja adjuntos
                notificar_pedido_admin(pedido_pendiente, pedido_pendiente.comprobante)

                print("✅ Correo con comprobante (HTML) enviado correctamente")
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
                        messages.success(request,
                                         f'¡Pedido {pedido.numero_pedido} realizado exitosamente! Pagarás al recibir.')
                        return redirect('carrito:confirmacion_pedido', pedido_id=pedido.id)

                    # Si es transferencia, devolver JSON para modal de pago
                    else:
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
                'direccion_secundaria': pedido_pendiente.direccion_secundaria or '',
                'ciudad': pedido_pendiente.ciudad,
                'departamento': pedido_pendiente.departamento,
                'codigo_postal': pedido_pendiente.codigo_postal or '',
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
        # Si no tiene cliente, mostrar mensaje informativo
        from customlogin.models import UserRole
        try:
            user_role = UserRole.objects.get(user=request.user)
            if user_role.role in ['ADMIN', 'VENDEDOR']:
                messages.info(request, 'No tienes pedidos como cliente. Accede al panel de gestión para ver todos los pedidos.')
            else:
                messages.warning(request, 'Debes completar tu perfil antes de realizar compras.')
        except UserRole.DoesNotExist:
            messages.warning(request, 'Debes completar tu perfil antes de realizar compras.')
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