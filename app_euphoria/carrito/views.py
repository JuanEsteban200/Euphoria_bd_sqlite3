from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db import transaction
from django.core.mail import EmailMultiAlternatives, send_mail
from django.conf import settings
from django.urls import reverse
import mimetypes, os

from .models import Carrito, ItemCarrito, PedidoCarrito, DetallePedidoCarrito
from apl_euphoria.models import Producto, Cliente
from apl_euphoria.image_utils import get_secure_image_url
from .forms import CheckoutForm


# ==================================================================
# NOTIFICACIÓN AL ADMIN
# ==================================================================
def notificar_pedido_admin(pedido, comprobante_file=None):
    """Envía un correo al administrador con todos los datos del pedido."""
    try:
        tiene_comprobante = bool(comprobante_file or getattr(pedido, 'comprobante', None))
        asunto = f"📄 COMPROBANTE RECIBIDO - Pedido #{pedido.numero_pedido}" if tiene_comprobante else f"🛒 NUEVO PEDIDO: {pedido.numero_pedido}"
        detalles = pedido.detalles.all()
        
        # Variables para evitar f-strings gigantes
        comp_alert = '<div class="comprobante-alert"><strong>📎 COMPROBANTE ADJUNTO</strong><p style="margin: 8px 0 0 0; font-size: 14px;">Se ha adjuntado el comprobante de pago para verificación.</p></div>' if tiene_comprobante else ''
        
        prod_table = ''
        if detalles.exists():
            rows = "".join([f'<tr><td>{d.producto.nombre}</td><td>{d.cantidad}</td><td>${d.precio_unitario:,.0f} COP</td><td>${d.subtotal:,.0f} COP</td></tr>' for d in detalles])
            prod_table = f'''
            <div class="section">
                <div class="section-title">🛍️ PRODUCTOS ({detalles.count()})</div>
                <table class="product-table">
                    <thead><tr><th>Producto</th><th>Cantidad</th><th>Precio</th><th>Subtotal</th></tr></thead>
                    <tbody>{rows}</tbody>
                </table>
            </div>'''

        metodo_pago_html = '💳 Transferencia Bancaria' if pedido.metodo_pago == 'TR' else '💰 Contraentrega'
        verif_html = '<div style="margin-top: 10px; color: #c62828; font-size: 14px;">⏳ Pendiente de verificación por el administrador</div>' if pedido.metodo_pago == 'TR' else ''

        html_content = f"""
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>{pedido.numero_pedido} - EUPHORIA</title>
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f8f5ff; margin: 0; padding: 20px; color: #333; }}
        .email-container {{ max-width: 600px; margin: 0 auto; background: white; border-radius: 16px; overflow: hidden; box-shadow: 0 6px 25px rgba(130, 86, 200, 0.2); border: 1px solid #e2d6fa; }}
        .header {{ background: linear-gradient(135deg, #8148c0, #b785ff); color: white; padding: 25px 30px; text-align: center; }}
        .header h1 {{ margin: 0; font-size: 24px; font-weight: 700; }}
        .content {{ padding: 30px; }}
        .section {{ margin-bottom: 25px; padding-bottom: 25px; border-bottom: 1px dashed #e2d6fa; }}
        .section-title {{ color: #8148c0; font-size: 18px; margin-bottom: 15px; font-weight: 600; }}
        .info-item {{ display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid #f0f0f0; }}
        .info-label {{ font-weight: 600; color: #555; min-width: 180px; }}
        .info-value {{ color: #222; text-align: right; flex: 1; }}
        .total-box {{ background: linear-gradient(135deg, #f6f1ff, #e8dfff); border-radius: 12px; padding: 20px; text-align: center; margin: 25px 0; border: 2px solid #9b6ef3; }}
        .total-amount {{ font-size: 32px; font-weight: 800; color: #8148c0; margin: 10px 0; }}
        .payment-method {{ display: inline-block; background: #e8f5e9; color: #2e7d32; padding: 8px 16px; border-radius: 20px; font-weight: 600; font-size: 14px; margin-top: 10px; }}
        .comprobante-alert {{ background: #e8f5e9; border-left: 5px solid #2e7d32; padding: 15px; border-radius: 8px; margin: 20px 0; }}
        .product-table {{ width: 100%; border-collapse: collapse; margin-top: 15px; }}
        .product-table th {{ background: #8148c0; color: white; padding: 12px 15px; text-align: left; font-weight: 600; }}
        .product-table td {{ padding: 12px 15px; border-bottom: 1px solid #eee; }}
        .footer {{ background: #f4f1fb; text-align: center; padding: 20px; font-size: 14px; color: #777; border-top: 1px solid #e2d6fa; }}
    </style>
</head>
<body>
    <div class="email-container">
        <div class="header">
            <h1>{'📄 COMPROBANTE RECIBIDO' if tiene_comprobante else '🛒 NUEVO PEDIDO'}</h1>
        </div>
        <div class="content">
            {comp_alert}
            <div class="section">
                <div class="section-title">📦 INFORMACIÓN DEL PEDIDO</div>
                <div class="info-item"><span class="info-label">Número de pedido:</span><span class="info-value"><strong>{pedido.numero_pedido}</strong></span></div>
                <div class="info-item"><span class="info-label">Cliente:</span><span class="info-value">{pedido.nombre_completo}</span></div>
                <div class="info-item"><span class="info-label">Teléfono:</span><span class="info-value">{pedido.telefono}</span></div>
                <div class="info-item"><span class="info-label">Correo:</span><span class="info-value">{pedido.email}</span></div>
                <div class="info-item"><span class="info-label">Dirección:</span><span class="info-value">{pedido.direccion}</span></div>
                <div class="info-item"><span class="info-label">Departamento:</span><span class="info-value">{pedido.departamento}</span></div>
                <div class="info-item"><span class="info-label">Municipio:</span><span class="info-value">{pedido.municipio}</span></div>
                <div class="info-item"><span class="info-label">Fecha:</span><span class="info-value">{pedido.fecha_creacion.strftime('%d/%m/%Y %H:%M')}</span></div>
            </div>
            {prod_table}
            <div class="total-box">
                <div style="font-size: 14px; color: #666;">TOTAL DEL PEDIDO</div>
                <div class="total-amount">${pedido.total:,.0f} COP</div>
                <div class="payment-method">{metodo_pago_html}</div>
                {verif_html}
            </div>
            <div class="section">
                <div class="section-title">📝 NOTAS ADICIONALES</div>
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
{'📄 COMPROBANTE RECIBIDO' if tiene_comprobante else '🛒 NUEVO PEDIDO'}
Pedido: {pedido.numero_pedido}
Cliente: {pedido.nombre_completo}
Teléfono: {pedido.telefono}
Email: {pedido.email}
Dirección: {pedido.direccion}
Departamento: {pedido.departamento}
Municipio: {pedido.municipio}
Total: ${pedido.total:,.0f} COP
Método: {'Transferencia (pendiente de verificación)' if pedido.metodo_pago == 'TR' else 'Contraentrega'}
Fecha: {pedido.fecha_creacion.strftime('%d/%m/%Y %H:%M')}
{'📎 COMPROBANTE ADJUNTO: Sí' if tiene_comprobante else ''}
        """.strip()

        msg = EmailMultiAlternatives(
            subject=asunto,
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=['soporteuphoria@gmail.com'],
        )
        msg.attach_alternative(html_content, "text/html")

        def attach_file_obj(obj):
            if hasattr(obj, 'path') and os.path.exists(obj.path):
                filename = os.path.basename(obj.path)
                with open(obj.path, 'rb') as f: data = f.read()
            elif hasattr(obj, 'read'):
                filename = getattr(obj, 'name', 'comprobante')
                try: obj.seek(0)
                except Exception: pass
                data = obj.read()
            else:
                return
            mime = mimetypes.guess_type(filename)[0] or 'application/octet-stream'
            msg.attach(filename, data, mime)

        if comprobante_file:
            attach_file_obj(comprobante_file)
        elif hasattr(pedido, 'comprobante') and getattr(pedido, 'comprobante'):
            try: attach_file_obj(pedido.comprobante)
            except Exception as e: print(f"⚠️ No se pudo adjuntar comprobante: {e}")

        msg.send(fail_silently=False)
        print(f"✅ Correo HTML enviado: {asunto}")
        return True

    except Exception as e:
        print(f"❌ Error CRÍTICO al enviar correo HTML: {e}")
        raise


