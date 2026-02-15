# views/facturas/views.py - VERSIÓN CORREGIDA

from django.shortcuts import get_object_or_404, redirect
from django.views.generic import ListView
from django.contrib import messages
from django.http import HttpResponse  # <-- agregado
from django.db.models import Q, Sum
from datetime import datetime
from django.utils import timezone
from apl_euphoria.models import Factura, Venta
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
import logging
from django.shortcuts import render
import uuid

logger = logging.getLogger(__name__)


# ============================================================================
# VISTA DE FACTURA LISTVIEW
# ============================================================================

class FacturaListView(ListView):
    model = Factura
    template_name = "Facturas/listar_facturas.html"
    context_object_name = 'facturas'
    paginate_by = 8

    def get_paginate_by(self, queryset):
        per_page = self.request.GET.get('per_page', '8')
        try:
            return int(per_page)
        except ValueError:
            return 8

    def get_queryset(self):
        queryset = self.model.objects.select_related('venta', 'venta__id_cliente')

        # === FILTRO POR TIPO DE VENTA ===
        tipo_venta = self.request.GET.get('tipo_venta')
        if tipo_venta:
            if tipo_venta == 'presencial':
                queryset = queryset.filter(venta__id_pedido_web__isnull=True)
            elif tipo_venta == 'pedido':
                queryset = queryset.filter(venta__id_pedido_web__isnull=False)

        # === FILTRO POR FECHAS ===
        fecha_inicio = self.request.GET.get('fecha_inicio')
        fecha_fin = self.request.GET.get('fecha_fin')

        if fecha_inicio:
            try:
                fecha_inicio_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d')
                fecha_inicio_obj = timezone.make_aware(fecha_inicio_obj)
                queryset = queryset.filter(fecha_emision__gte=fecha_inicio_obj)
            except (ValueError, TypeError):
                pass

        if fecha_fin:
            try:
                fecha_fin_obj = datetime.strptime(fecha_fin, '%Y-%m-%d')
                fecha_fin_obj = fecha_fin_obj.replace(hour=23, minute=59, second=59)
                fecha_fin_obj = timezone.make_aware(fecha_fin_obj)
                queryset = queryset.filter(fecha_emision__lte=fecha_fin_obj)
            except (ValueError, TypeError):
                pass

        # === BÚSQUEDA GENERAL ===
        q = self.request.GET.get('q')
        if q:
            queryset = queryset.filter(
                Q(numero_factura__icontains=q) |
                Q(nombre_cliente__icontains=q) |
                Q(email__icontains=q) |
                Q(venta__id_venta__icontains=q)
            )

        return queryset.order_by('-fecha_emision')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de Facturas'

        # Estadísticas
        todas_facturas = Factura.objects.all()

        context['estadisticas'] = {
            'total_facturas': todas_facturas.count(),
            'pendientes': todas_facturas.filter(estado='pendiente').count(),
            'completadas': todas_facturas.filter(estado='completada').count(),
            'total_facturado': todas_facturas.aggregate(Sum('total'))['total__sum'] or 0,
        }

        # Filtros actuales
        context['filter_tipo_venta'] = self.request.GET.get('tipo_venta', '')
        context['filter_q'] = self.request.GET.get('q', '')
        context['per_page'] = self.request.GET.get('per_page', '10')
        context['filter_fecha_inicio'] = self.request.GET.get('fecha_inicio', '')
        context['filter_fecha_fin'] = self.request.GET.get('fecha_fin', '')

        return context


# ============================================================================
# FUNCIÓN PARA ENVIAR FACTURA POR EMAIL (PARA PEDIDOS WEB) - VERSIÓN CORREGIDA
# ============================================================================

