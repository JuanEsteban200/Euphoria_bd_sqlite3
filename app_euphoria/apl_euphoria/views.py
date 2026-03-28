from django.db.models import Count, Sum
from apl_euphoria.models import *
from apl_euphoria.models import Venta
from carrito.models import PedidoCarrito
from django.contrib.auth.models import User
from django.contrib.auth import logout
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from apl_euphoria.forms import ClienteExtraForm
from django.utils import timezone
from django.db.models.functions import TruncMonth
from datetime import timedelta
from django.http import HttpResponse, JsonResponse
from django.contrib.auth.decorators import login_required
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as ReportLabImage
from reportlab.lib.units import inch
import os
import logging
from django.contrib.auth.forms import PasswordResetForm
from django.views.decorators.http import require_POST
import tempfile
from PIL import Image as PILImage
from django.conf import settings
from django.db.models import Q

logger = logging.getLogger(__name__)


def encontrar_logo():
    """Función auxiliar para encontrar el logo en múltiples ubicaciones"""
    posibles_logos = [
        os.path.join(settings.BASE_DIR, 'static', 'img-pagina', 'logo index.png'),
        os.path.join(settings.BASE_DIR, 'apl_euphoria', 'static', 'img-pagina', 'logo index.png'),
        os.path.join(settings.BASE_DIR, 'apl_euphoria', 'static', 'img', 'logo.png'),
        os.path.join(settings.BASE_DIR, 'static', 'img', 'logo.png'),
        'static/img-pagina/logo index.png',
        'apl_euphoria/static/img-pagina/logo index.png',
        'apl_euphoria/static/img/logo.png',
        'static/img/logo.png',
        os.path.join('apl_euphoria', 'static', 'img-pagina', 'logo index.png'),
        os.path.join('static', 'img-pagina', 'logo index.png'),
    ]
    for path in posibles_logos:
        if os.path.exists(path):
            return path
    return None


# --- DASHBOARD ---
@login_required
def dashboard(request):
    # Inicializar variables legibles; serán calculadas más abajo si existen registros
    estado_pedido_legible = None
    estado_pago_venta_legible = None
    ultimo_pedido = None
    ultima_venta = None

    # Últimos registros
    ultimo_cliente = Cliente.objects.order_by('-id_cliente').first()
    ultimo_producto = Producto.objects.order_by('-id_producto').first()
    ultima_venta = Venta.objects.order_by('-id_venta').first()
    ultimo_pedido = PedidoCarrito.objects.order_by('-id').first()

    # Si existen, derive estados legibles
    if ultimo_pedido:
        try:
            estado_pedido_legible = dict(PedidoCarrito.ESTADO_ENVIO_CHOICES).get(ultimo_pedido.estado_envio,
                                                                                 'No disponible')
        except Exception:
            estado_pedido_legible = 'No disponible'

    if ultima_venta:
        try:
            pagos = ultima_venta.pagos.all()
            if pagos.exists():
                estado_pago_venta_legible = pagos.last().get_estado_display()
            else:
                estado_pago_venta_legible = 'Sin pagos registrados'
        except Exception:
            estado_pago_venta_legible = 'No disponible'

    # Contadores
    total_clientes = Cliente.objects.count()
    total_productos = Producto.objects.count()
    total_ventas = Venta.objects.count()
    total_pedidos = PedidoCarrito.objects.count()

    # Gráfica: Ventas por mes (últimos 6 meses) - MODIFICADO
    hoy = timezone.now().date()
    hace_6m = hoy - timedelta(days=180)
    ventas_por_mes = (
        Venta.objects.filter(fecha__gte=hace_6m)
        .annotate(mes=TruncMonth('fecha'))
        .values('mes')
        .annotate(
            total_ventas=Count('id_venta'),
            total_ganancias=Sum('total')  # Nueva: suma de los totales de ventas
        )
        .order_by('mes')
    )
    meses = [v['mes'].strftime('%b %Y') for v in ventas_por_mes]
    ventas_mes = [v['total_ventas'] for v in ventas_por_mes]
    ganancias_mes = [float(v['total_ganancias'] or 0) for v in ventas_por_mes]  # Nuevo array de ganancias

    # Gráfica: Productos por categoría
    productos_categoria = (
        Producto.objects.values('categoria__nombre')
        .annotate(total=Count('id_producto'))
        .order_by('categoria__nombre')
    )
    categorias = [c['categoria__nombre'] for c in productos_categoria]
    productos_cat = [c['total'] for c in productos_categoria]

    # Gráfica: Ventas por método de pago (últimos 6 meses)
    ventas_metodo = (
        Venta.objects.filter(fecha__gte=hace_6m)
        .values('metodo_pago')
        .annotate(total=Count('id_venta'))
        .order_by('metodo_pago')
    )
    metodos_pago = [v['metodo_pago'] or 'Sin método' for v in ventas_metodo]
    ventas_por_metodo = [v['total'] for v in ventas_metodo]

    # Estado de pago de la última venta
    estado_pago_venta = None
    if ultima_venta:
        pagos = ultima_venta.pagos.all()
        if pagos.exists():
            estado_pago_venta = pagos.last().get_estado_display()
        else:
            estado_pago_venta = 'Sin pagos registrados'

    # Estado de pago del último pedido (se obtiene directamente del modelo PedidoCarrito)
    estado_pago_pedido = None
    if ultimo_pedido:
        estado_pago_pedido = ultimo_pedido.get_estado_pago_display()

    # Productos más vendidos (por cantidad en DetalleVenta)
    productos_mas_vendidos = (
        DetalleVenta.objects.values('producto__nombre')
        .annotate(cantidad=Sum('cantidad'))
        .order_by('-cantidad')[:4]
    )

    context = {
        'total_clientes': total_clientes,
        'total_productos': total_productos,
        'total_ventas': total_ventas,
        'total_pedidos': total_pedidos,
        'ultimo_cliente': ultimo_cliente,
        'ultimo_producto': ultimo_producto,
        'ultima_venta': ultima_venta,
        'ultimo_pedido': ultimo_pedido,
        'meses': meses,
        'ventas_mes': ventas_mes,
        'ganancias_mes': ganancias_mes,  # Nueva variable
        'categorias': categorias,
        'productos_cat': productos_cat,
        'metodos_pago': metodos_pago,
        'ventas_por_metodo': ventas_por_metodo,
        'estado_pago_venta': estado_pago_venta,
        'estado_pago_pedido': estado_pago_pedido,
        'estado_pedido_legible': estado_pedido_legible,
        'estado_pago_venta_legible': estado_pago_venta_legible,
        'productos_mas_vendidos': productos_mas_vendidos,
    }
    return render(request, 'dashboard.html', context)