def notificar_pedido_admin_simple(pedido):
    """Fallback: correo simple si falla el HTML"""
    try:
        send_mail(
            subject=f"Nuevo pedido: {pedido.numero_pedido}",
            message=f"Pedido: {pedido.numero_pedido}\nCliente: {pedido.nombre_completo}\nTotal: ${pedido.total:,.0f} COP",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=['soporteuphoria@gmail.com'],
            fail_silently=True,
        )
        return True
    except Exception as e:
        print(f"❌ Error en correo simple también: {e}")
        return False


# ==================================================================
# HELPERS
# ==================================================================
def _obtener_cliente(request):
    """Retorna (cliente, error_redirect)."""
    try:
        return Cliente.objects.get(user=request.user), None
    except Cliente.DoesNotExist:
        from customlogin.models import UserRole
        try:
            user_role = UserRole.objects.get(user=request.user)
            if user_role.role in ['ADMIN', 'VENDEDOR']:
                cliente, created = Cliente.objects.get_or_create(
                    user=request.user,
                    defaults={
                        'nombre_completo': request.user.get_full_name() or request.user.username,
                        'Tipo_documento': 'CC',
                        'numero_documento': f"ADMIN-{request.user.id}",
                        'numero_telefono': '0000000000',
                    }
                )
                if created: messages.info(request, 'Se ha creado un perfil temporal para realizar la compra')
                return cliente, None
        except UserRole.DoesNotExist:
            pass
        messages.error(request, 'Debes completar tu perfil antes de realizar una compra')
        return None, redirect('index')