def enviar_factura_pedido_web_por_email(factura, request=None, es_reenvio=False):
    """
    Envía la factura por email al cliente - SOLO PARA PEDIDOS WEB
    Si es_reenvio=True, crea un NUEVO EMAIL INDEPENDIENTE con asunto único
    """
    try:
        # Verificar que sea un pedido web
        if not factura.venta.id_pedido_web:
            if request:
                messages.error(request, 'Esta factura no es de un pedido web')
            return False

        if not factura.email:
            if request:
                messages.error(request, 'La factura no tiene email asociado.')
            return False

        # ✅ DEBUG: Verificar datos del pedido ANTES de generar PDF
        pedido = factura.venta.id_pedido_web
        logger.info(f"📋 Pedido Web: {pedido.numero_pedido}")
        logger.info(f"📦 Detalles del pedido: {pedido.detalles.count()}")

        # Generar el PDF usando tu función existente
        pdf_content = None
        try:
            from apl_euphoria.views import generar_factura_pedido_web_pdf_bytes

            # ✅ CRÍTICO: Pasar el ID de la venta correctamente
            logger.info(f"🔍 Generando PDF para venta ID: {factura.venta.id_venta}")
            pdf_content = generar_factura_pedido_web_pdf_bytes(factura.venta.id_venta)

            if not pdf_content:
                if request:
                    messages.error(request, 'No se pudo generar el PDF de la factura.')
                return False

        except ImportError as e:
            logger.error(f"Error importando funciones de PDF: {str(e)}")
            if request:
                messages.error(request, f'Error de configuración: {str(e)}')
            return False
        except Exception as e:
            logger.error(f"Error generando PDF: {str(e)}")
            if request:
                messages.error(request, f'Error generando el PDF: {str(e)}')
            return False

        # Preparar el email
        pedido = factura.venta.id_pedido_web
        cliente_nombre = factura.nombre_cliente or pedido.cliente.nombre_completo if pedido.cliente else "Cliente"

        # CRÍTICO: Asunto ÚNICO para reenvíos (evita agrupación en Gmail)
        from django.utils import timezone
        from datetime import datetime

        if es_reenvio:
            # Para reenvíos: agregamos timestamp para hacerlo único
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            asunto = f"Factura {pedido.numero_pedido} - Reenvío {timestamp} - EUPHORIA"
            # O también puedes usar un UUID
            unique_id = str(uuid.uuid4())[:8]
            asunto = f"Factura #{pedido.numero_pedido} - Reenvío {unique_id} - EUPHORIA"
        else:
            asunto = f"Factura de tu pedido #{pedido.numero_pedido} - EUPHORIA"

        # Contexto para el template de email
        context = {
            'pedido': pedido,
            'detalles': pedido.detalles.all() if hasattr(pedido, 'detalles') else [],
            'es_envio_guia': True,
            'es_reenvio': es_reenvio,  # Nueva variable para saber si es reenvío
            'now': timezone.now(),
        }

        # Renderizar template HTML
        html_correo = render_to_string('pedidos/correo_enviado_con_factura.html', context)
        texto_plano = strip_tags(html_correo)

        # IMPORTANTE: Crear SIEMPRE un NUEVO objeto EmailMultiAlternatives
        # Con headers personalizados para evitar agrupación
        email = EmailMultiAlternatives(
            subject=asunto,
            body=texto_plano,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[factura.email],
            reply_to=[settings.DEFAULT_FROM_EMAIL],
        )

        # CRÍTICO: Headers para evitar que Gmail agrupe los correos
        if es_reenvio:
            email.extra_headers = {
                'X-Entity-Ref-ID': str(uuid.uuid4()),  # ID único para cada email
                'Message-ID': f"<{str(uuid.uuid4())}@euphoria.com>",
                'References': '',  # Vacío para no referenciar emails anteriores
                'In-Reply-To': '',  # Vacío para no responder a ningún email
            }

        # Adjuntar HTML
        email.attach_alternative(html_correo, "text/html")

        # Adjuntar PDF - SIEMPRE un nuevo archivo
        nombre_pdf = f"Factura_{factura.numero_factura}_{pedido.numero_pedido}.pdf"
        if es_reenvio:
            # Nombre único para reenvíos
            nombre_pdf = f"Factura_Reenvio_{pedido.numero_pedido}_{datetime.now().strftime('%Y%m%d')}.pdf"

        email.attach(nombre_pdf, pdf_content, 'application/pdf')

        # Enviar email
        try:
            email.send(fail_silently=False)

            # SOLO actualizar estado si NO es reenvío
            if not es_reenvio:
                factura.estado = 'completada'
                factura.fecha_envio = timezone.now()
                factura.save()

            logger.info(
                f"Factura {factura.numero_factura} {'REENVIADA como nuevo correo' if es_reenvio else 'enviada'} a {factura.email}")

            if request:
                if es_reenvio:
                    messages.success(request,
                                     f'✅ Factura {factura.numero_factura} REENVIADA como correo nuevo a {factura.email}')
                else:
                    messages.success(request,
                                     f'✅ Factura {factura.numero_factura} enviada exitosamente a {factura.email}')

            return True

        except Exception as e:
            logger.error(f"Error enviando email: {str(e)}")
            if request:
                messages.error(request, f'❌ Error enviando el email: {str(e)}')
            return False

    except Exception as e:
        logger.error(f"Error al enviar factura {factura.numero_factura}: {str(e)}")
        if request:
            messages.error(request, f'❌ Error al enviar la factura: {str(e)}')
        return False


