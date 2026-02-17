from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, get_object_or_404
from apl_euphoria.models import Venta, Vendedor, DetalleVenta, Producto, Pedido, Cliente, Factura
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from apl_euphoria.forms import VentaForm, DetalleVentaForm
from django.contrib import messages
from django.forms import inlineformset_factory
from django.core.serializers.json import DjangoJSONEncoder
from decimal import Decimal
import json
from django.utils import timezone
from apl_euphoria.models import PagoNuevo, Cliente
from django.db import transaction
from django.http import HttpResponseRedirect
from django.db.models import Q
from datetime import datetime
from django.http import JsonResponse
import logging
import random

logger = logging.getLogger(__name__)


# Generador simple de identificadores para clientes ocasionales
def generar_nombre_random(venta_id=None):
    """
    Genera un nombre de cliente consistente basado en el ID de la venta.
    Si se proporciona venta_id, SIEMPRE generará el mismo nombre para ese ID.
    Si no se proporciona, genera uno aleatorio (para uso en listar).
    """
    if venta_id is not None:
        # Usar el ID de venta como semilla para generar SIEMPRE el mismo nombre
        random.seed(venta_id)

    # Patrones: "Cliente 1", "Cliente AB12", "Cliente 1234", "Cliente x9y"
    def p_num():
        return f"Cliente {random.randint(1, 999)}"

    def p_letters_num():
        letters = ''.join(random.choices('ABCDEFGHIJKLMNOPQRSTUVWXYZ', k=2))
        return f"Cliente {letters}{random.randint(1, 99)}"

    def p_big():
        return f"Cliente {random.randint(1000, 9999)}"

    def p_code():
        code = ''.join(random.choices('abcdefghijklmnopqrstuvwxyz0123456789', k=3))
        return f"Cliente {code}"

    nombre = random.choice([p_num, p_letters_num, p_big, p_code])()

    # Resetear la semilla para no afectar otros randoms
    if venta_id is not None:
        random.seed()

    return nombre