# --- GENERAR FACTURA PDF ---
@login_required
def generar_factura_pdf(request, venta_id):
    """
    Genera un PDF de factura para una venta específica
    Diseño exacto de la imagen de referencia
    """
    # Obtener la venta
    venta = get_object_or_404(Venta, id_venta=venta_id)

    # Crear buffer para el PDF
    buffer = BytesIO()

    # Configurar el documento con márgenes ajustados
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=50,
        leftMargin=50,
        topMargin=40,
        bottomMargin=40,
        title=f"Factura Euphoria #{venta.id_venta}"
    )

    elements = []
    styles = getSampleStyleSheet()

    # Colores exactos
    color_morado_header = colors.HexColor("#6A3969")
    color_texto = colors.black
    color_borde = colors.HexColor('#CCCCCC')

    # Estilos personalizados
    style_factura_title = ParagraphStyle(
        'FacturaTitle',
        parent=styles['Title'],
        fontSize=20,
        textColor=colors.black,
        spaceAfter=7,
        alignment=1,
        fontName='Helvetica-Bold'
    )

    style_factura_info = ParagraphStyle(
        'FacturaInfo',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.black,
        spaceAfter=2,
        alignment=1,
        fontName='Helvetica'
    )

    style_section_title = ParagraphStyle(
        'SectionTitle',
        parent=styles['Normal'],
        fontSize=11,
        textColor=color_texto,
        spaceAfter=8,
        spaceBefore=10,
        alignment=0,
        fontName='Helvetica-Bold'
    )

    style_normal = ParagraphStyle(
        'NormalStyle',
        parent=styles['Normal'],
        fontSize=10,
        textColor=color_texto,
        spaceAfter=3,
        alignment=0,
        fontName='Helvetica'
    )

    style_total = ParagraphStyle(
        'TotalStyle',
        parent=styles['Normal'],
        fontSize=12,
        textColor=color_texto,
        spaceAfter=12,
        alignment=2,
        fontName='Helvetica-Bold'
    )

    style_notes = ParagraphStyle(
        'NotesStyle',
        parent=styles['Normal'],
        fontSize=9,
        textColor=color_texto,
        spaceAfter=3,
        leading=12,
        alignment=0,
        fontName='Helvetica'
    )

    style_company = ParagraphStyle(
        'CompanyStyle',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor('#8B4789'),
        spaceAfter=2,
        leading=11,
        alignment=2,
        fontName='Helvetica'
    )

    # ===== LOGO - USANDO LA FUNCIÓN AUXILIAR =====
    logo_path = encontrar_logo()

    logo_displayed = False
    if logo_path and os.path.exists(logo_path):
        try:
            img = ReportLabImage(logo_path, width=200, height=65)
            img.hAlign = 'CENTER'
            elements.append(img)
            elements.append(Spacer(1, 8))
            logo_displayed = True
        except Exception as e:
            logger.warning("Error cargando logo %s: %s", logo_path, e)

    if not logo_displayed:
        elements.append(Paragraph("EUPHORIA", style_factura_title))
        elements.append(Spacer(1, 8))
    # ===== FIN DEL LOGO =====

    # Título de factura
    elements.append(Paragraph("FACTURA DE VENTA", style_factura_title))

    # Número de factura y fecha en línea
    fecha_formateada = venta.fecha.strftime('%d/%m/%Y')
    numero_factura = f"V-{str(venta.id_venta).zfill(4)}"
    tipo_venta = "Venta Presencial"

    elements.append(Paragraph(
        f"Número: {numero_factura} | Fecha: {fecha_formateada}",
        style_factura_info
    ))
    elements.append(Paragraph(f"<b>Tipo:</b> {tipo_venta}", style_factura_info))
    elements.append(Spacer(1, 15))

    # LÍNEA DIVISORIA superior

    elements.append(Table([['']], colWidths=[85, 130, 65, 95, 95])

                    )
    elements.append(Spacer(1, 12))

    # DATOS DE LA VENTA
    elements.append(Paragraph("DATOS DE LA VENTA", style_section_title))
    elements.append(Spacer(1, 4))

    fecha_vencimiento = (venta.fecha + timedelta(days=30)).strftime('%d/%m/%Y')
    vendedor_nombre = venta.id_vendedor.nombre_completo if venta.id_vendedor else 'mariana'

    # Formato simple sin tabla interna, solo texto
    venta_info = f"""
Número: {numero_factura}<br/>
Fecha: {fecha_formateada}<br/>
Vendedor: {vendedor_nombre}
    """

    venta_info_derecha = f"""
Forma de pago: {venta.get_metodo_pago_display() if venta.metodo_pago else 'Transferencia'}<br/>
Tipo de venta: Presencial<br/>
Vencimiento: {fecha_vencimiento}
    """

    venta_data = [[
        Paragraph(venta_info.strip(), style_normal),
        Paragraph(venta_info_derecha.strip(), style_normal)
    ]]

    venta_table = Table(venta_data, colWidths=[250, 250])
    venta_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))

    elements.append(venta_table)
    elements.append(Spacer(1, 15))

    # DATOS DEL CLIENTE
    elements.append(Paragraph("DATOS DEL CLIENTE", style_section_title))
    elements.append(Spacer(1, 4))

    cliente_nombre = venta.id_cliente.nombre_completo if venta.id_cliente else "jose gomez"
    # El modelo Cliente no tiene necesariamente un campo 'email'.
    # Obtener el email desde la relación con User si está disponible.
    cliente_email = "jose@jhjsad"
    if venta.id_cliente and hasattr(venta.id_cliente, 'user') and venta.id_cliente.user:
        cliente_email = getattr(venta.id_cliente.user, 'email', cliente_email) or cliente_email

    if venta.id_cliente and hasattr(venta.id_cliente, 'numero_telefono') and venta.id_cliente.numero_telefono:
        cliente_telefono = venta.id_cliente.numero_telefono
    else:
        cliente_telefono = "No registrado"

    cliente_info = f"""
Nombre: {cliente_nombre}<br/>
Email: {cliente_email}<br/>
Teléfono: {cliente_telefono}
    """

    elements.append(Paragraph(cliente_info.strip(), style_normal))
    elements.append(Spacer(1, 15))

    # TABLA DE PRODUCTOS
    productos_data = [['PRODUCTO', 'DESCRIPCIÓN', 'CANTIDAD', 'PRECIO UNITARIO', 'SUBTOTAL']]

    detalles = DetalleVenta.objects.filter(venta=venta)

    for detalle in detalles:
        precio_formateado = f"{detalle.precio_unitario:.2f}"
        subtotal_formateado = f"{detalle.subtotal:.2f}"

        productos_data.append([
            detalle.producto.nombre,
            'Producto de belleza\nnatural',
            str(detalle.cantidad),
            precio_formateado,
            subtotal_formateado
        ])

    productos_table = Table(productos_data, colWidths=[85, 130, 65, 95, 95])
    productos_table.setStyle(TableStyle([
        # Header morado
        ('BACKGROUND', (0, 0), (-1, 0), color_morado_header),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),

        # Contenido
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('TEXTCOLOR', (0, 1), (-1, -1), color_texto),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 9),

        # Alineaciones
        ('ALIGN', (0, 1), (1, -1), 'LEFT'),
        ('ALIGN', (2, 1), (2, -1), 'CENTER'),
        ('ALIGN', (3, 1), (-1, -1), 'RIGHT'),

        # Bordes
        ('GRID', (0, 0), (-1, -1), 0.5, color_borde),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),

        # Padding
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('TOPPADDING', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
    ]))

    elements.append(productos_table)
    elements.append(Spacer(1, 15))

    # TOTAL con línea superior
    total_formateado = f"${venta.total:,.2f}"

    total_table_data = [
        ['', ''],
        ['Total:', total_formateado]
    ]

    total_table = Table(total_table_data, colWidths=[400, 100])
    total_table.setStyle(TableStyle([
        ('LINEABOVE', (1, 1), (1, 1), 1, color_borde),
        ('ALIGN', (0, 1), (0, 1), 'RIGHT'),
        ('ALIGN', (1, 1), (1, 1), 'RIGHT'),
        ('FONTNAME', (0, 1), (1, 1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 1), (1, 1), 12),
        ('TOPPADDING', (0, 1), (1, 1), 8),
        ('BOTTOMPADDING', (0, 1), (1, 1), 0),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),  # era 8
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),  # era 8
    ]))

    elements.append(total_table)
    elements.append(Spacer(1, 25))

    # NOTAS Y EMPRESA
    notas_text = """
<b>Notas:</b><br/><br/>
• Todos nuestros productos son 100% naturales y cruelty-free.<br/>
• Plazo de devolución: 30 días desde la fecha de compra.<br/>
• Gracias por confiar en Euphoria.<br/>
• <i>Vuelve pronto</i>
    """

    company_text = """
<b>EUPHORIA</b><br/>
Cl. 11 #13-01<br/>
Sogamoso-Boyacá<br/>
Tel: +57 320 4890878<br/>
IG: @euphoria.tienda_belleza<br/>
Tik Tok: @euphoria
    """

    footer_data = [[
        Paragraph(notas_text.strip(), style_notes),
        Paragraph(company_text.strip(), style_company)
    ]]

    footer_table = Table(footer_data, colWidths=[280, 220])
    footer_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ALIGN', (0, 0), (0, 0), 'LEFT'),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))

    elements.append(footer_table)

    # Borde del documento
    def _draw_page_border(canvas, doc):
        canvas.saveState()
        width, height = letter
        left = 30
        right = width - 30
        top = height - 30
        bottom = 30
        canvas.setStrokeColor(colors.HexColor('#ffe9e3'))
        canvas.setLineWidth(1.5)
        canvas.rect(left, bottom, right - left, top - bottom, stroke=1, fill=0)
        canvas.restoreState()

    doc.build(elements, onFirstPage=_draw_page_border, onLaterPages=_draw_page_border)

    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="factura_euphoria_{venta.id_venta}.pdf"'

    return response


