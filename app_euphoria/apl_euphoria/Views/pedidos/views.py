# apl_euphoria/Views/pedidos/views.py
from django.views.generic import ListView, UpdateView, DeleteView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, get_object_or_404
from django.contrib import messages
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.db import transaction
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import Q, Sum, F, Count
from django.db.models.functions import Coalesce
from decimal import Decimal
import json
import logging
from django.utils import timezone
from datetime import timedelta
from dal import autocomplete
from dal.autocomplete import Select2QuerySetView
from django.views import View
from django.urls import reverse
from apl_euphoria.models import Venta, DetalleVenta, Factura  # AÑADIR Factura aquí
from django.template.loader import render_to_string
from io import BytesIO
from django.core.mail import EmailMultiAlternatives
from django.utils.html import strip_tags
from django.conf import settings
from xhtml2pdf import pisa
import time
import os

# === MODELOS ===
from apl_euphoria.models import Cliente, Vendedor, MetodoPago, Estado, Producto
from carrito.models import PedidoCarrito, DetallePedidoCarrito
from carrito.forms import PedidoCarritoAdminForm

logger = logging.getLogger(__name__)


def render_to_pdf(template_src, context_dict={}):
    template = render_to_string(template_src, context_dict)
    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(template.encode("UTF-8")), result)
    if not pdf.err:
        return result.getvalue()
    return None