# ============================================================================
# VISTAS PARA REENVIAR - MODIFICADA
# ============================================================================

def reenviar_factura_email(request, id_factura):
        """
        Reenviar factura por email al cliente - SOLO PARA PEDIDOS WEB
        """
        factura = get_object_or_404(Factura, id=id_factura)

        # Verificar que sea un pedido web
        if not factura.venta.id_pedido_web:
            messages.error(request, 'Esta función solo está disponible para facturas de pedidos web')
            return redirect('apl_euphoria:factura_lista')

        # Obtener el email del pedido web
        pedido = factura.venta.id_pedido_web
        email_cliente = None

        # PRIORIDAD 1: Email del pedido web (es el más confiable)
        if hasattr(pedido, 'email') and pedido.email:
            email_cliente = pedido.email
        # PRIORIDAD 2: Email en el modelo de cliente del pedido
        elif hasattr(pedido, 'cliente') and pedido.cliente:
            cliente = pedido.cliente
            # Intentar obtener email del User asociado al cliente
            if hasattr(cliente, 'user') and hasattr(cliente.user, 'email') and cliente.user.email:
                email_cliente = cliente.user.email
            # Si no, intentar campo email directo en cliente
            elif hasattr(cliente, 'email') and cliente.email:
                email_cliente = cliente.email

        if not email_cliente:
            messages.error(request, 'No se encontró un email asociado al pedido web. Por favor, verifica los datos del cliente.')
            return redirect('apl_euphoria:factura_lista')

        # Actualizar el email de la factura si es diferente o está vacío
        if not factura.email or factura.email != email_cliente:
            factura.email = email_cliente
            factura.save()
            logger.info(f"Email de factura {factura.numero_factura} actualizado a: {email_cliente}")

        # Enviar la factura por email como reenvío
        enviada = enviar_factura_pedido_web_por_email(factura, request, es_reenvio=True)

        return redirect('apl_euphoria:factura_lista')


# ============================================================================
# VISTAS PARA DESCARGAR Y REENVIAR
# ============================================================================

def descargar_factura_pdf(request, id_factura):
    """
    Descargar factura en PDF - Redirige a la función correspondiente
    """
    factura = get_object_or_404(Factura, id=id_factura)
    venta = factura.venta

    # Determinar qué función de PDF usar según el tipo
    if venta.id_pedido_web:
        # Usar la función para pedidos web
        from apl_euphoria import views as main_views
        return main_views.generar_factura_pedido_web_pdf(request, venta.id_venta)
    else:
        # Usar la función para ventas presenciales
        from apl_euphoria import views as main_views
        return main_views.generar_factura_pdf(request, venta.id_venta)


def factura_preview(request, id_factura):
    """Retorna el HTML de la factura para mostrar en modal (preview)."""
    try:
        factura = get_object_or_404(Factura, id=id_factura)
        html = render_to_string('Facturas/preview_factura.html', {'factura': factura})
        return HttpResponse(html)
    except Exception as e:
        logger.error(f"Error al generar preview factura {id_factura}: {e}")
        return HttpResponse("<div class='p-3'>Error cargando la vista previa de la factura.</div>", status=500)