def index(request):
    """
    Vista principal del ecommerce.
    - Pública para cualquier visitante.
    - Si el usuario está logeado, se asegura de vincular/crear el Cliente.
    """
    context = {
        'form': None,
        'cliente': None,
    }

    cliente = None

    if request.user.is_authenticated:
        # 🔒 VALIDACIÓN CRÍTICA: Verificar el rol antes de crear cliente
        from customlogin.models import UserRole

        try:
            user_role = UserRole.objects.get(user=request.user)

            # Si el usuario es ADMIN o VENDEDOR, NO crear perfil de cliente
            if user_role.role in ['ADMIN', 'VENDEDOR']:
                from django.db.models import Sum, FloatField
                from django.db.models.functions import Coalesce
                productos = Producto.objects.filter(estado='A').order_by('-id_producto')[:8]
                productos_mas_vendidos = (
                    Producto.objects.filter(estado='A')
                    .annotate(total_vendido=Coalesce(Sum('detalles__cantidad'), 0, output_field=FloatField()))
                    .filter(total_vendido__gt=0)
                    .order_by('-total_vendido')[:8]
                )
                context.update({
                    'productos': productos,
                    'productos_destacados': productos,
                    'productos_mas_vendidos': productos_mas_vendidos,
                })
                return render(request, 'Pagina_Ventas/Pagina-Ventas.html', context)
        except UserRole.DoesNotExist:
            pass

        # Buscar cliente vinculado directamente por relación user
        cliente = Cliente.objects.filter(user=request.user).first()

        # Si no existe, intentar buscar por el email del User en la relación
        if not cliente and getattr(request.user, 'email', None):
            cliente = Cliente.objects.filter(user__email=request.user.email).first()

        if cliente:
            # Asegurar la relación con el User y sincronizar nombre
            cliente.user = request.user
            cliente.nombre_completo = request.user.get_full_name() or request.user.username
            # No tocar atributos que no existen en el modelo Cliente (como email o username)
            cliente.save()
        else:
            # Crear uno nuevo solo con los campos que sí existen en Cliente
            cliente = Cliente.objects.create(
                user=request.user,
                nombre_completo=request.user.get_full_name() or request.user.username,
                Tipo_documento='',
                numero_documento=f"TEMP-{request.user.id}",
                numero_telefono='',
            )

        # Actualizar nombre completo si cambió en el User
        nuevo_nombre = request.user.get_full_name() or request.user.username
        if cliente.nombre_completo != nuevo_nombre:
            cliente.nombre_completo = nuevo_nombre
            cliente.save()

        # Procesar formulario solo si está logeado
        if request.method == 'POST':
            form = ClienteExtraForm(request.POST, instance=cliente)
            if form.is_valid():
                form.save()
                messages.success(request, "¡Datos actualizados correctamente!")
                return redirect('index')
            else:
                messages.error(request, "Por favor corrige los errores en el formulario.")
        else:
            form = ClienteExtraForm(instance=cliente)

        context.update({
            'form': form,
            'cliente': cliente,
        })

    productos = Producto.objects.all()
    context['productos'] = productos
    return render(request, 'Pagina_Ventas/Pagina-Ventas.html', context)


@login_required
def gestion(request):
    return render(request, 'pagina_ventas/home.html')




def ubicacion(request):
    return render(request, 'Pagina_ventas/templates/Secciones/ubicacion.html')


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
            'nombre_completo': request.user.get_full_name() or request.user.username,
            'Tipo_documento': '',
            'numero_documento': f"TEMP-{request.user.id}",
            'numero_telefono': '',
        }
    )

    if request.method == 'POST':
        form = ClienteExtraForm(request.POST, instance=cliente)
        if form.is_valid():
            cliente_actualizado = form.save()

            # Sincronizar con User solo si el modelo Cliente tiene 'email'
            if hasattr(cliente_actualizado,
                       'email') and cliente_actualizado.email and cliente_actualizado.email != getattr(request.user,
                                                                                                       'email', None):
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


def logout_view(request):
    """Cerrar la sesión del usuario y redirigir al index sin requerir login.

    Esta vista puede vincularse a un enlace GET para permitir un cierre de
    sesión simple desde la interfaz pública.
    """
    # usa la función logout importada al inicio del archivo
    try:
        logout(request)
    except Exception:
        # No queremos que un error al cerrar sesión impida la redirección
        pass
    messages.info(request, "Has cerrado sesión.")
    # Redirigir al index de la app (usar namespace si la app está incluida así)
    return redirect('apl_euphoria:index')


# Vista auxiliar para debugging
def debug_cliente(request):
    """Vista para debug - eliminar en producción"""
    if request.user.is_authenticated:
        try:
            cliente = Cliente.objects.get(user=request.user)
            debug_info = {
                'user_email': request.user.email,
                'user_username': request.user.username,
                'cliente_email': getattr(cliente.user, 'email', None) if getattr(cliente, 'user', None) else None,
                'cliente_username': cliente.user.username if getattr(cliente, 'user', None) else None,
                'cliente_nombre': cliente.nombre_completo,
            }
        except Cliente.DoesNotExist:
            debug_info = {'error': 'Cliente no existe'}

        return HttpResponse(f"<pre>{debug_info}</pre>")

    return HttpResponse("Usuario no autenticado")


def obtener_producto_detalle(request, producto_id):
    """Vista AJAX para obtener detalles de un producto"""
    try:
        producto = get_object_or_404(Producto, id_producto=producto_id)

        data = {
            'success': True,
            'id': producto.id_producto,
            'nombre': producto.nombre,
            'precio': str(producto.precio),
            'cantidades': producto.cantidades,
            'categoria': producto.categoria.nombre if producto.categoria else 'Sin categoría',
            'marca': producto.marca.nombre if producto.marca else 'Sin marca',
            'descripcion': producto.descripcion_breve or 'Sin descripción disponible',
            'imagen_url': producto.imagen.url if producto.imagen else None,
        }
        return JsonResponse(data)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': 'Error al obtener el producto'
        })


def _mask_email_simple(email):
    """Función auxiliar para enmascarar el email y guardarlo en sesión.
    Muestra los 2 primeros caracteres del usuario y enmascara el resto,
    enmascara el nombre del dominio manteniendo la extensión.
    """
    try:
        if not email:
            return ''
        email = str(email).strip()
        if '@' not in email:
            return email
        user, domain = email.split('@', 1)
        user = user.strip()
        domain = domain.strip()

        # Usuario: mostrar los primeros 2 caracteres
        if len(user) <= 2:
            if len(user) == 1:
                masked_user = user[0]
            else:
                masked_user = user[:2]
        else:
            masked_user = user[:2] + '*' * (len(user) - 2)

        # Dominio: enmascarar el nombre antes del primer punto
        if '.' in domain:
            domain_name, domain_rest = domain.split('.', 1)
            if len(domain_name) <= 1:
                masked_domain = '*' + '.' + domain_rest
            else:
                masked_domain = domain_name[0] + '*' * (len(domain_name) - 1) + '.' + domain_rest
        else:
            if len(domain) <= 1:
                masked_domain = '*'
            else:
                masked_domain = domain[0] + '*' * (len(domain) - 1)

        return f"{masked_user}@{masked_domain}"
    except Exception:
        return email


@require_POST
def save_password_reset_email(request):
    """Guarda en la sesión el email (o username) enviado desde el formulario de restablecimiento.
    Además, guarda una versión enmascarada bajo 'password_reset_email_masked' para asegurar
    que la plantilla pueda mostrarla incluso si por alguna razón el filtro no se aplica.
    """
    email = request.POST.get('email') or request.POST.get('login') or ''
    if not email:
        return JsonResponse({'status': 'error', 'message': 'No se proporcionó email'}, status=400)
    request.session['password_reset_email'] = email
    request.session['password_reset_email_masked'] = _mask_email_simple(email)
    return JsonResponse({'status': 'ok'})