def obtener_o_crear_carrito(request):
    """Obtiene o crea un carrito para el usuario o sesión"""
    if request.user.is_authenticated:
        carrito, _ = Carrito.objects.get_or_create(user=request.user)
        session_key = request.session.session_key
        if session_key:
            carrito_sesion = Carrito.objects.filter(session_key=session_key, user__isnull=True).first()
            if carrito_sesion:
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
        if not request.session.session_key: request.session.create()
        carrito, _ = Carrito.objects.get_or_create(session_key=request.session.session_key, user__isnull=True)
    return carrito


# ==================================================================
# VISTAS DEL CARRITO
# ==================================================================
@require_POST
def agregar_al_carrito(request, producto_id):
    try:
        producto = get_object_or_404(Producto, id_producto=producto_id)
        cantidad = int(request.POST.get('cantidad', 1))

        if cantidad > producto.cantidades:
            return JsonResponse({'success': False, 'message': f'Stock insuficiente. Solo hay {producto.cantidades} unidades disponibles.'})

        carrito = obtener_o_crear_carrito(request)
        item, created = ItemCarrito.objects.get_or_create(carrito=carrito, producto=producto, defaults={'cantidad': cantidad})

        if not created:
            nueva_cantidad = item.cantidad + cantidad
            if nueva_cantidad > producto.cantidades:
                return JsonResponse({'success': False, 'message': f'No puedes agregar más. Stock máximo: {producto.cantidades}'})
            item.cantidad = nueva_cantidad
            item.save()

        return JsonResponse({
            'success': True, 'message': f'{producto.nombre} agregado',
            'carrito_count': carrito.get_cantidad_items(), 'carrito_total': str(carrito.get_total())
        })
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Error: {str(e)}'})


def ver_carrito(request):
    carrito = obtener_o_crear_carrito(request)
    items = carrito.items.all().select_related('producto')

    items_sin_stock = []
    for item in items:
        stock = item.producto.cantidades
        if stock == 0 or stock < item.cantidad:
            items_sin_stock.append({
                'nombre': item.producto.nombre, 'solicitado': item.cantidad,
                'disponible': stock, 'sin_stock': stock == 0
            })

    return render(request, 'carrito/ver_carrito.html', {
        'carrito': carrito, 'items': items, 'total': carrito.get_total(),
        'cantidad_items': carrito.get_cantidad_items(), 'items_sin_stock': items_sin_stock,
        'hay_problema_stock': len(items_sin_stock) > 0,
    })