# === JSON ENCODER PARA DECIMALES ===
class DecimalEncoder(DjangoJSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


# ===================== FUNCIÓN PARA GENERAR FACTURA AUTOMÁTICA (PARA PEDIDOS) =====================
def generar_factura_automatica_pedido(pedido, request=None):
    """
    Función reutilizable para generar factura automática cuando un pedido se marca como pagado
    """
    try:
        # Verificar si ya existe una factura para este pedido (a través de la venta asociada)
        if hasattr(pedido, 'venta_generada') and pedido.venta_generada:
            # Buscar la venta asociada a este pedido
            venta_asociada = Venta.objects.filter(id_pedido_web=pedido).first()
            if venta_asociada and Factura.objects.filter(venta=venta_asociada).exists():
                if request:
                    messages.warning(request, f'Ya existe una factura para el pedido #{pedido.id}')
                return Factura.objects.get(venta=venta_asociada)

        # Obtener datos del cliente
        cliente = pedido.cliente
        nombre_cliente = cliente.nombre_completo if cliente else "Cliente no registrado"

        # Intentar obtener email de diferentes formas
        email = None
        if hasattr(pedido, 'email') and pedido.email:
            email = pedido.email
        elif cliente:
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

        # Calcular subtotal, impuesto y total (IVA 19%)
        total_pedido = pedido.total if hasattr(pedido, 'total') else Decimal('0.00')
        subtotal = total_pedido / Decimal('1.19')
        impuesto = total_pedido - subtotal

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

        # Primero necesitamos crear o obtener la venta asociada al pedido
        venta_asociada = None
        if hasattr(pedido, 'venta_generada') and pedido.venta_generada:
            # Ya existe una venta generada, buscarla
            venta_asociada = Venta.objects.filter(id_pedido_web=pedido).first()
        else:
            # Crear la venta automáticamente
            ultima_venta = Venta.objects.all().order_by('-id_venta').first()
            num = (ultima_venta.id_venta + 1) if ultima_venta else 1

            venta_asociada = Venta.objects.create(
                id_vendedor=None,
                id_cliente=cliente,
                metodo_pago=pedido.metodo_pago if hasattr(pedido, 'metodo_pago') else '',
                total=total_pedido,
                fecha=timezone.now().date(),
                estado_pago='PA',  # Marcamos como pagado
                id_pedido_web=pedido
            )

            # Copiar detalles del pedido a la venta
            for detalle_pedido in pedido.detalles.all():
                DetalleVenta.objects.create(
                    venta=venta_asociada,
                    producto=detalle_pedido.producto,
                    cantidad=detalle_pedido.cantidad,
                    precio_unitario=detalle_pedido.precio_unitario,
                    subtotal=detalle_pedido.subtotal or (detalle_pedido.cantidad * detalle_pedido.precio_unitario)
                )

            # Marcar el pedido como con venta generada
            pedido.venta_generada = True
            pedido.save(update_fields=['venta_generada'])

        # Crear la factura asociada a la venta
        factura = Factura.objects.create(
            venta=venta_asociada,
            numero_factura=nuevo_numero,
            nombre_cliente=nombre_cliente,
            identificacion=identificacion,
            email=email,
            subtotal=subtotal,
            impuesto=impuesto,
            total=total_pedido,
            fecha_emision=timezone.now(),
            estado='no_enviada'  # Por defecto no enviada
        )

        if request:
            messages.info(request, f'Factura {nuevo_numero} generada automáticamente para pedido #{pedido.id}')

        return factura

    except Exception as e:
        if request:
            messages.error(request, f'Error al generar factura automática para pedido: {str(e)}')
        print(f"Error generando factura automática para pedido: {e}")
        return None


# ===================== LISTADO - VERSIÓN CON PAGINACIÓN DEL SERVIDOR =====================
class PedidoListView(LoginRequiredMixin, ListView):
    model = PedidoCarrito
    template_name = "Pedidos/listar_pedidos.html"
    context_object_name = 'pedidos'
    paginate_by = 10  # Esto SÍ se usa para la paginación del servidor

    def get_paginate_by(self, queryset):
        """Permite cambiar dinámicamente el número de registros por página"""
        per_page = self.request.GET.get('per_page', '10')
        try:
            return int(per_page)
        except ValueError:
            return 10

    def get_queryset(self):
        queryset = PedidoCarrito.objects.select_related('cliente').prefetch_related('detalles__producto')

        # === FILTRO VISIBILIDAD: ACTIVO / INACTIVO / TODOS ===
        visibilidad = self.request.GET.get('visibilidad')

        if visibilidad == 'inactivos':
            queryset = queryset.filter(activo=False)
        elif visibilidad == 'todos':
            pass  # muestra todos sin filtro
        else:
            # Por defecto: solo activos
            queryset = queryset.filter(activo=True)

        # === FILTRO POR FECHAS (formato YYYY-MM-DD para input type="date") ===
        fecha_inicio = self.request.GET.get('fecha_inicio')
        fecha_fin = self.request.GET.get('fecha_fin')

        if fecha_inicio:
            try:
                # Formato YYYY-MM-DD (HTML5 date input)
                # Primero intentar formato YYYY-MM-DD
                if '-' in fecha_inicio:
                    year, month, day = map(int, fecha_inicio.split('-'))
                # Si viene en formato dd/mm/aaaa (por si acaso)
                elif '/' in fecha_inicio:
                    day, month, year = map(int, fecha_inicio.split('/'))
                else:
                    raise ValueError("Formato de fecha no reconocido")

                from_date = timezone.datetime(year, month, day, 0, 0, 0)
                # Asegurarnos de que tenga zona horaria
                from_date = timezone.make_aware(from_date, timezone.get_current_timezone())
                queryset = queryset.filter(fecha_creacion__gte=from_date)
            except (ValueError, TypeError, AttributeError) as e:
                print(f"Error parseando fecha_inicio '{fecha_inicio}': {e}")
                pass

        if fecha_fin:
            try:
                # Formato YYYY-MM-DD (HTML5 date input)
                # Primero intentar formato YYYY-MM-DD
                if '-' in fecha_fin:
                    year, month, day = map(int, fecha_fin.split('-'))
                # Si viene en formato dd/mm/aaaa (por si acaso)
                elif '/' in fecha_fin:
                    day, month, year = map(int, fecha_fin.split('/'))
                else:
                    raise ValueError("Formato de fecha no reconocido")

                to_date = timezone.datetime(year, month, day, 23, 59, 59)
                # Asegurarnos de que tenga zona horaria
                to_date = timezone.make_aware(to_date, timezone.get_current_timezone())
                queryset = queryset.filter(fecha_creacion__lte=to_date)
            except (ValueError, TypeError, AttributeError) as e:
                print(f"Error parseando fecha_fin '{fecha_fin}': {e}")
                pass

        # === FILTRO ESTADO ENVÍO ===
        estado = self.request.GET.get('estado')
        if estado:
            mapping = {
                'pendiente': 'pendiente',
                'en_transito': ['en_proceso', 'en_camino', 'en_transito'],
                'entregado': 'entregado',
                'devuelto': 'devuelto',
                'cancelado': 'cancelado',
            }
            valor = mapping.get(estado)
            if isinstance(valor, list):
                queryset = queryset.filter(estado_envio__in=valor)
            elif valor:
                queryset = queryset.filter(estado_envio=valor)

        # === FILTRO ESTADO PAGO ===
        estado_pago = self.request.GET.get('estado_pago')
        if estado_pago:
            queryset = queryset.filter(estado_pago=estado_pago)

        # === BÚSQUEDA GENERAL ===
        q = self.request.GET.get('q')
        if q:
            queryset = queryset.filter(
                Q(id__icontains=q) |
                Q(cliente__nombre_completo__icontains=q) |
                Q(telefono__icontains=q) |
                Q(email__icontains=q) |
                Q(empresa_envio__icontains=q) |
                Q(numero_guia__icontains=q) |
                Q(metodo_pago__icontains=q)
            )

        # === ANOTACIONES + ORDEN ===
        return queryset.annotate(
            cantidad_items=Count('detalles'),
            total_calculado=Coalesce(Sum(F('detalles__cantidad') * F('detalles__precio_unitario')), Decimal('0.00'))
        ).order_by('-fecha_creacion')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Gestión de Pedidos'

        # === ENRIQUECER PEDIDOS PARA EL TEMPLATE ===
        pedidos = context['pedidos']
        pedidos_enriquecidos = []

        for pedido in pedidos:
            total = getattr(pedido, 'total_calculado', pedido.total or Decimal('0.00'))

            pedidos_enriquecidos.append({
                'pedido': pedido,
                'total': float(total),
                'cantidad_items': getattr(pedido, 'cantidad_items', 0),
            })

        context['pedidos'] = pedidos_enriquecidos

        # === ESTADÍSTICAS (para las tarjetas superiores) ===
        todos = PedidoCarrito.objects.all()
        context['estadisticas'] = {
            'pendiente': todos.filter(estado_envio='pendiente').count(),
            'en_transito': todos.filter(estado_envio__in=['en_proceso', 'en_camino', 'en_transito']).count(),
            'entregado': todos.filter(estado_envio='entregado').count(),
            'devuelto': todos.filter(estado_envio='devuelto').count(),
            'cancelado': todos.filter(estado_envio='cancelado').count(),
        }

        # === FILTROS ACTUALES PARA PRE-SELECT ===
        context['filter_estado_seleccionado'] = self.request.GET.get('estado', '')
        context['filter_estado_pago_seleccionado'] = self.request.GET.get('estado_pago', '')
        context['filter_q'] = self.request.GET.get('q', '')
        context['per_page'] = self.request.GET.get('per_page', '10')

        # === CONVERTIR FECHAS AL FORMATO HTML5 (YYYY-MM-DD) SI VIENEN EN OTRO FORMATO ===
        fecha_inicio = self.request.GET.get('fecha_inicio', '')
        fecha_fin = self.request.GET.get('fecha_fin', '')

        if fecha_inicio:
            # Si la fecha está en formato dd/mm/aaaa, convertir a YYYY-MM-DD
            if '/' in fecha_inicio:
                try:
                    day, month, year = map(int, fecha_inicio.split('/'))
                    context['fecha_inicio_formateada'] = f"{year:04d}-{month:02d}-{day:02d}"
                except:
                    context['fecha_inicio_formateada'] = fecha_inicio
            else:
                context['fecha_inicio_formateada'] = fecha_inicio
        else:
            context['fecha_inicio_formateada'] = ''

        if fecha_fin:
            # Si la fecha está en formato dd/mm/aaaa, convertir a YYYY-MM-DD
            if '/' in fecha_fin:
                try:
                    day, month, year = map(int, fecha_fin.split('/'))
                    context['fecha_fin_formateada'] = f"{year:04d}-{month:02d}-{day:02d}"
                except:
                    context['fecha_fin_formateada'] = fecha_fin
            else:
                context['fecha_fin_formateada'] = fecha_fin
        else:
            context['fecha_fin_formateada'] = ''

        # === INFO PARA PAGINACIÓN ===
        if self.request.GET.get('estado') or self.request.GET.get('estado_pago') or \
                self.request.GET.get('fecha_inicio') or self.request.GET.get('fecha_fin'):
            context['filtros_aplicados'] = True

        return context


# ===================== DETALLE =====================
class PedidoDetailView(LoginRequiredMixin, DetailView):
    model = PedidoCarrito
    template_name = "Pedidos/detalle_pedido.html"
    context_object_name = 'pedido'
    pk_url_kwarg = 'pk'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = f'Pedido #{self.object.id}'
        context['detalles'] = self.object.detalles.select_related('producto').all()
        context['total'] = self.object.total or Decimal('0.00')
        return context


# ===================== EDITAR PEDIDO - VERSIÓN FINAL CON FACTURACIÓN =====================
class PedidoCarritoUpdateView(LoginRequiredMixin, UpdateView):
    model = PedidoCarrito
    form_class = PedidoCarritoAdminForm
    template_name = "Pedidos/editar.html"
    success_url = reverse_lazy('apl_euphoria:pedido_lista')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = f'Editar Pedido #{self.object.id}'

        productos = Producto.objects.filter(cantidades__gt=0).values('id_producto', 'nombre', 'precio', 'cantidades')
        productos_list = []
        for p in productos:
            productos_list.append({
                'id_producto': p['id_producto'],
                'nombre': p['nombre'],
                'precio': float(p['precio']),
                'stock': p['cantidades']
            })
        context['productos'] = json.dumps(productos_list, cls=DecimalEncoder)

        if self.object.pk:
            detalles = self.object.detalles.all().select_related('producto')
            context['detalles_existentes'] = json.dumps([{
                'id': d.id,
                'producto': d.producto.id_producto,
                'nombre': d.producto.nombre,
                'cantidad': float(d.cantidad),
                'precio_unitario': float(d.precio_unitario),
                'subtotal': float(d.subtotal or (d.cantidad * d.precio_unitario))
            } for d in detalles], cls=DecimalEncoder)
        else:
            context['detalles_existentes'] = json.dumps([], cls=DecimalEncoder)

        campos_editables = ['estado_envio', 'notas', 'motivo_cancelacion', 'empresa_envio', 'numero_guia',
                            'estado_pago']
        if self.object.estado_envio == 'pendiente':
            campos_editables.append('detalles')
        context['campos_editables'] = json.dumps(campos_editables)

        return context

    def form_valid(self, form):
        try:
            with transaction.atomic():
                pedido = form.save(commit=False)
                estado_pago_anterior = PedidoCarrito.objects.get(pk=pedido.pk).estado_pago

                if pedido.estado_envio == 'cancelado':
                    motivo = self.request.POST.get('motivo_cancelacion', '').strip()
                    if not motivo:
                        messages.error(self.request, 'Debe proporcionar un motivo de cancelación.')
                        return self.form_invalid(form)
                    pedido.motivo_cancelacion = motivo

                # === ACTUALIZAR DETALLES Y STOCK (solo si está pendiente) ===
                detalles_raw = self.request.POST.get('detalles_data', '[]')
                try:
                    detalles_data = json.loads(detalles_raw)
                except:
                    detalles_data = []

                if not detalles_data:
                    messages.error(self.request, "El pedido debe tener al menos un producto.")
                    return self.form_invalid(form)

                if self.object.estado_envio == 'pendiente':
                    for detalle in self.object.detalles.all():
                        if not any(d.get('id') == detalle.id for d in detalles_data):
                            producto = detalle.producto
                            producto.cantidades += detalle.cantidad
                            producto.save()
                    self.object.detalles.all().delete()

                    total_nuevo = Decimal('0.00')
                    for item in detalles_data:
                        producto = Producto.objects.get(id_producto=item['producto'])
                        if item['cantidad'] > producto.cantidades:
                            raise ValueError(f'Stock insuficiente para {producto.nombre}')
                        DetallePedidoCarrito.objects.create(
                            pedido=pedido,
                            producto=producto,
                            cantidad=item['cantidad'],
                            precio_unitario=item['precio_unitario'],
                            subtotal=item['subtotal']
                        )
                        producto.cantidades -= item['cantidad']
                        producto.save()
                        total_nuevo += Decimal(str(item['subtotal']))
                    pedido.total = total_nuevo

                pedido.save()

                # ===================================================================
                # NUEVO: GENERAR FACTURA SI EL PEDIDO CAMBIA A PAGADO
                # ===================================================================
                if estado_pago_anterior != 'pagado' and pedido.estado_pago == 'pagado':
                    generar_factura_automatica_pedido(pedido, self.request)
                # ===================================================================

                # ===================================================================
                # DEBUG
                # ===================================================================
                print("\n" + "=" * 80)
                print("DEBUG ENVÍO DE CORREO Y FACTURACIÓN")
                print(f"Guía: '{pedido.numero_guia}'")
                print(f"Empresa: '{pedido.empresa_envio}'")
                print(f"Estado pago: '{pedido.estado_pago}'")
                print(f"guia_enviada: {pedido.guia_enviada}")
                print(f"venta_generada: {pedido.venta_generada}")
                print(f"Email cliente: '{pedido.email}'")
                print(f"Número pedido: '{pedido.numero_pedido}'")
                print("=" * 80)

                # ===================================================================
                # FACTURA AUTOMÁTICA + CORREO (FACTURA 100% IGUAL A LA DE VENTAS)
                # ===================================================================
                if (pedido.numero_guia and pedido.empresa_envio and
                        pedido.estado_pago == 'pagado' and not pedido.guia_enviada):

                    print("→ CONDICIONES CUMPLIDAS → GENERANDO FACTURA AUTOMÁTICA")

                    if not pedido.venta_generada:
                        try:
                            crear_venta_desde_pedido(pedido)
                            messages.success(self.request, f"Factura {pedido.numero_factura} generada automáticamente!")
                            print(f"FACTURA GENERADA: {pedido.numero_factura}")
                        except Exception as e:
                            messages.error(self.request, f"Error generando factura: {e}")
                            print(f"ERROR CRÍTICO: {e}")

                    # === GENERAR PDF CON REPORTLAB (EXACTAMENTE IGUAL QUE EN VENTAS) ===
                    try:
                        from io import BytesIO
                        from reportlab.lib.pagesizes import letter
                        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
                        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
                        from reportlab.lib import colors

                        pdf_buffer = BytesIO()
                        doc = SimpleDocTemplate(pdf_buffer, pagesize=letter, rightMargin=50, leftMargin=50,
                                                topMargin=40, bottomMargin=40)
                        elements = []
                        styles = getSampleStyleSheet()

                        color_morado_header = colors.HexColor("#6A3969")
                        color_borde = colors.HexColor('#CCCCCC')

                        style_title = ParagraphStyle('Title', parent=styles['Title'], fontSize=20, alignment=1,
                                                     spaceAfter=7, fontName='Helvetica-Bold')
                        style_info = ParagraphStyle('Info', parent=styles['Normal'], fontSize=10, alignment=1,
                                                    spaceAfter=2)
                        style_section = ParagraphStyle('Section', parent=styles['Normal'], fontSize=11,
                                                       fontName='Helvetica-Bold', spaceBefore=10, spaceAfter=8)
                        style_normal = ParagraphStyle('Normal', parent=styles['Normal'], fontSize=10, spaceAfter=3)
                        style_total = ParagraphStyle('Total', parent=styles['Normal'], fontSize=12, alignment=2,
                                                     fontName='Helvetica-Bold')
                        style_notes = ParagraphStyle('Notes', parent=styles['Normal'], fontSize=9, leading=12)
                        style_company = ParagraphStyle('Company', parent=styles['Normal'], fontSize=9,
                                                       textColor=colors.HexColor('#8B4789'), alignment=2)

                        # Logo
                        logo_path = os.path.join('static', 'img-pagina', 'logo index.png')
                        if os.path.exists(logo_path):
                            img = Image(logo_path, width=200, height=65)
                            img.hAlign = 'CENTER'
                            elements.append(img)
                            elements.append(Spacer(1, 8))

                        # Título
                        elements.append(Paragraph("FACTURA DE PEDIDO", style_title))
                        numero_factura = pedido.numero_factura or 'PROFORMA'
                        fecha = pedido.fecha_creacion.strftime('%d/%m/%Y')
                        elements.append(Paragraph(f"Número: {numero_factura} | Fecha: {fecha}", style_info))
                        elements.append(Paragraph("<b>Tipo:</b> Pedido por Página Web", style_info))
                        elements.append(Spacer(1, 15))

                        # Línea divisoria
                        elements.append(
                            Table([['']], colWidths=[500], style=[('LINEABOVE', (0, 0), (0, 0), 1, color_borde)]))
                        elements.append(Spacer(1, 12))

                        # Datos del pedido
                        elements.append(Paragraph("DATOS DEL PEDIDO", style_section))
                        info_izq = f"Número Pedido: {pedido.numero_pedido}<br/>Fecha: {fecha}<br/>Vendedor: EUPHORIA - Venta Online"
                        info_der = f"Método de pago: {pedido.get_metodo_pago_display()}<br/>Empresa envío: {pedido.empresa_envio or '—'}<br/>Guía: {pedido.numero_guia or 'Pendiente'}"
                        elements.append(Table([[Paragraph(info_izq, style_normal), Paragraph(info_der, style_normal)]],
                                              colWidths=[250, 250]))
                        elements.append(Spacer(1, 15))

                        # Cliente
                        elements.append(Paragraph("DATOS DEL CLIENTE", style_section))
                        cliente_info = f"Nombre: {pedido.cliente.nombre_completo}<br/>Email: {pedido.email}<br/>Teléfono: {pedido.telefono}"
                        elements.append(Paragraph(cliente_info, style_normal))
                        elements.append(Spacer(1, 15))

                        # Productos
                        data = [['PRODUCTO', 'DESCRIPCIÓN', 'CANTIDAD', 'PRECIO UNITARIO', 'SUBTOTAL']]
                        for d in pedido.detalles.all():
                            data.append([
                                d.producto.nombre,
                                'Producto de belleza natural',
                                str(d.cantidad),
                                f"{d.precio_unitario:.2f}",
                                f"{d.subtotal:.2f}"
                            ])

                        table = Table(data, colWidths=[90, 140, 70, 100, 100])
                        table.setStyle(TableStyle([
                            ('BACKGROUND', (0, 0), (-1, 0), color_morado_header),
                            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                            ('GRID', (0, 0), (-1, -1), 0.5, color_borde),
                            ('ALIGN', (2, 1), (-1, -1), 'RIGHT'),
                        ]))
                        elements.append(table)
                        elements.append(Spacer(1, 15))

                        # Total
                        elements.append(Table([['', ''], ['Total:', f"${pedido.total:,.2f}"]], colWidths=[400, 100],
                                              style=TableStyle([
                                                  ('LINEABOVE', (1, 1), (1, 1), 1, color_borde),
                                                  ('ALIGN', (1, 1), (1, 1), 'RIGHT'),
                                                  ('FONTNAME', (0, 1), (1, 1), 'Helvetica-Bold'),
                                                  ('FONTSIZE', (0, 1), (1, 1), 12),
                                              ])))
                        elements.append(Spacer(1, 25))

                        # Footer
                        notas = "<b>Notas:</b><br/>• Todos nuestros productos son 100% naturales y cruelty-free.<br/>• Plazo de devolución: 30 días.<br/>• Gracias por tu compra en línea"
                        empresa = "<b>EUPHORIA</b><br/>Cl. 11 #13-01<br/>Sogamoso-Boyacá<br/>Tel: +57 320 4890878<br/>IG: @euphoria.tienda_belleza"
                        elements.append(Table([[Paragraph(notas, style_notes), Paragraph(empresa, style_company)]],
                                              colWidths=[280, 220]))

                        # Borde rosa delgado
                        def draw_border(canvas, doc):
                            canvas.saveState()
                            canvas.setStrokeColor(colors.HexColor('#ffe9e3'))
                            canvas.setLineWidth(2)
                            canvas.rect(30, 30, 522, 728, stroke=1, fill=0)
                            canvas.restoreState()

                        doc.build(elements, onFirstPage=draw_border, onLaterPages=draw_border)
                        pdf_data = pdf_buffer.getvalue()
                        pdf_buffer.close()

                        # === ENVIAR CORREO ===
                        html_correo = render_to_string('pedidos/correo_enviado_con_factura.html', {
                            'pedido': pedido,
                            'detalles': pedido.detalles.all(),
                            'es_envio_guia': True,
                            'now': timezone.now(),
                        })

                        email = EmailMultiAlternatives(
                            subject=f"¡Tu pedido {pedido.numero_pedido} ya va en camino! - EUPHORIA",
                            body=strip_tags(html_correo),
                            from_email=settings.DEFAULT_FROM_EMAIL,
                            to=[pedido.email],
                        )
                        email.attach_alternative(html_correo, "text/html")
                        email.attach(f"Factura_{numero_factura}.pdf", pdf_data, "application/pdf")
                        email.send()

                        pedido.guia_enviada = True
                        pedido.save(update_fields=['guia_enviada'])
                        messages.success(self.request, "Correo con factura enviado al cliente")

                    except Exception as e:
                        print(f"ERROR ENVIANDO CORREO: {e}")
                        messages.warning(self.request, "Factura generada, pero error al enviar correo")

                messages.success(self.request, "Pedido actualizado correctamente.")
                return redirect(self.get_success_url())

        except Exception as e:
            print(f"ERROR GRAVE: {e}")
            messages.error(self.request, "Error inesperado.")
            return self.form_invalid(form)

    def get_success_url(self):
        return f"{reverse_lazy('apl_euphoria:pedido_lista')}?t={int(time.time())}"


# === FUNCIÓN PARA CREAR VENTA DESDE PEDIDO ===
def crear_venta_desde_pedido(pedido_carrito):
    if pedido_carrito.venta_generada:
        return  # Ya se generó

    with transaction.atomic():
        # Obtener último número de venta
        ultima_venta = Venta.objects.all().order_by('-id_venta').first()
        num = (ultima_venta.id_venta + 1) if ultima_venta else 1
        numero_factura = f"F-{str(num).zfill(6)}"

        # CREAR LA VENTA
        venta = Venta.objects.create(
            id_vendedor=None,
            id_cliente=pedido_carrito.cliente,
            metodo_pago=pedido_carrito.metodo_pago,
            total=pedido_carrito.total,
            fecha=timezone.now().date(),
            id_pedido_web=pedido_carrito
        )

        # Copiar detalles
        for detalle_pedido in pedido_carrito.detalles.all():
            DetalleVenta.objects.create(
                venta=venta,
                producto=detalle_pedido.producto,
                cantidad=detalle_pedido.cantidad,
                precio_unitario=detalle_pedido.precio_unitario,
                subtotal=detalle_pedido.subtotal or (detalle_pedido.cantidad * detalle_pedido.precio_unitario)
            )

        # Marcar como generada
        pedido_carrito.venta_generada = True
        pedido_carrito.numero_factura = numero_factura
        pedido_carrito.fecha_facturacion = timezone.now()
        pedido_carrito.guia_enviada = True
        pedido_carrito.save(update_fields=['venta_generada', 'numero_factura', 'fecha_facturacion', 'guia_enviada'])

        print(f"VENTA GENERADA CORRECTAMENTE: #{venta.id_venta} | Factura: {numero_factura}")


# ===================== ACTIVAR/DESACTIVAR PEDIDO =====================
class PedidoToggleActivoView(LoginRequiredMixin, View):
    def post(self, request, pk):
        pedido = get_object_or_404(PedidoCarrito, pk=pk)

        # Cambiamos el estado activo
        pedido.activo = not pedido.activo
        pedido.save(update_fields=['activo'])

        accion = "reactivado" if pedido.activo else "desactivado"
        messages.success(request, f'Pedido #{pedido.id} {accion} correctamente.')
        return redirect('apl_euphoria:pedido_lista')


# ===================== ELIMINAR =====================
class PedidoCarritoDeleteView(LoginRequiredMixin, DeleteView):
    model = PedidoCarrito
    template_name = "Pedidos/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:pedido_lista')

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        pedido_id = self.object.id

        try:
            with transaction.atomic():
                # Devolvemos el stock siempre
                for detalle in self.object.detalles.all():
                    producto = detalle.producto
                    producto.cantidades += detalle.cantidad
                    producto.save(update_fields=['cantidades'])

                # Eliminamos el pedido
                self.object.delete()

                messages.success(
                    request,
                    f'¡Pedido #{pedido_id} eliminado correctamente y stock devuelto!'
                )
                return redirect(self.success_url)

        except Exception as e:
            logger.exception(f"Error al eliminar pedido {pedido_id}: {e}")
            messages.error(
                request,
                f'Error al eliminar el pedido #{pedido_id}: {str(e)}'
            )
            return redirect(self.success_url)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar Pedido'
        return context


# ===================== AUTOCOMPLETES =====================
class ClienteAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Cliente.objects.all().order_by('nombre_completo')
        if self.q:
            qs = qs.filter(nombre_completo__icontains=self.q)
        return qs


class VendedorAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Vendedor.objects.filter(estado='A').order_by('nombre_completo')
        if self.q:
            qs = qs.filter(nombre_completo__icontains=self.q)
        return qs


class EstadoAutocomplete(Select2QuerySetView):
    def get_queryset(self):
        qs = Estado.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs


class MetodoPagoAutocomplete(Select2QuerySetView):
    def get_queryset(self):
        qs = MetodoPago.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs


# ===================== JSON VIEW PARA PEDIDOS (PARA EL MODAL) =====================
class PedidoJSONView(LoginRequiredMixin, View):
    def get(self, request, pk, *args, **kwargs):
        pedido = get_object_or_404(
            PedidoCarrito.objects.select_related('cliente').prefetch_related('detalles__producto'),
            pk=pk
        )

        total = getattr(pedido, 'total', None) or \
                pedido.detalles.aggregate(
                    total=Coalesce(Sum(F('cantidad') * F('precio_unitario')), Decimal('0.00'))
                )['total'] or Decimal('0.00')

        detalles = [
            {
                'id': d.id,
                'producto': {'nombre': d.producto.nombre},
                'cantidad': float(d.cantidad),
                'precio_unitario': float(d.precio_unitario),
                'subtotal': float(d.cantidad * d.precio_unitario)
            } for d in pedido.detalles.all()
        ]

        pedido_completo = {
            'id': pedido.id,
            'numero_pedido': getattr(pedido, 'numero_pedido', f'PED{pedido.id}'),
            'nombre_completo': pedido.cliente.nombre_completo if pedido.cliente else getattr(pedido, 'nombre_completo',
                                                                                             '') or '',
            'telefono': pedido.telefono or (pedido.cliente.telefono if getattr(pedido, 'cliente', None) else ''),
            'email': pedido.email or (pedido.cliente.email if getattr(pedido, 'cliente', None) else ''),
            'direccion': pedido.direccion or '',
            'direccion_secundaria': pedido.direccion_secundaria or '',
            'ciudad': pedido.ciudad or '',
            'departamento': pedido.departamento or '',
            'codigo_postal': pedido.codigo_postal or '',
            'notas': pedido.notas or '',
            'total': float(total),
            'fecha_creacion': pedido.fecha_creacion.strftime('%d/%m/%Y %H:%M') if pedido.fecha_creacion else '',
            'metodo_pago': pedido.metodo_pago,
            'metodo_pago_display': pedido.get_metodo_pago_display() if hasattr(pedido, 'get_metodo_pago_display') else (
                        pedido.metodo_pago or ''),
            'estado_pago': pedido.estado_pago,
            'empresa_envio': pedido.empresa_envio or '',
            'numero_guia': pedido.numero_guia or '',
            'requiere_factura_fisica': pedido.requiere_factura_fisica,
        }

        return JsonResponse({
            'pedido': pedido_completo,
            'detalles': detalles
        }, encoder=DecimalEncoder)