@require_POST
def check_reset_email(request):
    """
    Valida si existe un usuario con el email o username proporcionado.
    Devuelve JSON: { "found": bool, "masked_email": "te**@d**.com" }
    """
    email_or_login = (request.POST.get('email') or request.POST.get('login') or '').strip()

    if not email_or_login:
        return JsonResponse({'found': False, 'masked_email': ''})

    found = False
    masked = ''

    # Buscar por email o username
    if '@' in email_or_login:
        # Es un email
        user = User.objects.filter(email__iexact=email_or_login).first()
    else:
        # Es un username
        user = User.objects.filter(username__iexact=email_or_login).first()

    if user:
        found = True
        # Obtener el email real para enmascarar
        real_email = user.email if user.email else email_or_login
        masked = _mask_email_simple(real_email)

    return JsonResponse({'found': found, 'masked_email': masked})


def clear_password_reset_email(request):
    """Limpia las claves de email de restablecimiento en la sesión."""
    request.session.pop('password_reset_email', None)
    request.session.pop('password_reset_email_masked', None)
    return JsonResponse({'status': 'ok'})


# Vista de debugging para inspeccionar la sesión (temporal)
def debug_reset_email(request):
    """Devuelve el valor actual de la clave en sesión (raw y masked). Útil para depurar."""
    raw = request.session.get('password_reset_email')
    masked = request.session.get('password_reset_email_masked')
    return HttpResponse(f"raw={raw!r} masked={masked!r}")


def generar_factura_pedido_web_pdf(request, venta_id):
    """
    Factura PDF para pedidos web → 100% igual al diseño original pero con datos de PEDIDO
    """
    venta = get_object_or_404(Venta, id_venta=venta_id)
    pedido_web = venta.id_pedido_web
    if not pedido_web:
        return HttpResponse("Error: esta venta no proviene de un pedido web", status=400)

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=50, leftMargin=50, topMargin=40, bottomMargin=40)
    elements = []
    styles = getSampleStyleSheet()

    color_morado_header = colors.HexColor("#6A3969")
    color_borde = colors.HexColor('#CCCCCC')

    style_factura_title = ParagraphStyle('FacturaTitle', parent=styles['Title'], fontSize=20, textColor=colors.black,
                                         spaceAfter=7, alignment=1, fontName='Helvetica-Bold')
    style_factura_info = ParagraphStyle('FacturaInfo', parent=styles['Normal'], fontSize=10, textColor=colors.black,
                                        spaceAfter=2, alignment=1)
    style_section_title = ParagraphStyle('SectionTitle', parent=styles['Normal'], fontSize=11, textColor=colors.black,
                                         spaceAfter=8, spaceBefore=10, fontName='Helvetica-Bold')
    style_normal = ParagraphStyle('NormalStyle', parent=styles['Normal'], fontSize=10, textColor=colors.black,
                                  spaceAfter=3)
    style_total = ParagraphStyle('TotalStyle', parent=styles['Normal'], fontSize=12, textColor=colors.black,
                                 spaceAfter=12, alignment=2, fontName='Helvetica-Bold')
    style_notes = ParagraphStyle('NotesStyle', parent=styles['Normal'], fontSize=9, leading=12)
    style_company = ParagraphStyle('CompanyStyle', parent=styles['Normal'], fontSize=9,
                                   textColor=colors.HexColor('#8B4789'), alignment=2)

    # ===== LOGO - USANDO LA FUNCIÓN AUXILIAR =====
    logo_path = encontrar_logo()

    logo_displayed = False
    if logo_path and os.path.exists(logo_path):
        try:
            img = ReportLabImage(logo_path, width=200, height=65)
            img.hAlign = 'CENTER'
            elements.append(img)
            elements.append(Spacer(1, 8))
            logo_displayed = True
        except Exception as e:
            print(f"Error cargando logo {logo_path}: {e}")
            # Si hay error con el logo, continuar sin él
            pass

    if not logo_displayed:
        elements.append(Paragraph("EUPHORIA", style_factura_title))
        elements.append(Spacer(1, 8))
    # ===== FIN DEL LOGO =====

    # TÍTULO
    elements.append(Paragraph("FACTURA DE PEDIDO", style_factura_title))
    numero_factura = f"F-{str(venta.id_venta).zfill(6)}"
    fecha_formateada = venta.fecha.strftime('%d/%m/%Y')
    elements.append(Paragraph(f"Número: {numero_factura} | Fecha: {fecha_formateada}", style_factura_info))
    elements.append(Paragraph("<b>Tipo:</b> Pedido por Página Web", style_factura_info))
    elements.append(Spacer(1, 15))

    # LÍNEA DIVISORIA
    elements.append(Table([['']], colWidths=[500], style=[('LINEABOVE', (0, 0), (0, 0), 1, color_borde)]))
    elements.append(Spacer(1, 12))

    # DATOS DEL PEDIDO
    elements.append(Paragraph("DATOS DEL PEDIDO", style_section_title))
    elements.append(Spacer(1, 4))

    pedido_info = f"""
Número Pedido: {pedido_web.numero_pedido}<br/>
Fecha Pedido: {pedido_web.fecha_creacion.strftime('%d/%m/%Y %H:%M')}<br/>
Vendedor: EUPHORIA - Venta Online
    """
    pedido_info_derecha = f"""
Método de pago: {pedido_web.get_metodo_pago_display()}<br/>
Empresa de envío: {pedido_web.empresa_envio or '—'}<br/>
Número de guía: {pedido_web.numero_guia or 'Pendiente'}
    """

    table_data = [[Paragraph(pedido_info.strip(), style_normal), Paragraph(pedido_info_derecha.strip(), style_normal)]]
    table = Table(table_data, colWidths=[250, 250])
    table.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP')]))
    elements.append(table)
    elements.append(Spacer(1, 15))

    # DATOS DEL CLIENTE
    elements.append(Paragraph("DATOS DEL CLIENTE", style_section_title))
    elements.append(Spacer(1, 4))

    cliente_info = f"""
Nombre: {pedido_web.cliente.nombre_completo}<br/>
Email: {pedido_web.email}<br/>
Teléfono: {pedido_web.telefono}
    """
    elements.append(Paragraph(cliente_info.strip(), style_normal))
    elements.append(Spacer(1, 15))

    # PRODUCTOS
    productos_data = [['PRODUCTO', 'DESCRIPCIÓN', 'CANTIDAD']]
    for d in pedido_web.detalles.all():
        productos_data.append([
            d.producto.nombre,
            'Producto de belleza natural',
            str(d.cantidad),
            f"{d.precio_unitario:.2f}",
            f"{d.subtotal:.2f}"
        ])

    productos_table = Table(productos_data, colWidths=[85, 130, 65, 95, 95])
    productos_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), color_morado_header),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, color_borde),
        ('ALIGN', (2, 1), (-1, -1), 'RIGHT'),
    ]))
    elements.append(productos_table)
    elements.append(Spacer(1, 15))

    # TOTAL
    total_table = Table([['', ''], ['Total:', f"${venta.total:,.2f}"]], colWidths=[400, 100])
    total_table.setStyle(TableStyle([
        ('LINEABOVE', (1, 1), (1, 1), 1, color_borde),
        ('ALIGN', (1, 1), (1, 1), 'RIGHT'),
        ('FONTNAME', (0, 1), (1, 1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 1), (1, 1), 12),
    ]))
    elements.append(total_table)
    elements.append(Spacer(1, 25))

    # NOTAS Y EMPRESA
    notas = "<b>Notas:</b><br/>• Todos nuestros productos son 100% naturales y cruelty-free.<br/>• Plazo de devolución: 30 días.<br/>• Gracias por tu compra en línea"
    empresa = "<b>EUPHORIA</b><br/>Cl. 11 #13-01<br/>Sogamoso-Boyacá<br/>Tel: +57 320 4890878<br/>IG: @euphoria.tienda_belleza"

    footer = Table([[Paragraph(notas, style_notes), Paragraph(empresa, style_company)]], colWidths=[280, 220])
    footer.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('ALIGN', (1, 0), (1, 0), 'RIGHT')]))
    elements.append(footer)

    # BORDE ROSA DELGADO (solo 2px)
    def _draw_border(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor('#ffe9e3'))
        canvas.setLineWidth(2)  # ← delgado como debe ser
        canvas.rect(30, 30, 522, 728, stroke=1, fill=0)
        canvas.restoreState()

    doc.build(elements, onFirstPage=_draw_border, onLaterPages=_draw_border)

    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="factura_pedido_{numero_factura}.pdf"'
    return response