def obtener_carrito_json(request):
    carrito = obtener_o_crear_carrito(request)
    items = carrito.items.all().select_related('producto')

    items_data = [{
        'id': item.id, 'producto_id': item.producto.id_producto, 'nombre': item.producto.nombre,
        'precio': str(item.producto.precio), 'cantidad': item.cantidad,
        'subtotal': str(item.get_subtotal()),
        'imagen': get_secure_image_url(item.producto.imagen, request) if item.producto.imagen else ''
    } for item in items]

    return JsonResponse({'items': items_data, 'total': str(carrito.get_total()), 'cantidad_items': carrito.get_cantidad_items()})


@require_POST
def actualizar_cantidad(request, item_id):
    try:
        carrito = obtener_o_crear_carrito(request)
        item = get_object_or_404(ItemCarrito, id=item_id, carrito=carrito)
        nueva_cantidad = int(request.POST.get('cantidad', 1))

        if nueva_cantidad <= 0:
            item.delete()
            return JsonResponse({'success': True, 'message': 'Eliminado', 'carrito_count': carrito.get_cantidad_items(), 'carrito_total': str(carrito.get_total())})

        if nueva_cantidad > item.producto.cantidades:
            return JsonResponse({'success': False, 'message': f'Stock insuficiente. Solo hay {item.producto.cantidades} unidades.'})

        item.cantidad = nueva_cantidad
        item.save()

        return JsonResponse({'success': True, 'item_subtotal': str(item.get_subtotal()), 'carrito_count': carrito.get_cantidad_items(), 'carrito_total': str(carrito.get_total())})
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Error: {str(e)}'})


@require_POST
def eliminar_del_carrito(request, item_id):
    try:
        carrito = obtener_o_crear_carrito(request)
        item = get_object_or_404(ItemCarrito, id=item_id, carrito=carrito)
        nombre = item.producto.nombre
        item.delete()
        return JsonResponse({'success': True, 'message': f'{nombre} eliminado', 'carrito_count': carrito.get_cantidad_items(), 'carrito_total': str(carrito.get_total())})
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Error: {str(e)}'})


def vaciar_carrito(request):
    try:
        carrito = obtener_o_crear_carrito(request)
        carrito.items.all().delete()
        return JsonResponse({'success': True, 'message': 'Carrito vaciado', 'carrito_count': 0, 'carrito_total': '0'})
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Error: {str(e)}'})