class DecimalEncoder(DjangoJSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


DetalleVentaFormSet = inlineformset_factory(Venta, DetalleVenta, form=DetalleVentaForm, extra=0, can_delete=True)


def _obtener_cliente_por_venta(venta):
    """
    Devuelve un objeto Cliente válido asociado a la venta si existe,
    intenta obtenerlo desde la venta, desde el pedido web asociado,
    o crea/usa un cliente 'invitado' para evitar null en la FK.
    """
    try:
        # 1) cliente directo en la venta
        cliente = getattr(venta, 'id_cliente', None)
        if cliente:
            return cliente

        # 2) si la venta viene de un pedido web
        pedido_web = getattr(venta, 'id_pedido_web', None) or getattr(venta, 'id_pedido', None)
        if pedido_web and getattr(pedido_web, 'cliente', None):
            return pedido_web.cliente

        # 3) fallback: crear o usar un cliente invitado (único)
        invitado_email = 'invitado@euphoria.local'
        cliente_invitado, created = Cliente.objects.get_or_create(
            email=invitado_email,
            defaults={'nombre_completo': 'Cliente Invitado', 'numero_telefono': ''}
        )
        return cliente_invitado
    except Exception as e:
        print(f"⚠️ _obtener_cliente_por_venta error: {e}")
        return None


def generar_factura_automatica(venta, request=None):
    """
    Función reutilizable para generar factura automática cuando una venta se marca como pagada
    (modificada para tolerar atributos 'total' o 'total_venta')
    """
    try:
        # Evitar crear facturas duplicadas: si ya existe una factura para esta venta, devolverla
        factura_existente = Factura.objects.filter(venta=venta).first()
        if factura_existente:
            # No notificar al usuario aquí; registrar en logs para auditoría
            logger.info("Ya existe la factura %s para la venta #%s",
                        getattr(factura_existente, 'numero_factura', 'N/A'), getattr(venta, 'id_venta', 'N/A'))
            return factura_existente

        # total seguro: soporta 'total' o 'total_venta'
        total_val = getattr(venta, 'total', None)
        if total_val is None:
            total_val = getattr(venta, 'total_venta', Decimal('0.00'))

        # Evitar división por cero / asegurar Decimal
        try:
            subtotal = Decimal(total_val) / Decimal('1.19') if total_val else Decimal('0.00')
        except Exception:
            subtotal = Decimal('0.00')

        # Obtener datos del cliente
        cliente = venta.id_cliente
        nombre_cliente = cliente.nombre_completo if cliente else "Cliente no registrado"

        # Intentar obtener email de diferentes formas
        email = None
        if cliente:
            if hasattr(cliente, 'email') and cliente.email:
                email = cliente.email
            elif hasattr(cliente, 'user') and cliente.user and hasattr(cliente.user, 'email'):
                email = cliente.user.email

        # Intentar obtener identificación
        identificacion = ""
        if cliente:
            if hasattr(cliente, 'identificacion') and cliente.identificacion:
                identificacion = cliente.identificacion
            elif hasattr(cliente, 'numero_documento'):
                identificacion = cliente.numero_documento

        # Generar número de factura secuencial
        ultima_factura = Factura.objects.order_by('-id').first()
        if ultima_factura and ultima_factura.numero_factura:
            try:
                # Extraer número de formato FACT-0001
                ultimo_numero = int(ultima_factura.numero_factura.split('-')[1])
                nuevo_numero = f"FACT-{ultimo_numero + 1:04d}"
            except (IndexError, ValueError):
                nuevo_numero = f"FACT-{Factura.objects.count() + 1:04d}"
        else:
            nuevo_numero = "FACT-0001"

        # Crear la factura
        factura = Factura.objects.create(
            venta=venta,
            numero_factura=nuevo_numero,
            nombre_cliente=nombre_cliente,
            identificacion=identificacion,
            email=email,
            subtotal=subtotal,
            impuesto=(Decimal(total_val) - subtotal) if total_val else Decimal('0.00'),
            total=Decimal(total_val) if total_val else Decimal('0.00'),
            fecha_emision=timezone.now(),
            estado='enviada' if not venta.id_pedido_web else 'no_enviada'
        )

        if request:
            messages.info(request, f'Factura {nuevo_numero} generada automáticamente para venta #{venta.id_venta}')

        return factura

    except Exception as e:
        if request:
            messages.error(request, f'Error al generar factura automática: {str(e)}')
        print(f"Error generando factura automática: {e}")
        return None


class VentaListView(ListView):
    model = Venta
    template_name = "Ventas/lista_ventas.html"
    context_object_name = 'ventas'
    paginate_by = 10

    def get_paginate_by(self, queryset):
        per_page = self.request.GET.get('per_page', '10')
        try:
            return int(per_page)
        except ValueError:
            return 10

    def get_queryset(self):
        queryset = self.model.objects.select_related(
            'id_vendedor',
            'id_cliente',
            'id_pedido_web',
            'id_pedido_web__cliente',
            'id_cliente__user'
        ).prefetch_related(
            'detalles__producto',
            'detalles__producto__categoria',
            'detalles__producto__marca'
        )

        # === FILTRO POR TIPO DE VENTA ===
        tipo_venta = self.request.GET.get('tipo_venta')
        if tipo_venta == 'presencial':
            queryset = queryset.filter(id_pedido_web__isnull=True)
        elif tipo_venta == 'pedido_web':
            queryset = queryset.filter(id_pedido_web__isnull=False)

        # === FILTRO POR ESTADO DE PAGO ===
        estado_pago = self.request.GET.get('estado_pago')
        if estado_pago:
            queryset = queryset.filter(estado_pago=estado_pago)

        # === FILTRO POR FECHAS (CORREGIDO PARA INPUT TYPE="DATE") ===
        fecha_inicio = self.request.GET.get('fecha_inicio')
        fecha_fin = self.request.GET.get('fecha_fin')

        if fecha_inicio:
            try:
                # Parsear formato YYYY-MM-DD que viene del input type="date"
                fecha_inicio_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d')
                fecha_inicio_obj = timezone.make_aware(fecha_inicio_obj)
                queryset = queryset.filter(fecha__gte=fecha_inicio_obj)
            except (ValueError, TypeError):
                pass

        if fecha_fin:
            try:
                # Parsear formato YYYY-MM-DD que viene del input type="date"
                fecha_fin_obj = datetime.strptime(fecha_fin, '%Y-%m-%d')
                # Incluir todo el día hasta las 23:59:59
                fecha_fin_obj = fecha_fin_obj.replace(hour=23, minute=59, second=59)
                fecha_fin_obj = timezone.make_aware(fecha_fin_obj)
                queryset = queryset.filter(fecha__lte=fecha_fin_obj)
            except (ValueError, TypeError):
                pass

        # === BÚSQUEDA GENERAL ===
        q = self.request.GET.get('q')
        if q:
            queryset = queryset.filter(
                Q(id_venta__icontains=q) |
                Q(id_cliente__nombre_completo__icontains=q) |
                Q(id_cliente__user__email__icontains=q) |
                Q(id_vendedor__nombre_completo__icontains=q) |
                Q(metodo_pago__icontains=q)
            )

        return queryset.order_by('-fecha', '-id_venta')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de Ventas'
        context['venta_crear_url'] = 'apl_euphoria:venta_crear'
        context['venta_editar_url'] = 'apl_euphoria:venta_editar'
        context['venta_eliminar_url'] = 'apl_euphoria:venta_eliminar'

        # === ESTADÍSTICAS ===
        todas_ventas = Venta.objects.all()
        context['estadisticas'] = {
            'total_ventas': todas_ventas.count(),
            'presenciales': todas_ventas.filter(id_pedido_web__isnull=True).count(),
            'pedidos_web': todas_ventas.filter(id_pedido_web__isnull=False).count(),
            'pagado': todas_ventas.filter(estado_pago='PA').count(),
            'pendiente': todas_ventas.filter(estado_pago='PE').count(),
            'cancelado': todas_ventas.filter(estado_pago='CA').count(),
        }

        # === ENRIQUECER VENTAS CON INFORMACIÓN ADICIONAL ===
        ventas_estructuradas = []
        for venta in context['ventas']:
            # Determinar si se puede editar o eliminar
            # No se puede si está pagada (PA)
            puede_editar_eliminar = venta.estado_pago != 'PA'

            # === MODIFICACIÓN: Determinar nombre para mostrar del CLIENTE ===
            cliente_obj = getattr(venta, 'id_cliente', None)
            if cliente_obj and getattr(cliente_obj, 'nombre_completo', None):
                cliente_display = cliente_obj.nombre_completo
            else:
                # ⭐ CAMBIO: Pasar el ID de venta para generar SIEMPRE el mismo nombre
                cliente_display = generar_nombre_random(venta.id_venta)

            # === NUEVO: Determinar nombre para mostrar del VENDEDOR ===
            vendedor_obj = getattr(venta, 'id_vendedor', None)
            if vendedor_obj and getattr(vendedor_obj, 'nombre_completo', None):
                vendedor_display = vendedor_obj.nombre_completo
            else:
                vendedor_display = 'Sin vendedor asignado'

            # === NUEVO: Determinar email del cliente ===
            cliente_email = None
            if cliente_obj:
                if hasattr(cliente_obj, 'email') and cliente_obj.email:
                    cliente_email = cliente_obj.email
                elif hasattr(cliente_obj, 'user') and cliente_obj.user and hasattr(cliente_obj.user, 'email'):
                    cliente_email = cliente_obj.user.email
            # Si no se encontró email, usar uno por defecto
            if not cliente_email:
                cliente_email = 'cliente.ocasional@euphoria.local'
            # === FIN DE MODIFICACIÓN ===

            item_dict = {
                'venta': venta,
                'tipo_venta': 'pedido_web' if venta.id_pedido_web else 'presencial',
                'puede_editar_eliminar': puede_editar_eliminar,
                'cliente_display': cliente_display,
                'vendedor_display': vendedor_display,
                'cliente_email': cliente_email,
                'detalles_json': json.dumps([
                    {
                        'id': detalle.id,
                        'producto': {'nombre': detalle.producto.nombre},
                        'cantidad': float(detalle.cantidad),
                        'precio_unitario': float(detalle.precio_unitario),
                        'subtotal': float(detalle.subtotal)
                    } for detalle in venta.detalles.all()
                ], cls=DecimalEncoder)
            }
            ventas_estructuradas.append(item_dict)

        context['ventas'] = ventas_estructuradas

        # === FILTROS ACTUALES ===
        context['filter_tipo_venta'] = self.request.GET.get('tipo_venta', '')
        context['filter_estado_pago'] = self.request.GET.get('estado_pago', '')
        context['filter_q'] = self.request.GET.get('q', '')
        context['per_page'] = self.request.GET.get('per_page', '10')
        context['filter_fecha_inicio'] = self.request.GET.get('fecha_inicio', '')
        context['filter_fecha_fin'] = self.request.GET.get('fecha_fin', '')

        return context


class VentaCreateView(CreateView):
    model = Venta
    form_class = VentaForm
    template_name = "Ventas/crear.html"
    success_url = reverse_lazy('apl_euphoria:venta_lista')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Crear Venta'

        # === MODIFICACIÓN: Personalizar labels del formulario ===
        if 'form' in context and context['form']:
            form = context['form']
            # Cambiar los labels de los campos
            if 'id_vendedor' in form.fields:
                form.fields['id_vendedor'].label = 'Vendedor'
            if 'id_cliente' in form.fields:
                form.fields['id_cliente'].label = 'Cliente'
            if 'id_pedido' in form.fields:
                form.fields['id_pedido'].label = 'Pedido'
            if 'metodo_pago' in form.fields:
                form.fields['metodo_pago'].label = 'Método de Pago'
            if 'estado_pago' in form.fields:
                form.fields['estado_pago'].label = 'Estado del Pago'
            if 'fecha' in form.fields:
                form.fields['fecha'].label = 'Fecha'
            if 'total' in form.fields:
                form.fields['total'].label = 'Total'
        # === FIN DE MODIFICACIÓN ===

        if self.request.POST:
            context['detalle_formset'] = DetalleVentaFormSet(self.request.POST)
        else:
            context['detalle_formset'] = DetalleVentaFormSet()

        # Cargar productos
        try:
            productos = Producto.objects.select_related('categoria', 'marca').filter(cantidades__gt=0)
            productos_list = []
            for p in productos:
                productos_list.append({
                    'id_producto': p.id_producto,
                    'nombre': p.nombre,
                    'precio': float(p.precio),
                    'cantidades': p.cantidades,
                    'categoria': p.categoria.nombre if p.categoria else '',
                    'marca': p.marca.nombre if p.marca else ''
                })
            context['productos_json'] = json.dumps(productos_list, cls=DecimalEncoder)
        except Exception as e:
            print(f"Error cargando productos: {e}")
            context['productos_json'] = json.dumps([])

        # Cargar vendedores
        try:
            vendedores = Vendedor.objects.filter(estado='A').values('id_vendedor', 'nombre_completo')
            context['vendedores_json'] = json.dumps(list(vendedores))
        except Exception as e:
            context['vendedores_json'] = json.dumps([])

        # Cargar clientes
        try:
            clientes = Cliente.objects.select_related('user').values(
                'id_cliente', 'nombre_completo', 'numero_telefono', 'email'
            ).order_by('nombre_completo')
            context['clientes_json'] = json.dumps(list(clientes))
        except Exception as e:
            context['clientes_json'] = json.dumps([])

        # Preservar productos cuando hay error de validación
        if self.request.POST and self.request.POST.get('detalles_data'):
            try:
                context['detalles_preservados'] = self.request.POST.get('detalles_data')
            except:
                context['detalles_preservados'] = None

        return context

    def form_valid(self, form):
        tipo_venta = self.request.POST.get('tipo_venta_hidden', 'presencial')

        if tipo_venta == 'presencial':
            return self._procesar_venta_presencial(form)
        elif tipo_venta == 'pedido':
            return self._procesar_venta_pedido(form)
        else:
            messages.error(self.request, 'Tipo de venta no válido.')
            return self.form_invalid(form)

    def form_invalid(self, form):
        context = self.get_context_data(form=form)
        if self.request.POST.get('detalles_data'):
            context['detalles_preservados'] = self.request.POST.get('detalles_data')
        return self.render_to_response(context)

    def _procesar_venta_presencial(self, form):
        detalles_data_json = self.request.POST.get('detalles_data')
        if not detalles_data_json:
            messages.error(self.request, 'Debe agregar productos a la venta.')
            return self.form_invalid(form)

        try:
            detalles_data = json.loads(detalles_data_json)
            if not detalles_data:
                messages.error(self.request, 'Debe agregar al menos un producto.')
                return self.form_invalid(form)

            with transaction.atomic():
                venta = form.save(commit=False)
                venta.id_pedido = None
                venta.id_pedido_web = None
                venta.total = Decimal('0.00')
                venta.save()

                total_calculado = Decimal('0.00')
                for detalle_data in detalles_data:
                    producto = Producto.objects.get(id_producto=detalle_data['producto'])
                    if producto.cantidades < detalle_data['cantidad']:
                        messages.error(self.request, f'Stock insuficiente para {producto.nombre}')
                        raise ValueError("Stock insuficiente")

                    detalle = DetalleVenta(
                        venta=venta,
                        producto=producto,
                        cantidad=detalle_data['cantidad'],
                        precio_unitario=Decimal(str(detalle_data['precio_unitario']))
                    )
                    detalle.save()
                    total_calculado += detalle.subtotal
                    producto.cantidades -= detalle_data['cantidad']
                    producto.save()

                venta.total = total_calculado
                venta.save()

                # ======= NUEVO: GENERAR FACTURA Y REGISTRAR PAGO SI LA VENTA ES PAGADA =======
                if venta.estado_pago == 'PA':  # PA = Pagado
                    factura_generada = generar_factura_automatica(venta, self.request)

                    # Ejecutar creación de pago y envío de correo SOLO después del commit
                    def _post_commit_pago_y_mail():
                        try:
                            # Evitar mensajes adicionales desde crear_pago_desde_venta
                            import django.contrib.messages as messages_mod
                            orig_success = getattr(messages_mod, 'success', None)
                            orig_info = getattr(messages_mod, 'info', None)
                            orig_warning = getattr(messages_mod, 'warning', None)

                            def _noop(*args, **kwargs):
                                return None

                            messages_mod.success = _noop
                            messages_mod.info = _noop
                            messages_mod.warning = _noop

                            try:
                                crear_pago_desde_venta(venta, self.request)
                            finally:
                                # Restaurar mensajes
                                if orig_success is not None:
                                    messages_mod.success = orig_success
                                if orig_info is not None:
                                    messages_mod.info = orig_info
                                if orig_warning is not None:
                                    messages_mod.warning = orig_warning

                            # Enviar correo de factura si se generó y tiene email
                            try:
                                if factura_generada and getattr(factura_generada, 'email', None):
                                    from apl_euphoria.Views.facturas.views import enviar_factura_por_email
                                    enviar_factura_por_email(factura_generada, request=self.request, es_reenvio=False)
                            except Exception as e:
                                logger.exception("Error enviando factura por email post-commit: %s", e)

                        except Exception as e:
                            logger.exception("Error en post-commit pago y correo venta: %s", e)

                    transaction.on_commit(_post_commit_pago_y_mail)
                # ============================================================

            messages.success(self.request, 'Venta creada exitosamente.')
            return HttpResponseRedirect(self.success_url)

        except Exception as e:
            messages.error(self.request, f'Error al crear la venta: {str(e)}')
            return self.form_invalid(form)

    def _procesar_venta_pedido(self, form):
        try:
            with transaction.atomic():
                venta = form.save(commit=False)
                if not venta.id_pedido or not venta.id_cliente:
                    messages.error(self.request, 'Debe seleccionar un pedido válido.')
                    return self.form_invalid(form)

                if venta.id_pedido.estado not in ['P', 'E']:
                    messages.error(self.request, f'El pedido no se puede procesar.')
                    return self.form_invalid(form)

                venta.total = Decimal('0.00')
                venta.save()

                total_calculado = Decimal('0.00')
                for detalle_pedido in venta.id_pedido.detalles.all():
                    if detalle_pedido.producto.cantidades < detalle_pedido.cantidad:
                        messages.error(self.request, f'Stock insuficiente para {detalle_pedido.producto.nombre}')
                        raise ValueError("Stock insuficiente")

                    DetalleVenta.objects.create(
                        venta=venta,
                        producto=detalle_pedido.producto,
                        cantidad=detalle_pedido.cantidad,
                        precio_unitario=detalle_pedido.precio_unitario
                    )
                    total_calculado += detalle_pedido.subtotal
                    detalle_pedido.producto.cantidades -= detalle_pedido.cantidad
                    detalle_pedido.producto.save()

                venta.total = total_calculado
                venta.save()
                venta.id_pedido.estado = 'C'
                venta.id_pedido.save()

                # ======= NUEVO: GENERAR FACTURA Y REGISTRAR PAGO SI LA VENTA ES PAGADA =======
                if venta.estado_pago == 'PA':  # PA = Pagado
                    factura_generada = generar_factura_automatica(venta, self.request)

                    def _post_commit_pago_y_mail_pedido():
                        try:
                            import django.contrib.messages as messages_mod
                            orig_success = getattr(messages_mod, 'success', None)
                            orig_info = getattr(messages_mod, 'info', None)
                            orig_warning = getattr(messages_mod, 'warning', None)

                            def _noop(*args, **kwargs):
                                return None

                            messages_mod.success = _noop;
                            messages_mod.info = _noop;
                            messages_mod.warning = _noop
                            try:
                                crear_pago_desde_venta(venta, self.request)
                            finally:
                                if orig_success is not None: messages_mod.success = orig_success
                                if orig_info is not None: messages_mod.info = orig_info
                                if orig_warning is not None: messages_mod.warning = orig_warning

                            if factura_generada and getattr(factura_generada, 'email', None):
                                try:
                                    from apl_euphoria.Views.facturas.views import enviar_factura_por_email
                                    enviar_factura_por_email(factura_generada, request=self.request, es_reenvio=False)
                                except Exception as e:
                                    logger.exception("Error enviando factura por email post-commit (pedido->venta): %s",
                                                     e)
                        except Exception as e:
                            logger.exception("Error en post-commit pago y correo venta (pedido path): %s", e)

                    transaction.on_commit(_post_commit_pago_y_mail_pedido)
                # ===================================================

            messages.success(self.request, f'Venta del pedido #{venta.id_pedido.id_pedido} procesada exitosamente.')
            return HttpResponseRedirect(self.success_url)

        except Exception as e:
            messages.error(self.request, f'Error al procesar venta por pedido: {str(e)}')
            return self.form_invalid(form)


class VentaUpdateView(UpdateView):
    model = Venta
    form_class = VentaForm
    template_name = "Ventas/editar.html"
    success_url = reverse_lazy('apl_euphoria:venta_lista')
    pk_url_kwarg = 'id_venta'

    # Protección: no permitir editar si la venta está pagada
    def dispatch(self, request, *args, **kwargs):
        venta = self.get_object()
        if venta.estado_pago == 'PA':
            messages.error(request, 'No se puede editar una venta ya pagada.')
            return redirect('apl_euphoria:venta_lista')
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        """Pasar es_venta_pedido al formulario"""
        kwargs = super().get_form_kwargs()
        kwargs['es_venta_pedido'] = bool(self.object.id_pedido or self.object.id_pedido_web)
        return kwargs

    def get_form(self, form_class=None):
        """Sobrescribir para personalizar el formulario"""
        form = super().get_form(form_class)

        # Si es venta presencial y no tiene cliente, modificar el queryset
        # para incluir una opción especial que indique "Cliente Ocasional"
        if not (self.object.id_pedido or self.object.id_pedido_web):
            if 'id_cliente' in form.fields:
                # Crear un queryset que incluya un cliente especial para "Cliente Ocasional"
                # o dejar el campo vacío con un texto informativo
                form.fields['id_cliente'].empty_label = "Sin cliente (se generará nombre aleatorio)"
                form.fields['id_cliente'].required = False

        return form

    def get_initial(self):
        """Establecer valores iniciales para el formulario"""
        initial = super().get_initial()
        venta = self.object

        # Si la venta no tiene cliente y es presencial, establecer un valor inicial especial
        if not (venta.id_pedido or venta.id_pedido_web) and not venta.id_cliente:
            # No establecer ningún valor inicial, dejar el campo vacío
            # Pero podemos agregar un atributo para que la plantilla sepa mostrar el mensaje
            pass

        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = f'Editar Venta #{self.object.id_venta}'
        context['es_venta_pedido'] = bool(self.object.id_pedido or self.object.id_pedido_web)

        # Añadir información sobre el cliente para mostrar en el template
        context['cliente_display'] = None
        context['tiene_cliente_real'] = False  # Flag para saber si tiene cliente real

        if self.object.id_cliente:
            context['cliente_display'] = self.object.id_cliente.nombre_completo
            context['tiene_cliente_real'] = True
        elif not context['es_venta_pedido']:
            # ⭐ CAMBIO: Pasar el ID de venta para generar SIEMPRE el mismo nombre
            context['cliente_display'] = generar_nombre_random(self.object.id_venta)
            context['tiene_cliente_real'] = False

        # === MODIFICACIÓN: Personalizar labels del formulario ===
        if 'form' in context and context['form']:
            form = context['form']
            # Cambiar los labels de los campos
            if 'id_vendedor' in form.fields:
                form.fields['id_vendedor'].label = 'Vendedor'
            if 'id_cliente' in form.fields:
                form.fields['id_cliente'].label = 'Cliente'
                # Si no tiene cliente real, cambiar el empty_label para mostrar el nombre generado
                if not context['tiene_cliente_real'] and not context['es_venta_pedido']:
                    form.fields['id_cliente'].empty_label = f"Cliente Ocasional: {context['cliente_display']}"
            if 'id_pedido' in form.fields:
                form.fields['id_pedido'].label = 'Pedido'
            if 'metodo_pago' in form.fields:
                form.fields['metodo_pago'].label = 'Método de Pago'
            if 'estado_pago' in form.fields:
                form.fields['estado_pago'].label = 'Estado del Pago'
            if 'fecha' in form.fields:
                form.fields['fecha'].label = 'Fecha'
            if 'total' in form.fields:
                form.fields['total'].label = 'Total'
        # === FIN DE MODIFICACIÓN ===

        # Productos disponibles (solo presenciales)
        if not context['es_venta_pedido']:
            productos = Producto.objects.values('id_producto', 'nombre', 'precio')
            context['productos_json'] = json.dumps(list(productos), cls=DecimalEncoder)

            # Detalles actuales para precargar en edición
            detalles_existentes = self.object.detalles.values(
                'producto__id_producto', 'producto__nombre',
                'cantidad', 'precio_unitario'
            )
            context['detalles_existentes_json'] = json.dumps([{
                'producto': d['producto__id_producto'],
                'nombre': d['producto__nombre'],
                'cantidad': float(d['cantidad']),
                'precio_unitario': float(d['precio_unitario'])
            } for d in detalles_existentes], cls=DecimalEncoder)
        else:
            context['productos_json'] = json.dumps([])
            context['detalles_existentes_json'] = json.dumps([])

        return context

    def form_valid(self, form):
        try:
            with transaction.atomic():
                # Obtener objeto original para preservar campos que no deben modificarse
                original = self.get_object()
                venta = form.save(commit=False)

                # Preservar valores no editables: vendedor, cliente, método, fecha
                try:
                    venta.id_vendedor = original.id_vendedor
                except Exception:
                    pass

                # MODIFICACIÓN: Manejar cliente de manera especial
                id_cliente_nuevo = form.cleaned_data.get('id_cliente')

                # Si es venta por pedido, cliente es requerido
                es_venta_pedido = bool(original.id_pedido or original.id_pedido_web)

                if es_venta_pedido:
                    # Para ventas por pedido, cliente es requerido
                    if id_cliente_nuevo:
                        venta.id_cliente = id_cliente_nuevo
                    else:
                        # Si no se proporciona cliente, mantener el original
                        venta.id_cliente = original.id_cliente
                else:
                    # Para ventas presenciales, cliente es OPCIONAL
                    if id_cliente_nuevo:
                        venta.id_cliente = id_cliente_nuevo
                    else:
                        # Si no se proporciona cliente, mantener el original (que podría ser None)
                        venta.id_cliente = original.id_cliente
                        # Si es None, se generará un nombre random en la lista de ventas

                try:
                    venta.metodo_pago = original.metodo_pago
                except Exception:
                    pass

                # IMPORTANTE: Preservar la fecha original - NO cambiar la fecha al editar
                try:
                    venta.fecha = original.fecha
                except Exception:
                    pass

                estado_pago_anterior = original.estado_pago

                # Si es venta por pedido
                if venta.id_pedido or venta.id_pedido_web:
                    venta.save()

                    # ======= NUEVO: VERIFICAR SI CAMBIÓ A PAGADO =======
                    if estado_pago_anterior != 'PA' and venta.estado_pago == 'PA':
                        factura_generada = generar_factura_automatica(venta, self.request)

                        # Crear pago DESPUÉS del commit para evitar errores dentro del atomic
                        def _crear_pago_post_commit():
                            try:
                                crear_pago_desde_venta(venta, self.request)
                            except Exception as e:
                                print(f"⚠️ Error creando registro de pago en update venta #{venta.id_venta}: {e}")

                        transaction.on_commit(_crear_pago_post_commit)
                    # ===================================================

                    messages.success(self.request, 'Venta actualizada correctamente.')
                    return HttpResponseRedirect(self.success_url)

                # Venta presencial
                detalles_json = self.request.POST.get('detalles_data', '[]')
                detalles_data = json.loads(detalles_json)

                if not detalles_data:
                    messages.error(self.request, 'Debe agregar al menos un producto.')
                    return self.form_invalid(form)

                # Guardar la venta primero para asegurar que tiene PK
                venta.save()

                # Logging para depuración: mostrar detalles recibidos
                try:
                    logger.debug(f"Detalles recibidos para update venta #{venta.pk}: %s", detalles_data)
                except Exception:
                    pass

                # Restaurar stock anterior
                for detalle in venta.detalles.all():
                    producto = detalle.producto
                    producto.cantidades += detalle.cantidad
                    producto.save()

                venta.detalles.all().delete()

                total = Decimal('0.0')
                for item in detalles_data:
                    producto = Producto.objects.get(id_producto=item['producto'])
                    cantidad = Decimal(str(item['cantidad']))

                    if producto.cantidades < cantidad:
                        messages.error(self.request, f'Stock insuficiente para {producto.nombre}')
                        return self.form_invalid(form)

                    detalle = DetalleVenta(
                        venta=venta,
                        producto=producto,
                        cantidad=cantidad,
                        precio_unitario=Decimal(str(item['precio_unitario']))
                    )
                    detalle.save()
                    total += detalle.subtotal

                    producto.cantidades -= cantidad
                    producto.save()

                venta.total = total
                venta.save()

                # ======= NUEVO: VERIFICAR SI CAMBIÓ A PAGADO =======
                if estado_pago_anterior != 'PA' and venta.estado_pago == 'PA':
                    factura_generada = generar_factura_automatica(venta, self.request)

                    def _crear_pago_post_commit_2():
                        try:
                            crear_pago_desde_venta(venta, self.request)
                        except Exception as e:
                            print(
                                f"⚠️ Error creando registro de pago en update venta (presencial) #{venta.id_venta}: {e}")

                    transaction.on_commit(_crear_pago_post_commit_2)
                # ===================================================

                messages.success(self.request, 'Venta actualizada correctamente.')
                return HttpResponseRedirect(self.success_url)

        except Exception as e:
            messages.error(self.request, f'Error al actualizar la venta: {str(e)}')
            return self.form_invalid(form)

    def form_invalid(self, form):
        # Al fallar, preservar los detalles para no perderlos
        detalles_json = self.request.POST.get('detalles_data')
        if detalles_json:
            form.data = form.data.copy()
            # Django no permite inyectar directamente, pero el JS lo restaurará desde el input hidden
        return super().form_invalid(form)


class VentaDeleteView(DeleteView):
    model = Venta
    template_name = "Ventas/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:venta_lista')
    pk_url_kwarg = 'id_venta'
    context_object_name = 'venta'

    def dispatch(self, request, *args, **kwargs):
        venta = self.get_object()
        if venta.estado_pago == 'PA':
            return redirect(
                f"{reverse_lazy('apl_euphoria:venta_lista')}?alert_type=error&alert_message=No+se+puede+eliminar+una+venta+ya+pagada")
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        messages.success(self.request, "Venta eliminada exitosamente.")
        return reverse_lazy('apl_euphoria:venta_lista')

    def delete(self, request, *args, **kwargs):
        try:
            with transaction.atomic():
                venta = self.get_object()
                venta_id = venta.id_venta

                # Devolver stock
                for detalle in venta.detalles.all():
                    producto = detalle.producto
                    producto.cantidades += detalle.cantidad
                    producto.save()

                if venta.id_pedido:
                    venta.id_pedido.estado = 'P'
                    venta.id_pedido.save()

                venta.delete()

                # Redirigir con parámetros GET
                return redirect(
                    f"{self.success_url}?alert_type=success&alert_message=Venta+{venta_id}+eliminada+correctamente")

        except Exception as e:
            return redirect(f"{self.success_url}?alert_type=error&alert_message=Error+al+eliminar+la+venta%3A+{str(e)}")


# ============================================================================
# FUNCIÓN PARA DEVOLVER DATOS DEL PEDIDO WEB EN JSON (PARA EL MODAL)
# ============================================================================
def pedido_json(request, pedido_id):
    """
    Vista que devuelve los datos de un pedido web (PedidoCarrito) en formato JSON
    """
    from carrito.models import PedidoCarrito, DetallePedidoCarrito

    pedido = get_object_or_404(PedidoCarrito, id=pedido_id)
    detalles = DetallePedidoCarrito.objects.filter(pedido=pedido).select_related('producto')

    # Intentar obtener el nombre completo de diferentes formas
    nombre_completo = getattr(pedido, 'nombre_completo', None) or \
                      getattr(pedido, 'cliente', None) and getattr(pedido.cliente, 'nombre_completo', 'Sin nombre') or \
                      'Sin nombre'

    # Intentar obtener el teléfono
    telefono = getattr(pedido, 'telefono', None) or \
               getattr(pedido, 'telefono_contacto', None) or \
               'Sin teléfono'

    # Intentar obtener el email
    email = getattr(pedido, 'email', None) or \
            (hasattr(pedido, 'cliente') and hasattr(pedido.cliente, 'email') and pedido.cliente.email) or \
            'Sin email'

    return JsonResponse({
        'pedido': {
            'id': pedido.id,
            'nombre_completo': nombre_completo,
            'telefono': telefono,
            'email': email,
            'requiere_factura_fisica': getattr(pedido, 'requiere_factura_fisica', False) or getattr(pedido,
                                                                                                    'requiere_factura',
                                                                                                    False),
            'direccion': getattr(pedido, 'direccion', None) or getattr(pedido, 'direccion_entrega', 'Sin dirección'),
            'direccion_secundaria': getattr(pedido, 'direccion_secundaria', '') or getattr(pedido,
                                                                                           'referencia_direccion', ''),
            'municipio': getattr(pedido, 'municipio', None) or getattr(pedido, 'ciudad', 'Sin municipio'),
            'departamento': getattr(pedido, 'departamento', 'Sin departamento'),
            'fecha_creacion': pedido.fecha.strftime('%d/%m/%Y %H:%M') if hasattr(pedido, 'fecha') else 'Sin fecha',
            'metodo_pago_display': pedido.get_metodo_pago_display() if hasattr(pedido,
                                                                               'get_metodo_pago_display') else 'Sin método',
            'estado_pago': getattr(pedido, 'estado_pago', 'Pagado'),
            'total': str(pedido.total) if hasattr(pedido, 'total') else '0',
            'notas': getattr(pedido, 'notas', '') or getattr(pedido, 'observaciones', '') or ''
        },
        'detalles': [
            {
                'producto': {
                    'nombre': detalle.producto.nombre
                },
                'cantidad': detalle.cantidad,
                'precio_unitario': f'${float(detalle.precio_unitario):,.0f}',
                'subtotal': f'${float(detalle.subtotal):,.0f}'
            }
            for detalle in detalles
        ]
    })


def crear_pago_desde_venta(venta, request=None):
    """
    Crea (o devuelve) un registro PagoNuevo asociado a la venta.
    Asegura cliente no nulo y usa get_or_create para evitar duplicados.
    """
    try:
        cliente_obj = _obtener_cliente_por_venta(venta)
        if cliente_obj is None:
            raise ValueError("No se pudo determinar un cliente para el pago (venta id {}).".format(
                getattr(venta, 'id_venta', 'N/A')))

        monto_total = getattr(venta, 'total', None)
        if monto_total is None:
            monto_total = getattr(venta, 'total_venta', Decimal('0.00'))
        monto_total = Decimal(monto_total or 0)

        pago, created = PagoNuevo.objects.get_or_create(
            venta=venta,
            defaults={
                'cliente': cliente_obj,
                'metodo_pago': getattr(venta, 'metodo_pago', '') or 'efectivo',
                'monto_total': monto_total,
                'monto_pagado': monto_total,
                'fecha_pago': timezone.now().date(),
                'estado': 'CO',  # completar según tus choices
                'fecha_completado': timezone.now(),
                'confirmacion_pago': 'pagado',
                'observaciones': 'Pago automático generado desde venta'
            }
        )

        if not created:
            updated = False
            if pago.monto_total != monto_total:
                pago.monto_total = monto_total;
                updated = True
            if pago.monto_pagado != monto_total:
                pago.monto_pagado = monto_total;
                updated = True
            if pago.estado != 'CO':
                pago.estado = 'CO';
                updated = True
            if pago.confirmacion_pago != 'pagado':
                pago.confirmacion_pago = 'pagado';
                updated = True
            if updated:
                pago.fecha_completado = timezone.now()
                pago.save()

        if request:
            messages.info(request, f"Pago registrado automáticamente (ID: {getattr(pago, 'id_pago', pago.pk)})")
        return pago

    except Exception as e:
        if request:
            messages.error(request, f'Error al crear registro de pago: {e}')
        print(f"Error creando pago automático desde venta: {e}")
        return None


def crear_pago_desde_pedido(pedido, request=None):
    """
    Crea (o devuelve) un PagoNuevo cuando un pedido se marca como pagado.
    """
    try:
        # Si el pedido ya tiene cliente directo, usarlo; si no, crear venta asociada y usar helper
        cliente_pedido = getattr(pedido, 'cliente', None)
        monto = getattr(pedido, 'total', None) or getattr(pedido, 'total_pedido', None) or Decimal('0.00')
        monto = Decimal(monto or 0)

        # Buscar/crear venta asociada como antes
        venta_asociada = Venta.objects.filter(id_pedido_web=pedido).first()
        if not venta_asociada:
            venta_asociada = Venta.objects.create(
                id_vendedor=None,
                id_cliente=cliente_pedido,
                metodo_pago=getattr(pedido, 'metodo_pago', '') or 'transferencia',
                total=monto,
                fecha=timezone.now().date(),
                estado_pago='PA',
                id_pedido_web=pedido
            )

        # Asegurar cliente no nulo
        cliente_obj = cliente_pedido or _obtener_cliente_por_venta(venta_asociada)
        if cliente_obj is None:
            raise ValueError("No se pudo determinar cliente para pago desde pedido.")

        pago, created = PagoNuevo.objects.get_or_create(
            venta=venta_asociada,
            defaults={
                'cliente': cliente_obj,
                'metodo_pago': getattr(pedido, 'metodo_pago', 'transferencia'),
                'monto_total': monto,
                'monto_pagado': monto,
                'fecha_pago': timezone.now().date(),
                'estado': 'CO',
                'fecha_completado': timezone.now(),
                'confirmacion_pago': 'pagado',
                'numero_transaccion': getattr(pedido, 'numero_guia', '') or '',
                'observaciones': f'Pago automático generado desde pedido #{getattr(pedido, "id", "")}'
            }
        )

        if not created:
            updated = False
            if pago.monto_total != monto:
                pago.monto_total = monto;
                updated = True
            if pago.monto_pagado != monto:
                pago.monto_pagado = monto;
                updated = True
            if pago.estado != 'CO':
                pago.estado = 'CO';
                updated = True
            if updated:
                pago.fecha_completado = timezone.now()
                pago.save()

        if request:
            messages.info(request, f"Pago registrado automáticamente (ID: {getattr(pago, 'id_pago', pago.pk)})")

        return pago

    except Exception as e:
        if request:
            messages.error(request, f'Error al crear registro de pago desde pedido: {e}')
        print(f"Error creando pago desde pedido: {e}")
        return None