# ========= FACTURA PDF PARA PEDIDOS (igual que ventas pero para PedidoCarrito) =========
def generar_factura_pedido_pdf(request, pedido_id):
    from apl_euphoria.models import PedidoCarrito as Pedido  # Cambia si tu modelo tiene otro nombre

    pedido = get_object_or_404(Pedido, id_pedido=pedido_id)

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=50, leftMargin=50, topMargin=40, bottomMargin=40)
    elements = []
    styles = getSampleStyleSheet()

    color_morado = colors.HexColor("#6A3969")

    # ===== LOGO - USANDO LA FUNCIÓN AUXILIAR =====
    logo_path = encontrar_logo()

    logo_found = False
    if logo_path and os.path.exists(logo_path):
        try:
            img = ReportLabImage(logo_path, width=200, height=65)
            img.hAlign = 'CENTER'
            elements.append(img)
            elements.append(Spacer(1, 10))
            logo_found = True
        except Exception as e:
            print(f"Error cargando logo {logo_path}: {e}")
            pass

    if not logo_found:
        elements.append(Paragraph("EUPHORIA", ParagraphStyle('Title', fontSize=28, alignment=1,
                                                             textColor=colors.HexColor("#8148c0"))))
    # ===== FIN DEL LOGO =====

    elements.append(Paragraph("FACTURA DE PEDIDO", ParagraphStyle('Title', fontSize=20, alignment=1, spaceAfter=20)))
    elements.append(Paragraph(f"PED-{str(pedido.id_pedido).zfill(6)} | {pedido.fecha_creacion.strftime('%d/%m/%Y')}",
                              styles['Normal']))

    # Cliente
    elements.append(Paragraph(f"<b>Cliente:</b> {pedido.nombre_completo}", styles['Normal']))
    elements.append(Paragraph(f"< گسترb>Email:</b> {pedido.email} | <b>Tel:</b> {pedido.telefono}", styles['Normal']))
    elements.append(
        Paragraph(f"<b>Dirección:</b> {pedido.direccion}, {pedido.ciudad} - {pedido.departamento}", styles['Normal']))
    elements.append(Spacer(1, 15))

    # Tabla de productos
    data = [['PRODUCTO', 'CANT.', 'PRECIO', 'SUBTOTAL']]
    for d in pedido.detalles.all():
        data.append([
            d.producto.nombre,
            str(d.cantidad),
            f"${d.precio_unitario:,.0f}",
            f"${d.subtotal:,.0f}"
        ])
    data.append(['', '', 'TOTAL:', f"${pedido.total:,.0f} COP"])

    table = Table(data, colWidths=[280, 60, 80, 80])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), color_morado),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor("#f0e6ff")),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('ALIGN', (2, -1), (-1, -1), 'RIGHT'),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 30))
    elements.append(Paragraph("Gracias por tu compra en EUPHORIA", ParagraphStyle('Normal', alignment=1, fontSize=12)))

    doc.build(elements)
    buffer.seek(0)

    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="factura_pedido_{pedido.id_pedido}.pdf"'
    return response


# En tu archivo principal de views (apl_euphoria/views/__init__.py)
# MODIFICA esta función:

def generar_factura_pedido_web_pdf_bytes(venta_id):
    """
    Devuelve los bytes del PDF para facturas de pedidos web
    ✅ VERSIÓN CORREGIDA - Datos completos en la tabla
    """
    from django.shortcuts import get_object_or_404
    from apl_euphoria.models import Venta
    from io import BytesIO
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as ReportLabImage
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    import os
    import logging

    # ✅ Inicializar logger
    logger = logging.getLogger(__name__)

    # ✅ CRÍTICO: Cargar la venta con todas sus relaciones
    venta = get_object_or_404(
        Venta.objects.select_related('id_pedido_web', 'id_pedido_web__cliente'),
        id_venta=venta_id
    )
    pedido_web = venta.id_pedido_web

    if not pedido_web:
        print(f"❌ No hay pedido web asociado a venta {venta_id}")
        logger.error(f"❌ No hay pedido web asociado a venta {venta_id}")
        return None

    print(f"🔍 Generando PDF para venta {venta_id}, pedido {pedido_web.numero_pedido}")

    # ✅ CRÍTICO: Re-cargar el pedido FRESCO desde la base de datos con prefetch_related
    # Esto fuerza una nueva consulta para asegurar que los detalles estén actualizados
    from carrito.models import PedidoCarrito, DetallePedidoCarrito
    pedido_web_id = pedido_web.id

    # Primero verificar si hay detalles con consulta directa
    total_detalles_db = DetallePedidoCarrito.objects.filter(pedido_id=pedido_web_id).count()
    print(f"🔍 Verificación: Detalles en DB para pedido {pedido_web.numero_pedido}: {total_detalles_db}")
    logger.info(f"🔍 Verificación: Detalles en DB para pedido {pedido_web.numero_pedido}: {total_detalles_db}")

    # Cargar el pedido con sus detalles
    pedido_web = PedidoCarrito.objects.prefetch_related(
        'detalles',
        'detalles__producto',
        'detalles__producto__categoria',
        'detalles__producto__marca'
    ).get(id=pedido_web_id)

    print(f"📦 Detalles del pedido {pedido_web.numero_pedido}: {pedido_web.detalles.count()}")

    # ✅ VERIFICACIÓN ADICIONAL: Si no hay detalles, intentar consulta directa
    if not pedido_web.detalles.exists():
        from carrito.models import DetallePedidoCarrito
        detalles_directos = DetallePedidoCarrito.objects.filter(pedido_id=pedido_web_id).count()
        print(f"⚠️ Consulta directa a DetallePedidoCarrito: {detalles_directos} detalles")
        if detalles_directos > 0:
            print(f"❌ ERROR CRÍTICO: Los detalles existen ({detalles_directos}) pero no se cargan con prefetch_related")

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=50, leftMargin=50, topMargin=40, bottomMargin=40)
    elements = []
    styles = getSampleStyleSheet()

    color_morado_header = colors.HexColor("#6A3969")
    color_borde = colors.HexColor('#CCCCCC')

    # Estilos personalizados
    style_factura_title = ParagraphStyle('FacturaTitle', parent=styles['Title'], fontSize=20, textColor=colors.black,
                                         spaceAfter=7, alignment=1, fontName='Helvetica-Bold')
    style_factura_info = ParagraphStyle('FacturaInfo', parent=styles['Normal'], fontSize=10, textColor=colors.black,
                                        spaceAfter=2, alignment=1, fontName='Helvetica')
    style_section_title = ParagraphStyle('SectionTitle', parent=styles['Normal'], fontSize=11, textColor=colors.black,
                                         spaceAfter=8, spaceBefore=10, fontName='Helvetica-Bold')
    style_normal = ParagraphStyle('NormalStyle', parent=styles['Normal'], fontSize=10, textColor=colors.black,
                                  spaceAfter=3, fontName='Helvetica')
    style_notes = ParagraphStyle('NotesStyle', parent=styles['Normal'], fontSize=9, leading=12, fontName='Helvetica')
    style_company = ParagraphStyle('CompanyStyle', parent=styles['Normal'], fontSize=9,
                                   textColor=colors.HexColor('#8B4789'), alignment=2, fontName='Helvetica')

    # LOGO
    logo_path = encontrar_logo()
    logo_displayed = False
    if logo_path and os.path.exists(logo_path):
        try:
            img = ReportLabImage(logo_path, width=200, height=65)
            img.hAlign = 'CENTER'
            elements.append(img)
            elements.append(Spacer(1, 8))
            logo_displayed = True
        except Exception as e:
            print(f"⚠️ Error cargando logo: {e}")

    if not logo_displayed:
        elements.append(Paragraph("EUPHORIA", style_factura_title))
        elements.append(Spacer(1, 8))

    # TÍTULO
    elements.append(Paragraph("FACTURA DE PEDIDO", style_factura_title))
    numero_factura = f"F-{str(venta.id_venta).zfill(6)}"
    fecha_formateada = venta.fecha.strftime('%d/%m/%Y')
    elements.append(Paragraph(f"Número: {numero_factura} | Fecha: {fecha_formateada}", style_factura_info))
    elements.append(Paragraph("<b>Tipo:</b> Pedido por Página Web", style_factura_info))
    elements.append(Spacer(1, 15))

    # LÍNEA DIVISORIA
    elements.append(Table([['']], colWidths=[500], style=[('LINEABOVE', (0, 0), (0, 0), 1, color_borde)]))
    elements.append(Spacer(1, 12))

    # DATOS DEL PEDIDO
    elements.append(Paragraph("DATOS DEL PEDIDO", style_section_title))
    elements.append(Spacer(1, 4))

    pedido_info = f"""
Número Pedido: {pedido_web.numero_pedido}<br/>
Fecha Pedido: {pedido_web.fecha_creacion.strftime('%d/%m/%Y %H:%M')}<br/>
Vendedor: EUPHORIA - Venta Online
    """
    pedido_info_derecha = f"""
Método de pago: {pedido_web.get_metodo_pago_display()}<br/>
Empresa de envío: {pedido_web.empresa_envio or '—'}<br/>
Número de guía: {pedido_web.numero_guia or 'Pendiente'}
    """

    table_data = [[Paragraph(pedido_info.strip(), style_normal), Paragraph(pedido_info_derecha.strip(), style_normal)]]
    table = Table(table_data, colWidths=[250, 250])
    table.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP')]))
    elements.append(table)
    elements.append(Spacer(1, 15))

    # DATOS DEL CLIENTE
    elements.append(Paragraph("DATOS DEL CLIENTE", style_section_title))
    elements.append(Spacer(1, 4))

    cliente_info = f"""
Nombre: {pedido_web.cliente.nombre_completo}<br/>
Email: {pedido_web.email}<br/>
Teléfono: {pedido_web.telefono}
    """
    elements.append(Paragraph(cliente_info.strip(), style_normal))
    elements.append(Spacer(1, 15))

    # ✅ PRODUCTOS - SOLUCIÓN DEFINITIVA
    productos_data = [['PRODUCTO', 'DESCRIPCIÓN', 'CANTIDAD', 'PRECIO UNITARIO', 'SUBTOTAL']]

    # ✅ CRÍTICO: Obtener detalles - INTENTAR CON RELACIÓN PRIMERO
    detalles = pedido_web.detalles.select_related('producto').all()
    print(f"📦 Total detalles encontrados para pedido {pedido_web.numero_pedido}: {detalles.count()}")
    logger.info(f"📦 Total detalles con relación: {detalles.count()}")

    # ✅ RESPALDO: Si no hay detalles, usar consulta directa
    if not detalles.exists():
        print(f"⚠️ NO HAY DETALLES con relación, intentando consulta directa...")
        logger.warning(f"⚠️ NO HAY DETALLES con relación para pedido {pedido_web.numero_pedido}")
        detalles = DetallePedidoCarrito.objects.filter(
            pedido_id=pedido_web_id
        ).select_related('producto').all()
        print(f"📦 Detalles con consulta directa: {detalles.count()}")
        logger.info(f"📦 Detalles con consulta directa: {detalles.count()}")

    # ✅ DEBUG: Mostrar todos los detalles
    for d in detalles:
        print(
            f"   - Detalle ID: {d.id}, Producto: {d.producto.nombre if d.producto else 'SIN PRODUCTO'}, Cantidad: {d.cantidad}")

    if not detalles.exists():
        print(f"⚠️ NO HAY DETALLES para pedido {pedido_web.numero_pedido}")
        logger.error(f"⚠️ Pedido {pedido_web.numero_pedido} NO TIENE DETALLES - PDF vacío")
        productos_data.append([
            'Sin productos',
            'Error al cargar',
            '0',
            '$0.00',
            '$0.00'
        ])
    else:
        for detalle in detalles:
            try:
                nombre = detalle.producto.nombre if detalle.producto else 'Producto no disponible'
                cantidad = int(detalle.cantidad)
                precio_unit = float(detalle.precio_unitario)
                subtotal = float(detalle.subtotal)

                print(f"  ✅ {nombre} | Cant: {cantidad} | Precio: ${precio_unit:,.2f} | Sub: ${subtotal:,.2f}")

                productos_data.append([Paragraph(nombre, style_normal),
                                       Paragraph('Producto de belleza\nnatural', style_normal),
                                       Paragraph(str(cantidad), style_normal),
                                       Paragraph(f"${precio_unit:,.2f}", style_normal),
                                       Paragraph(f"${subtotal:,.2f}", style_normal)
                                       ])
            except Exception as e:
                print(f"  ❌ Error procesando detalle: {e}")
                import traceback
                traceback.print_exc()

    print(f"📊 Total filas en productos_data: {len(productos_data)}")

    # Crear tabla de productos
    productos_table = Table(productos_data, colWidths=[85, 130, 65, 95, 95])
    productos_table.setStyle(TableStyle([
        # Header
        ('BACKGROUND', (0, 0), (-1, 0), color_morado_header),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),

        # Contenido
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 9),

        # Alineaciones
        ('ALIGN', (0, 1), (1, -1), 'LEFT'),
        ('ALIGN', (2, 1), (2, -1), 'CENTER'),
        ('ALIGN', (3, 1), (-1, -1), 'RIGHT'),

        # Bordes
        ('GRID', (0, 0), (-1, -1), 0.5, color_borde),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('TOPPADDING', (0, 1), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
    ]))

    elements.append(productos_table)
    elements.append(Spacer(1, 15))

    # TOTAL
    total_table = Table([['', ''], ['Total:', f"${venta.total:,.2f}"]], colWidths=[400, 100])
    total_table.setStyle(TableStyle([
        ('LINEABOVE', (1, 1), (1, 1), 1, color_borde),
        ('ALIGN', (0, 1), (0, 1), 'RIGHT'),
        ('ALIGN', (1, 1), (1, 1), 'RIGHT'),
        ('FONTNAME', (0, 1), (1, 1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 1), (1, 1), 12),
        ('TOPPADDING', (0, 1), (1, 1), 8),
    ]))
    elements.append(total_table)
    elements.append(Spacer(1, 25))

    # NOTAS Y EMPRESA
    notas = """<b>Notas:</b><br/>• Todos nuestros productos son 100% naturales y cruelty-free.<br/>• Plazo de devolución: 30 días.<br/>• Gracias por tu compra en línea"""
    empresa = """<b>EUPHORIA</b><br/>Cl. 11 #13-01<br/>Sogamoso-Boyacá<br/>Tel: +57 320 4890878<br/>IG: @euphoria.tienda_belleza"""

    footer = Table([[Paragraph(notas, style_notes), Paragraph(empresa, style_company)]], colWidths=[280, 220])
    footer.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('ALIGN', (1, 0), (1, 0), 'RIGHT')]))
    elements.append(footer)

    # BORDE
    def _draw_border(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor('#ffe9e3'))
        canvas.setLineWidth(2)
        canvas.rect(30, 30, 522, 728, stroke=1, fill=0)
        canvas.restoreState()

    try:
        doc.build(elements, onFirstPage=_draw_border, onLaterPages=_draw_border)
        buffer.seek(0)
        pdf_bytes = buffer.getvalue()
        print(f"✅ PDF generado: {len(pdf_bytes)} bytes")

        # ✅ CRÍTICO: Retornar los bytes correctamente
        return pdf_bytes
    except Exception as e:
        print(f"❌ Error generando PDF: {e}")
        import traceback
        traceback.print_exc()
        return None