# ==================================================================
# CHECKOUT
# ==================================================================
@login_required
def checkout(request):
    carrito = obtener_o_crear_carrito(request)
    items = carrito.items.all().select_related('producto')

    cliente, error_redirect = _obtener_cliente(request)
    if error_redirect: return error_redirect

    pedido_pendiente = PedidoCarrito.objects.filter(cliente__user=request.user, estado_pago='pendiente_aprobacion').order_by('-fecha_creacion').first()

    if items.count() == 0 and not pedido_pendiente:
        messages.warning(request, 'Tu carrito está vacío')
        return redirect('carrito:ver_carrito')

    # Preparar items simulados
    if pedido_pendiente:
        class ItemSimulado:
            def __init__(self, detalle):
                self.producto = detalle.producto
                self.cantidad = detalle.cantidad
                self._subtotal = detalle.subtotal
            def get_subtotal(self): return self._subtotal
        items_para_template = [ItemSimulado(d) for d in pedido_pendiente.detalles.all().select_related('producto')]
        total_para_template = pedido_pendiente.total
    else:
        items_para_template = list(items)
        total_para_template = carrito.get_total()

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

        if not form.is_valid():
            if is_ajax:
                errors = {k: [str(e) for e in v] for k, v in form.errors.items()}
                return JsonResponse({'success': False, 'errors': errors, 'message': 'Corrige los errores en el formulario'})
            messages.error(request, 'Corrige los errores en el formulario.')
        else:
            try:
                with transaction.atomic():
                    metodo_pago = form.cleaned_data['metodo_pago']

                    # CASO A: Pedido pendiente existente con comprobante
                    if pedido_pendiente and pedido_pendiente.comprobante:
                        for f in ['nombre_completo', 'telefono', 'email', 'direccion', 'departamento', 'municipio', 'notas']:
                            setattr(pedido_pendiente, f, form.cleaned_data[f])
                        pedido_pendiente.requiere_factura_fisica = form.cleaned_data['requiere_factura_fisica']
                        pedido_pendiente.metodo_pago = metodo_pago
                        pedido_pendiente.estado_pago = 'en_revision'
                        pedido_pendiente.save()

                        try: notificar_pedido_admin(pedido_pendiente)
                        except Exception: notificar_pedido_admin_simple(pedido_pendiente)

                        if is_ajax:
                            return JsonResponse({'success': True, 'message': 'Pedido enviado al administrador', 'pedido_id': pedido_pendiente.id, 'redirect_url': reverse('carrito:confirmacion_pedido', kwargs={'pedido_id': pedido_pendiente.id})})
                        messages.success(request, f'¡Pedido {pedido_pendiente.numero_pedido} enviado!')
                        return redirect('carrito:confirmacion_pedido', pedido_id=pedido_pendiente.id)

                    # CASO B: Crear pedido nuevo
                    else:
                        problemas = [f"'{i.producto.nombre}': pediste {i.cantidad} pero solo hay {i.producto.cantidades} disponibles" for i in items if i.producto.cantidades < i.cantidad]
                        if problemas:
                            if is_ajax: return JsonResponse({'success': False, 'message': 'Stock insuficiente', 'stock_error': True, 'problemas': problemas})
                            messages.error(request, f'Stock insuficiente: {", ".join(problemas)}')
                            return redirect('carrito:ver_carrito')

                        pedido = form.save(commit=False)
                        pedido.cliente = cliente
                        pedido.total = carrito.get_total()
                        pedido.municipio = form.cleaned_data['municipio']
                        pedido.estado_pago = 'pendiente' if metodo_pago == 'CO' else 'pendiente_aprobacion'
                        pedido.save()

                        for item in items:
                            DetallePedidoCarrito.objects.create(
                                pedido=pedido, producto=item.producto, cantidad=item.cantidad,
                                precio_unitario=item.producto.precio, subtotal=item.get_subtotal()
                            )
                        carrito.items.all().delete()

                        if metodo_pago == 'CO':
                            try: notificar_pedido_admin(pedido)
                            except Exception: notificar_pedido_admin_simple(pedido)
                            if is_ajax:
                                return JsonResponse({'success': True, 'message': f'¡Pedido {pedido.numero_pedido} creado!', 'pedido_id': pedido.id, 'redirect_url': reverse('carrito:confirmacion_pedido', kwargs={'pedido_id': pedido.id})})
                            messages.success(request, f'¡Pedido {pedido.numero_pedido} realizado! Pagarás al recibir.')
                            return redirect('carrito:confirmacion_pedido', pedido_id=pedido.id)
                        else:
                            if is_ajax:
                                return JsonResponse({'success': True, 'message': 'Pedido creado. Sube tu comprobante.', 'pedido_id': pedido.id, 'total': str(pedido.total), 'has_comprobante': False})
                            return redirect('carrito:checkout')

            except Exception as e:
                if is_ajax: return JsonResponse({'success': False, 'message': f'Error: {str(e)}'})
                messages.error(request, f'Error: {str(e)}')
    else:
        init = {
            'nombre_completo': pedido_pendiente.nombre_completo if pedido_pendiente else cliente.nombre_completo,
            'telefono': pedido_pendiente.telefono if pedido_pendiente else cliente.numero_telefono,
            'email': pedido_pendiente.email if pedido_pendiente else request.user.email,
            'direccion': pedido_pendiente.direccion if pedido_pendiente else '',
            'departamento': pedido_pendiente.departamento if pedido_pendiente else '',
            'municipio': pedido_pendiente.municipio if pedido_pendiente else '',
            'notas': pedido_pendiente.notas if pedido_pendiente else '',
            'metodo_pago': 'TR' if pedido_pendiente else '',
            'requiere_factura_fisica': pedido_pendiente.requiere_factura_fisica if pedido_pendiente else False
        }
        form = CheckoutForm(initial=init)

    return render(request, 'carrito/checkout.html', {
        'form': form, 'carrito': carrito, 'items': items_para_template, 'total': total_para_template,
        'cliente': cliente, 'pedido_pendiente': pedido_pendiente,
        'tiene_pedido_bloqueante': pedido_pendiente is not None and items.count() > 0,
    })