def index(request):
    """
    Vista principal del ecommerce.
    - Pública para cualquier visitante.
    - Si el usuario está logeado Y es CLIENTE, se asegura de vincular/crear el Cliente.
    - Si es ADMIN o VENDEDOR, NO se crea perfil de cliente.
    """
    context = {
        'form': None,
        'cliente': None,
    }

    cliente = None

    if request.user.is_authenticated:
        # 🔒 VALIDACIÓN CRÍTICA: Verificar el rol antes de crear cliente
        from customlogin.models import UserRole

        # Verificar si el usuario es ADMIN o VENDEDOR
        es_admin_o_vendedor = False
        try:
            user_role = UserRole.objects.get(user=request.user)
            es_admin_o_vendedor = user_role.role in ['ADMIN', 'VENDEDOR']

            if es_admin_o_vendedor:
                print(f"⚠️ [index] Usuario {request.user.username} es {user_role.role} - NO se crea cliente")
            else:
                print(f"✓ [index] Usuario {request.user.username} es {user_role.role}")
        except UserRole.DoesNotExist:
            print(f"⚠️ [index] Usuario {request.user.username} sin UserRole - asumiendo CLIENTE")

        # Solo buscar/crear cliente si NO es ADMIN ni VENDEDOR
        if not es_admin_o_vendedor:
            # Buscar cliente vinculado directamente por relación user
            cliente = Cliente.objects.filter(user=request.user).first()

            if cliente:
                # Asegurar la relación con el User y sincronizar nombre
                cliente.user = request.user
                cliente.nombre_completo = request.user.get_full_name() or request.user.username
                cliente.save()
            else:
                # Solo crear si el usuario tiene rol CLIENTE o no tiene rol definido
                try:
                    user_role = UserRole.objects.get(user=request.user)
                    if user_role.role == 'CLIENTE':
                        # Crear uno nuevo solo con los campos que sí existen en Cliente
                        cliente = Cliente.objects.create(
                            user=request.user,
                            nombre_completo=request.user.get_full_name() or request.user.username,
                            Tipo_documento='',
                            numero_documento=f"TEMP-{request.user.id}",
                            numero_telefono='',
                        )
                        print(f"✅ [index] Cliente creado para {request.user.username}")
                except UserRole.DoesNotExist:
                    # Si no tiene rol, crear cliente por defecto
                    cliente = Cliente.objects.create(
                        user=request.user,
                        nombre_completo=request.user.get_full_name() or request.user.username,
                        Tipo_documento='',
                        numero_documento=f"TEMP-{request.user.id}",
                        numero_telefono='',
                    )
                    print(f"✅ [index] Cliente creado para {request.user.username} (sin rol)")

        if cliente:
            # Actualizar nombre completo si cambió en el User
            nuevo_nombre = request.user.get_full_name() or request.user.username
            if cliente.nombre_completo != nuevo_nombre:
                cliente.nombre_completo = nuevo_nombre
                cliente.save()

            # Procesar formulario solo si está logeado
            if request.method == 'POST':
                form = ClienteExtraForm(request.POST, instance=cliente)
                if form.is_valid():
                    form.save()
                    messages.success(request, "¡Datos actualizados correctamente!")
                    return redirect('index')
                else:
                    messages.error(request, "Por favor corrige los errores en el formulario.")
            else:
                form = ClienteExtraForm(instance=cliente)

            context.update({
                'form': form,
                'cliente': cliente,
            })

    # Productos destacados: máximo 8 (4 arriba, 4 abajo en grid)
    from django.db.models import Sum, FloatField
    from django.db.models.functions import Coalesce

    productos = Producto.objects.filter(estado='A').order_by('-id_producto')[:8]

    # Productos más vendidos
    productos_mas_vendidos = (
        Producto.objects.filter(estado='A')
        .annotate(
            total_vendido=Coalesce(
                Sum('detalles__cantidad'),
                0,
                output_field=FloatField()
            )
        )
        .filter(total_vendido__gt=0)
        .order_by('-total_vendido')[:8]
    )

    context['productos'] = productos
    context['productos_destacados'] = productos
    context['productos_mas_vendidos'] = productos_mas_vendidos
    return render(request, 'Pagina_Ventas/Pagina-Ventas.html', context)


@login_required
def gestion(request):
    return render(request, 'pagina_ventas/home.html')


from django.shortcuts import render
from django.db.models import Q
from django.http import JsonResponse
from .models import Producto, MarcaCosmetico, CategoriaProducto


from django.core.paginator import Paginator
from django.template.loader import render_to_string

def productos(request):
    qs = Producto.objects.filter(estado='A')

    marca_id     = request.GET.get('marca')
    categoria_id = request.GET.get('categoria')
    orden        = request.GET.get('orden')
    search       = request.GET.get('search', '').strip()

    if search:
        qs = qs.filter(
            Q(nombre__icontains=search) |
            Q(categoria__nombre__icontains=search) |
            Q(marca__nombre__icontains=search)
        )
    if marca_id:
        try:
            qs = qs.filter(marca_id=int(marca_id))
        except (ValueError, TypeError):
            pass
    if categoria_id:
        try:
            qs = qs.filter(categoria_id=int(categoria_id))
        except (ValueError, TypeError):
            pass

    orden_map = {
        'recientes':   '-id_producto',
        'precio_asc':  'precio',
        'precio_desc': '-precio',
        'nombre_asc':  'nombre',
        'nombre_desc': '-nombre',
    }
    qs = qs.order_by(orden_map.get(orden, '-id_producto'))

    # ── Paginación ──
    paginator   = Paginator(qs, 10)
    page_number = request.GET.get('page', 1)
    page_obj    = paginator.get_page(page_number)

    try:
        marcas     = MarcaCosmetico.objects.all().order_by('nombre')
        categorias = CategoriaProducto.objects.all().order_by('nombre')
    except Exception:
        marcas = []
        categorias = []

    context = {
        'productos':              page_obj,
        'page_obj':               page_obj,
        'marcas':                 marcas,
        'categorias':             categorias,
        'marca_seleccionada':     int(marca_id) if (marca_id and marca_id.isdigit()) else None,
        'categoria_seleccionada': int(categoria_id) if (categoria_id and categoria_id.isdigit()) else None,
        'orden_seleccionado':     orden or 'recientes',
        'total_resultados':       paginator.count,
        'search':                 search,
    }

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        html = render_to_string(
            'Pagina_Ventas/productos_lista.html',
            context,
            request=request
        )
        return JsonResponse({
            'success':          True,
            'html':             html,
            'total_resultados': paginator.count,
        })

    return render(request, 'Pagina_Ventas/productos.html', context)

def buscar_productos_autocomplete(request):
    """
    Endpoint JSON para el autocomplete del buscador del header.
    """
    from django.db.models import Q
    from django.http import JsonResponse

    q = request.GET.get('q', '').strip()
    resultados = []

    if len(q) >= 2:
        try:
            productos_qs = Producto.objects.filter(estado='A').filter(
                Q(nombre__icontains=q) |
                Q(categoria__nombre__icontains=q) |
                Q(marca__nombre__icontains=q)
            ).select_related('categoria', 'marca')[:8]  # máximo 8 sugerencias

            for p in productos_qs:
                imagen_url = None
                if p.imagen and p.imagen.name:
                    try:
                        from apl_euphoria.image_utils import generate_image_token
                        from django.urls import reverse
                        token = generate_image_token(p.imagen.name)
                        imagen_url = request.build_absolute_uri(
                            reverse('apl_euphoria:secure_image', kwargs={'token': token})
                        )
                    except Exception:
                        try:
                            imagen_url = request.build_absolute_uri(p.imagen.url)
                        except Exception:
                            imagen_url = None

                resultados.append({
                    'id': p.id_producto,
                    'nombre': p.nombre,
                    'precio': str(p.precio),
                    'categoria': p.categoria.nombre if p.categoria else '',
                    'marca': p.marca.nombre if p.marca else '',
                    'imagen': imagen_url,
                })
        except Exception as e:
            print(f"Error en autocomplete: {e}")
            return JsonResponse({'resultados': [], 'error': str(e)})

    return JsonResponse({'resultados': resultados})


def ubicacion(request):
    return render(request, 'Pagina_ventas/ubicacion.html')


def comentario_view(request):
    return render(request, 'Secciones/comentarios.html')


# Vista auxiliar para debugging
def debug_cliente(request):
    """Vista para debug - eliminar en producción"""
    if request.user.is_authenticated:
        try:
            cliente = Cliente.objects.get(user=request.user)
            debug_info = {
                'user_email': request.user.email,
                'user_username': request.user.username,
                'cliente_email': getattr(cliente.user, 'email', None) if getattr(cliente, 'user', None) else None,
                'cliente_username': cliente.user.username if getattr(cliente, 'user', None) else None,
                'cliente_nombre': cliente.nombre_completo,
            }
        except Cliente.DoesNotExist:
            debug_info = {'error': 'Cliente no existe'}

        return HttpResponse(f"<pre>{debug_info}</pre>")

    return HttpResponse("Usuario no autenticado")


def obtener_producto_detalle(request, producto_id):
    """Vista AJAX para obtener detalles de un producto"""
    try:
        producto = get_object_or_404(Producto, id_producto=producto_id)

        data = {
            'success': True,
            'id': producto.id_producto,
            'nombre': producto.nombre,
            'precio': str(producto.precio),
            'cantidades': producto.cantidades,
            'categoria': producto.categoria.nombre if producto.categoria else 'Sin categoría',
            'marca': producto.marca.nombre if producto.marca else 'Sin marca',
            'descripcion': producto.descripcion_breve or 'Sin descripción disponible',
            'imagen_url': producto.imagen.url if producto.imagen else None,
        }
        return JsonResponse(data)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': 'Error al obtener el producto'
        })


def _mask_email_simple(email):
    """Función auxiliar para enmascarar el email y guardarlo en sesión.
    Muestra los 2 primeros caracteres del usuario y enmascara el resto,
    enmascara el nombre del dominio manteniendo la extensión.
    """
    try:
        if not email:
            return ''
        email = str(email).strip()
        if '@' not in email:
            return email
        user, domain = email.split('@', 1)
        user = user.strip()
        domain = domain.strip()

        # Usuario: mostrar los primeros 2 caracteres
        if len(user) <= 2:
            if len(user) == 1:
                masked_user = user[0]
            else:
                masked_user = user[:2]
        else:
            masked_user = user[:2] + '*' * (len(user) - 2)

        # Dominio: enmascarar el nombre antes del primer punto
        if '.' in domain:
            domain_name, domain_rest = domain.split('.', 1)
            if len(domain_name) <= 1:
                masked_domain = '*' + '.' + domain_rest
            else:
                masked_domain = domain_name[0] + '*' * (len(domain_name) - 1) + '.' + domain_rest
        else:
            if len(domain) <= 1:
                masked_domain = '*'
            else:
                masked_domain = domain[0] + '*' * (len(domain) - 1)

        return f"{masked_user}@{masked_domain}"
    except Exception:
        return email


@require_POST
def save_password_reset_email(request):
    """Guarda en la sesión el email (o username) enviado desde el formulario de restablecimiento.
    Además, guarda una versión enmascarada bajo 'password_reset_email_masked' para asegurar
    que la plantilla pueda mostrarla incluso si por alguna razón el filtro no se aplica.
    """
    email = request.POST.get('email') or request.POST.get('login') or ''
    if not email:
        return JsonResponse({'status': 'error', 'message': 'No se proporcionó email'}, status=400)
    request.session['password_reset_email'] = email
    request.session['password_reset_email_masked'] = _mask_email_simple(email)
    return JsonResponse({'status': 'ok'})


@require_POST
def check_reset_email(request):
    """
    Valida si existe un usuario con el email o username proporcionado.
    Devuelve JSON: { "found": bool, "masked_email": "te**@d**.com" }
    """
    email_or_login = (request.POST.get('email') or request.POST.get('login') or '').strip()

    if not email_or_login:
        return JsonResponse({'found': False, 'masked_email': ''})

    found = False
    masked = ''

    # Buscar por email o username
    if '@' in email_or_login:
        # Es un email
        user = User.objects.filter(email__iexact=email_or_login).first()
    else:
        # Es un username
        user = User.objects.filter(username__iexact=email_or_login).first()

    if user:
        found = True
        # Obtener el email real para enmascarar
        real_email = user.email if user.email else email_or_login
        masked = _mask_email_simple(real_email)

    return JsonResponse({'found': found, 'masked_email': masked})


def clear_password_reset_email(request):
    """Limpia las claves de email de restablecimiento en la sesión."""
    request.session.pop('password_reset_email', None)
    request.session.pop('password_reset_email_masked', None)
    return JsonResponse({'status': 'ok'})


# Notificaciones: endpoints JSON usados por el header
@login_required
def notifications_list(request):
    # Trae notificaciones del usuario y globales (user null)
    qs = Notification.objects.filter(Q(user=request.user) | Q(user__isnull=True)).order_by('-created_at')[:20]
    data = []
    from urllib.parse import urlparse, parse_qs
    for n in qs:
        # Extraer parámetros de query si la url los tiene
        highlight_pk = None
        highlight_model = None
        highlight_url = n.url  # URL base sin modificar

        try:
            if n.url:
                parsed = urlparse(n.url)
                qs_parsed = parse_qs(parsed.query)

                # Buscar diferentes posibles nombres de parámetros
                hp = qs_parsed.get('highlight_pk') or qs_parsed.get('highlight_id') or qs_parsed.get(
                    'id') or qs_parsed.get('pk')
                if hp:
                    highlight_pk = hp[0]

                hm = qs_parsed.get('highlight_model') or qs_parsed.get('model')
                if hm:
                    highlight_model = hm[0]

                # Construir URL completa con fragmento para resaltar
                if highlight_pk:
                    # Añadir fragmento para scroll y resaltado
                    highlight_url = f"{n.url}#highlight-{highlight_model or 'item'}-{highlight_pk}"
        except Exception as e:
            print(f"Error parsing URL: {e}")
            highlight_url = n.url

        data.append({
            'id': n.id,
            'title': n.title,
            'message': n.message,
            'url': highlight_url,  # Usar URL con fragmento
            'original_url': n.url,  # Guardar URL original por si acaso
            'icon': n.icon,
            'level': n.level,
            'read': n.read,
            'created_at': n.created_at.isoformat(),
            'highlight_pk': highlight_pk,
            'highlight_model': highlight_model,
        })

    unread_count = Notification.objects.filter(Q(user=request.user) | Q(user__isnull=True), read=False).count()
    return JsonResponse({'notifications': data, 'unread_count': unread_count})


@require_POST
@login_required
def notifications_mark_read(request):
    Notification.objects.filter(Q(user=request.user) | Q(user__isnull=True), read=False).update(read=True)
    return JsonResponse({'ok': True})


@require_POST
@login_required
def notifications_mark_one_read(request, pk):
    try:
        n = Notification.objects.get(pk=pk)
    except Notification.DoesNotExist:
        return JsonResponse({'ok': False, 'error': 'not_found'}, status=404)
    if n.user is None or n.user == request.user:
        n.read = True
        n.save(update_fields=['read'])
        return JsonResponse({'ok': True})
    return JsonResponse({'ok': False}, status=403)


@require_POST
@login_required
def notifications_delete(request, pk):
    """Elimina una notificación si pertenece al usuario o es global."""
    try:
        n = Notification.objects.get(pk=pk)
    except Notification.DoesNotExist:
        return JsonResponse({'ok': False, 'error': 'not_found'}, status=404)
    if n.user is None or n.user == request.user:
        n.delete()
        return JsonResponse({'ok': True})
    return JsonResponse({'ok': False}, status=403)


@require_POST
@login_required
def notifications_delete_read(request):
    """Elimina todas las notificaciones leídas del usuario."""
    Notification.objects.filter(
        Q(user=request.user) | Q(user__isnull=True), read=True
    ).delete()
    return JsonResponse({'ok': True})


@login_required
def notifications_modal(request):
    """Sirve el partial del modal de gestión de notificaciones."""
    return render(request, 'partials/modalGestionNotificaciones.html')


# Helper para crear notificaciones desde código
def create_notification(title, message='', user=None, url='', level='info', icon='fas fa-info-circle'):
    Notification.objects.create(
        user=user,
        title=title,
        message=message,
        url=url,
        level=level,
        icon=icon
    )