# ==================================================================
# CANCELAR PEDIDO Y MIS PEDIDOS
# ==================================================================
@login_required
@require_POST
def cancelar_pedido_pendiente(request):
    pedido = PedidoCarrito.objects.filter(cliente__user=request.user, estado_pago='pendiente_aprobacion').order_by('-fecha_creacion').first()
    if not pedido: return JsonResponse({'success': False, 'message': 'No hay pedido pendiente'})
    if pedido.comprobante: return JsonResponse({'success': False, 'message': 'Ya tiene comprobante.'})

    try:
        with transaction.atomic():
            pedido.estado_pago = 'cancelado'
            pedido.save()
        return JsonResponse({'success': True, 'message': f'Pedido {pedido.numero_pedido} cancelado.'})
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Error: {str(e)}'})


@login_required
def mis_pedidos(request):
    try:
        cliente = Cliente.objects.get(user=request.user)
        pedidos = PedidoCarrito.objects.filter(cliente=cliente).prefetch_related('detalles__producto')
    except Cliente.DoesNotExist:
        from customlogin.models import UserRole
        try:
            user_role = UserRole.objects.get(user=request.user)
            if user_role.role in ['ADMIN', 'VENDEDOR']:
                messages.info(request, 'No tienes pedidos como cliente.')
            else:
                messages.warning(request, 'Debes completar tu perfil.')
        except UserRole.DoesNotExist:
            messages.warning(request, 'Debes completar tu perfil.')
        pedidos = []
    return render(request, 'carrito/mis_pedidos.html', {'pedidos': pedidos})


# ==================================================================
# COMPROBANTES
# ==================================================================
@login_required
def subir_comprobante(request):
    if request.method == 'POST' and request.FILES.get('comprobante'):
        pedido = get_object_or_404(PedidoCarrito, id=request.POST.get('pedido_id'), cliente__user=request.user)
        if pedido.metodo_pago != 'TR': return JsonResponse({'error': 'No requiere comprobante'}, status=400)
        pedido.comprobante = request.FILES['comprobante']
        pedido.estado_pago = 'pendiente_aprobacion'
        pedido.save()
        return JsonResponse({'status': 'ok', 'message': 'Comprobante guardado', 'comprobante_url': pedido.comprobante.url if pedido.comprobante else None})
    return JsonResponse({'error': 'Método no permitido'}, status=400)


@login_required
def verificar_comprobante(request):
    try:
        pedido = PedidoCarrito.objects.filter(cliente__user=request.user, estado_pago='pendiente_aprobacion').order_by('-fecha_creacion').first()
        tiene_comprobante = pedido and pedido.comprobante
        return JsonResponse({'tiene_comprobante': bool(tiene_comprobante), 'pedido_id': pedido.id if pedido else None, 'comprobante_url': pedido.comprobante.url if tiene_comprobante else None})
    except Exception:
        return JsonResponse({'tiene_comprobante': False})


@login_required
@require_POST
def eliminar_comprobante(request, pedido_id):
    pedido = get_object_or_404(PedidoCarrito, id=pedido_id, cliente__user=request.user)
    if pedido.estado_pago != 'pendiente_aprobacion' or not pedido.comprobante:
        return JsonResponse({'status': 'error', 'message': 'No se puede eliminar'}, status=400)
    try:
        pedido.comprobante.delete(save=False)
        pedido.comprobante = None
        pedido.save()
        return JsonResponse({'status': 'ok', 'message': 'Comprobante eliminado.'})
    except Exception:
        return JsonResponse({'status': 'error', 'message': 'Error al eliminar'}, status=500)


@login_required
def confirmacion_pedido(request, pedido_id):
    try:
        pedido = get_object_or_404(PedidoCarrito, id=pedido_id, cliente__user=request.user)
        return render(request, 'carrito/confirmacion.html', {'pedido': pedido, 'detalles': pedido.detalles.all().select_related('producto')})
    except Exception as e:
        messages.error(request, f'Error al cargar la confirmación: {str(e)}')
        return redirect('carrito:mis_pedidos')