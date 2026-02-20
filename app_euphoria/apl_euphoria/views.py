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
from django.contrib.auth.forms import PasswordResetForm
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
import tempfile
from PIL import Image as PILImage  # <-- CAMBIA AQUÍ TAMBIÉN
from django.conf import settings
from django.db.models import Q

def encontrar_logo():
    """
    Función auxiliar para encontrar el logo en múltiples ubicaciones
    """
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
            print(f"✅ Logo encontrado en: {path}")  # Para debug
            return path

    print("❌ No se encontró el logo")  # Para debug
    return None

# --- DASHBOARD ---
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
            estado_pedido_legible = dict(PedidoCarrito.ESTADO_ENVIO_CHOICES).get(ultimo_pedido.estado_envio, 'No disponible')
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
            print(f"Error cargando logo {logo_path}: {e}")
            # Si hay error con el logo, continuar sin él
            pass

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
                print(f"⚠️ [index] Usuario {request.user.username} es {user_role.role} - NO se crea cliente")

                # Preparar productos para admin/vendedor (igual que para clientes)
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

                context.update({
                    'productos': productos,
                    'productos_destacados': productos,
                    'productos_mas_vendidos': productos_mas_vendidos,
                })

                return render(request, 'Pagina_Ventas/Pagina-Ventas.html', context)
        except UserRole.DoesNotExist:
            print(f"⚠️ [index] Usuario {request.user.username} sin UserRole - asumiendo CLIENTE")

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


def productos(request):
    productos = Producto.objects.all()
    return render(request, 'Pagina_ventas/productos.html', {'productos': productos})


def ubicacion(request):
    return render(request, 'Pagina_ventas/templates/Secciones/ubicacion.html')


def comentario_view(request):
    return render(request, 'Pagina_ventas/templates/Secciones/comentarios.html')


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
        print(f"   - Detalle ID: {d.id}, Producto: {d.producto.nombre if d.producto else 'SIN PRODUCTO'}, Cantidad: {d.cantidad}")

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


def productos(request):
    # Solo mostrar productos activos en la tienda con filtrado sencillo por marca y categoría
    qs = Producto.objects.filter(estado='A')

    # Parámetros GET
    marca_id = request.GET.get('marca')
    categoria_id = request.GET.get('categoria')
    orden = request.GET.get('orden')  # nuevo parámetro de ordenación

    # Aplicar filtros si existen (IDs válidos)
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

    # Ordenar - por defecto recientes (id descendente)
    orden_map = {
        'recientes': '-id_producto',
        'precio_asc': 'precio',
        'precio_desc': '-precio',
        'nombre_asc': 'nombre',
        'nombre_desc': '-nombre',
    }
    qs = qs.order_by(orden_map.get(orden, '-id_producto'))

    # Listas para selects de filtros
    try:
        marcas = MarcaCosmetico.objects.all().order_by('nombre')
    except Exception:
        marcas = []
    try:
        categorias = CategoriaProducto.objects.all().order_by('nombre')
    except Exception:
        categorias = []

    context = {
        'productos': qs,
        'marcas': marcas,
        'categorias': categorias,
        'marca_seleccionada': int(marca_id) if (marca_id and marca_id.isdigit()) else None,
        'categoria_seleccionada': int(categoria_id) if (categoria_id and categoria_id.isdigit()) else None,
        'orden_seleccionado': orden or 'recientes',
        'total_resultados': qs.count(),
    }
    return render(request, 'Pagina_ventas/productos.html', context)


def ubicacion(request):
    return render(request, 'Pagina_ventas/ubicacion.html')


def comentario_view(request):
    return render(request, 'Pagina_ventas/comentarios.html')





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
        # Extraer parámetros de query si la url los tiene (convención: highlight_pk, highlight_model)
        highlight_pk = None
        highlight_model = None
        try:
            if n.url:
                parsed = urlparse(n.url)
                qs_parsed = parse_qs(parsed.query)
                hp = qs_parsed.get('highlight_pk') or qs_parsed.get('highlight_id') or qs_parsed.get('id')
                if hp:
                    highlight_pk = hp[0]
                hm = qs_parsed.get('highlight_model') or qs_parsed.get('model')
                if hm:
                    highlight_model = hm[0]
        except Exception:
            highlight_pk = None
            highlight_model = None

        data.append({
            'id': n.id,
            'title': n.title,
            'message': n.message,
            'url': n.url,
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
    
# ========================================
# VISTAS DE REPORTES
# ========================================

from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Q
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime
import json


# ==================== VISTA PRINCIPAL ====================

@login_required
@permission_required('apl_euphoria.view_administrador', raise_exception=True)
def respaldo_index(request):
    """Vista principal del módulo de Respaldo y Reportes"""

    # Obtener reportes guardados del usuario
    reportes = ReportePersonalizado.objects.filter(
        usuario=request.user,
        activo=True
    ).order_by('-ultima_ejecucion')

    # Estadísticas - CORREGIDO: Incluir pedidos de carrito
    total_pedidos_locales = Pedido.objects.count()
    total_pedidos_web = 0

    try:
        from django.apps import apps
        if apps.is_installed('carrito'):
            PedidoCarrito = apps.get_model('carrito', 'PedidoCarrito')
            total_pedidos_web = PedidoCarrito.objects.count()
    except:
        pass

    stats = {
        'total_ventas': Venta.objects.count(),
        'total_pedidos': total_pedidos_locales + total_pedidos_web,  # CORREGIDO
        'total_pagos': PagoNuevo.objects.count(),
        'total_productos': Producto.objects.count(),
        'total_compras': Compra.objects.count(),
        'total_facturas': Factura.objects.count(),
    }

    context = {
        'reportes': reportes,
        'stats': stats,
    }

    return render(request, 'respaldo/respaldo_index.html', context)


# ==================== VENTAS ====================
from datetime import datetime


@login_required
@permission_required('apl_euphoria.view_venta', raise_exception=True)
def respaldo_ventas(request):
    """Vista para exportar ventas con filtros personalizados"""

    ventas = Venta.objects.all().select_related(
        'id_vendedor', 'id_cliente', 'id_pedido', 'id_pedido_web'
    ).prefetch_related('detalles__producto')

    filtros_aplicados = {}

    # Filtro por tipo de venta
    tipo_venta = request.GET.get('tipo_venta')
    if tipo_venta == 'presencial':
        ventas = ventas.filter(id_pedido_web__isnull=True)
        filtros_aplicados['Tipo'] = 'Presencial'
    elif tipo_venta == 'pedido_web':
        ventas = ventas.filter(id_pedido_web__isnull=False)
        filtros_aplicados['Tipo'] = 'Pedido Web'

    # Filtro por estado de pago
    estado_pago = request.GET.get('estado_pago')
    if estado_pago:
        ventas = ventas.filter(estado_pago=estado_pago)
        filtros_aplicados['Estado'] = dict(Venta.ESTADO_PAGO_CHOICES).get(estado_pago)

    # Filtro por fecha - CORREGIDO ✅
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')

    if fecha_inicio:
        try:
            fecha_inicio_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            ventas = ventas.filter(fecha__gte=fecha_inicio_obj)
            filtros_aplicados['Desde'] = fecha_inicio_obj.strftime('%d/%m/%Y')
        except ValueError:
            pass

    if fecha_fin:
        try:
            fecha_fin_obj = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
            ventas = ventas.filter(fecha__lte=fecha_fin_obj)
            filtros_aplicados['Hasta'] = fecha_fin_obj.strftime('%d/%m/%Y')
        except ValueError:
            pass

    # Filtro por vendedor
    vendedor_id = request.GET.get('vendedor')
    if vendedor_id:
        ventas = ventas.filter(id_vendedor_id=vendedor_id)
        try:
            vendedor = Vendedor.objects.get(id_vendedor=vendedor_id)
            filtros_aplicados['Vendedor'] = vendedor.nombre_completo
        except:
            pass

    # Filtro por cliente
    cliente_id = request.GET.get('cliente')
    if cliente_id:
        ventas = ventas.filter(id_cliente_id=cliente_id)
        try:
            cliente = Cliente.objects.get(id_cliente=cliente_id)
            filtros_aplicados['Cliente'] = cliente.nombre_completo
        except:
            pass

    ventas = ventas.order_by('-fecha')
    vista_previa = ventas[:10]
    total_registros = ventas.count()

    vendedores = Vendedor.objects.filter(estado='A').order_by('nombre_completo')
    clientes = Cliente.objects.all().order_by('nombre_completo')

    # Exportar
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_productos = request.GET.get('incluir_productos') == 'on'
        incluir_cliente = request.GET.get('incluir_cliente') == 'on'
        incluir_vendedor = request.GET.get('incluir_vendedor') == 'on'

        if formato == 'excel':
            return exportar_ventas_excel(ventas, incluir_productos, incluir_cliente, incluir_vendedor,
                                         filtros_aplicados)
        elif formato == 'pdf':
            return exportar_ventas_pdf(ventas, incluir_productos, incluir_cliente, incluir_vendedor, filtros_aplicados)

    context = {
        'ventas': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
        'vendedores': vendedores,
        'clientes': clientes,
        'estados_pago': Venta.ESTADO_PAGO_CHOICES,
    }

    return render(request, 'respaldo/respaldo_ventas.html', context)


# ==================== PEDIDOS ====================
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@login_required
@permission_required('apl_euphoria.view_pedido', raise_exception=True)
def respaldo_pedidos(request):
    """Vista para exportar pedidos - INCLUYE PEDIDOS LOCALES Y WEB"""

    # ✅ DEPURACIÓN: Verificar si hay pedidos en la base de datos
    total_pedidos_locales_db = Pedido.objects.filter(activo=True).count()
    print(f"=== DEPURACIÓN: Total pedidos locales en DB: {total_pedidos_locales_db}")

    # ✅ Obtener pedidos locales
    pedidos_locales = Pedido.objects.filter(activo=True).select_related(
        'id_cliente', 'id_vendedor'
    ).prefetch_related('detalles__producto')

    print(f"Pedidos locales después de queryset: {pedidos_locales.count()}")

    # ✅ Obtener pedidos del carrito (web)
    pedidos_web = []
    total_pedidos_web_db = 0
    try:
        from carrito.models import PedidoCarrito
        total_pedidos_web_db = PedidoCarrito.objects.filter(activo=True).count()
        print(f"Total pedidos web en DB: {total_pedidos_web_db}")

        pedidos_web = PedidoCarrito.objects.filter(activo=True).select_related(
            'cliente'
        ).prefetch_related('detalles__producto')

        print(f"Pedidos web después de queryset: {pedidos_web.count()}")
    except ImportError as e:
        print(f"Error importando PedidoCarrito: {e}")
        pass
    except Exception as e:
        print(f"Error obteniendo pedidos web: {e}")

    # ✅ Crear lista unificada
    todos_los_pedidos = []

    # Agregar pedidos locales
    for p in pedidos_locales:
        try:
            # Depuración: Ver datos del pedido local
            print(f"Procesando pedido local ID: {p.id_pedido}, Fecha: {p.fecha}, Total: {p.total}")

            # Obtener nombre del cliente de forma segura
            cliente_nombre = "—"
            if p.id_cliente:
                try:
                    cliente_nombre = getattr(p.id_cliente, 'nombre_completo', str(p.id_cliente))
                except:
                    cliente_nombre = f"Cliente ID: {p.id_cliente.id}"

            todos_los_pedidos.append({
                'tipo': 'local',
                'objeto': p,
                'id': p.id_pedido,
                'fecha': p.fecha,
                'cliente_nombre': cliente_nombre,
                'estado_envio': p.estado_envio or 'pendiente',
                'estado_pago': p.estado_pago or 'pendiente',
                'metodo_pago_display': p.get_metodo_pago_display() if p.metodo_pago else "No especificado",
                'metodo_pago': p.metodo_pago,  # Agregar el valor raw para filtros
                'total': float(p.total) if p.total else 0,
            })
        except Exception as e:
            print(f"Error procesando pedido local {getattr(p, 'id_pedido', 'desconocido')}: {e}")
            continue

    # Agregar pedidos web
    for p in pedidos_web:
        try:
            # Depuración: Ver datos del pedido web
            print(f"Procesando pedido web ID: {p.numero_pedido}, Fecha: {p.fecha_creacion}, Total: {p.total}")

            # Obtener nombre del cliente de forma segura
            cliente_nombre = "—"
            if hasattr(p, 'cliente') and p.cliente:
                try:
                    cliente_nombre = getattr(p.cliente, 'nombre_completo', str(p.cliente))
                except:
                    cliente_nombre = f"Cliente ID: {p.cliente.id}"
            elif hasattr(p, 'nombre_completo') and p.nombre_completo:
                cliente_nombre = p.nombre_completo

            todos_los_pedidos.append({
                'tipo': 'web',
                'objeto': p,
                'id': p.numero_pedido,
                'fecha': p.fecha_creacion,
                'cliente_nombre': cliente_nombre,
                'estado_envio': p.estado_envio or 'pendiente',
                'estado_pago': p.estado_pago or 'pendiente',
                'metodo_pago_display': p.get_metodo_pago_display() if p.metodo_pago else "No especificado",
                'metodo_pago': p.metodo_pago,  # Agregar el valor raw para filtros
                'total': float(p.total) if p.total else 0,
            })
        except Exception as e:
            print(f"Error procesando pedido web {getattr(p, 'numero_pedido', 'desconocido')}: {e}")
            continue

    print(f"Total de pedidos unificados antes de filtros: {len(todos_los_pedidos)}")

    # Ordenar por fecha (manejar fechas nulas)
    todos_los_pedidos.sort(
        key=lambda x: x['fecha'] if x['fecha'] else datetime.min,
        reverse=True
    )

    filtros_aplicados = {}

    # ✅ APLICAR FILTROS
    pedidos_filtrados = todos_los_pedidos.copy()
    print(f"Pedidos antes de filtros: {len(pedidos_filtrados)}")

    # Filtro por estado de envío
    estado_envio = request.GET.get('estado_envio')
    if estado_envio and estado_envio.strip():
        pedidos_filtrados = [p for p in pedidos_filtrados if p.get('estado_envio') == estado_envio]
        # Obtener el label del estado
        estado_label = dict(Pedido.ESTADO_ENVIO_CHOICES).get(estado_envio, estado_envio.title())
        filtros_aplicados['Estado Envío'] = estado_label
        print(f"Después de filtro estado_envio={estado_envio}: {len(pedidos_filtrados)} pedidos")

    # Filtro por estado de pago
    estado_pago = request.GET.get('estado_pago')
    if estado_pago and estado_pago.strip():
        pedidos_filtrados = [p for p in pedidos_filtrados if p.get('estado_pago') == estado_pago]
        estado_pago_map = {
            'pagado': 'Pagado',
            'pendiente': 'Pendiente',
            'no_pagado': 'No Pagado',
            'pendiente_aprobacion': 'Pendiente Aprobación',
            'reembolsado': 'Reembolsado'
        }
        filtros_aplicados['Estado Pago'] = estado_pago_map.get(estado_pago, estado_pago.title())
        print(f"Después de filtro estado_pago={estado_pago}: {len(pedidos_filtrados)} pedidos")

    # Filtro por fecha
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')

    if fecha_inicio and fecha_inicio.strip():
        try:
            fecha_inicio_dt = datetime.strptime(fecha_inicio, '%Y-%m-%d')
            pedidos_filtrados = [
                p for p in pedidos_filtrados
                if p.get('fecha') and hasattr(p['fecha'], 'date') and p['fecha'].date() >= fecha_inicio_dt.date()
            ]
            filtros_aplicados['Desde'] = fecha_inicio
            print(f"Después de filtro fecha_inicio={fecha_inicio}: {len(pedidos_filtrados)} pedidos")
        except Exception as e:
            print(f"Error en filtro fecha_inicio: {e}")

    if fecha_fin and fecha_fin.strip():
        try:
            fecha_fin_dt = datetime.strptime(fecha_fin, '%Y-%m-%d')
            pedidos_filtrados = [
                p for p in pedidos_filtrados
                if p.get('fecha') and hasattr(p['fecha'], 'date') and p['fecha'].date() <= fecha_fin_dt.date()
            ]
            filtros_aplicados['Hasta'] = fecha_fin
            print(f"Después de filtro fecha_fin={fecha_fin}: {len(pedidos_filtrados)} pedidos")
        except Exception as e:
            print(f"Error en filtro fecha_fin: {e}")

    # Filtro por método de pago
    metodo_pago = request.GET.get('metodo_pago')
    if metodo_pago and metodo_pago.strip():
        # Usar el campo 'metodo_pago' que agregamos al diccionario
        pedidos_filtrados = [p for p in pedidos_filtrados if p.get('metodo_pago') == metodo_pago]
        metodo_label = dict(Pedido.METODO_PAGO_CHOICES).get(metodo_pago, metodo_pago)
        filtros_aplicados['Método Pago'] = metodo_label
        print(f"Después de filtro metodo_pago={metodo_pago}: {len(pedidos_filtrados)} pedidos")

    print(f"Total pedidos después de todos los filtros: {len(pedidos_filtrados)}")

    # Vista previa (primeros 10)
    vista_previa = pedidos_filtrados[:10]
    total_registros = len(pedidos_filtrados)

    # ✅ EXPORTAR - PASAR LA LISTA DIRECTAMENTE
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_productos = request.GET.get('incluir_productos') == 'on'
        incluir_cliente = request.GET.get('incluir_cliente') == 'on'

        if formato == 'excel':
            return exportar_pedidos_excel(pedidos_filtrados, incluir_productos, incluir_cliente, filtros_aplicados)
        elif formato == 'pdf':
            return exportar_pedidos_pdf(pedidos_filtrados, incluir_productos, incluir_cliente, filtros_aplicados)

    # Depuración final
    print(f"=== FIN DEPURACIÓN ===")
    print(f"Enviando al template: {len(vista_previa)} pedidos de vista previa, total {total_registros}")

    context = {
        'pedidos': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
        'estados_envio': Pedido.ESTADO_ENVIO_CHOICES,
        'estados_pago': Pedido.ESTADO_PAGO_CHOICES,
        'metodos_pago': Pedido.METODO_PAGO_CHOICES,
    }

    return render(request, 'respaldo/respaldo_pedidos.html', context)


# ==================== PAGOS ====================

@login_required
@permission_required('apl_euphoria.view_pagonuevo', raise_exception=True)
def respaldo_pagos(request):
    """Vista para exportar pagos con filtros personalizados"""

    pagos = PagoNuevo.objects.all().select_related('venta', 'cliente')

    filtros_aplicados = {}

    # Filtro por estado
    estado = request.GET.get('estado')
    if estado:
        pagos = pagos.filter(estado=estado)
        filtros_aplicados['Estado'] = dict(EstadoPago.choices).get(estado)

    # Filtro por método de pago - CORREGIDO
    metodo_pago = request.GET.get('metodo_pago')
    if metodo_pago:
        pagos = pagos.filter(metodo_pago=metodo_pago)
        filtros_aplicados['Método'] = dict(metodoPago.choices).get(metodo_pago)

    # Filtro por fecha - CORREGIDO ✅
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')

    if fecha_inicio:
        try:
            fecha_inicio_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            pagos = pagos.filter(fecha_pago__gte=fecha_inicio_obj)
            filtros_aplicados['Desde'] = fecha_inicio_obj.strftime('%d/%m/%Y')
        except ValueError:
            pass

    if fecha_fin:
        try:
            fecha_fin_obj = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
            pagos = pagos.filter(fecha_pago__lte=fecha_fin_obj)
            filtros_aplicados['Hasta'] = fecha_fin_obj.strftime('%d/%m/%Y')
        except ValueError:
            pass

    pagos = pagos.order_by('-fecha_creacion')
    vista_previa = pagos[:10]
    total_registros = pagos.count()

    # Exportar
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_venta = request.GET.get('incluir_venta') == 'on'
        incluir_cliente = request.GET.get('incluir_cliente') == 'on'

        if formato == 'excel':
            return exportar_pagos_excel(pagos, incluir_venta, incluir_cliente, filtros_aplicados)
        elif formato == 'pdf':
            return HttpResponse("PDF en desarrollo", content_type="text/plain")

    context = {
        'pagos': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
        'estados': EstadoPago.choices,
        'metodos_pago': metodoPago.choices,
    }

    return render(request, 'respaldo/respaldo_pagos.html', context)


# ==================== PRODUCTOS ====================

@login_required
@permission_required('apl_euphoria.view_producto', raise_exception=True)
def respaldo_productos(request):
    """Vista para exportar productos con filtros personalizados"""

    productos = Producto.objects.all().select_related('categoria', 'marca')

    filtros_aplicados = {}

    estado = request.GET.get('estado')
    if estado:
        productos = productos.filter(estado=estado)
        filtros_aplicados['Estado'] = dict(Producto.ESTADO_CHOICES).get(estado)

    categoria_id = request.GET.get('categoria')
    if categoria_id:
        productos = productos.filter(categoria_id=categoria_id)
        try:
            categoria = CategoriaProducto.objects.get(id_categoria=categoria_id)
            filtros_aplicados['Categoría'] = categoria.nombre
        except:
            pass

    marca_id = request.GET.get('marca')
    if marca_id:
        productos = productos.filter(marca_id=marca_id)
        try:
            marca = MarcaCosmetico.objects.get(id_marca=marca_id)
            filtros_aplicados['Marca'] = marca.nombre
        except:
            pass

    stock = request.GET.get('stock')
    if stock == 'sin_stock':
        productos = productos.filter(cantidades=0)
        filtros_aplicados['Stock'] = 'Sin stock'
    elif stock == 'bajo_stock':
        productos = productos.filter(cantidades__lte=10, cantidades__gt=0)
        filtros_aplicados['Stock'] = 'Bajo stock'
    elif stock == 'con_stock':
        productos = productos.filter(cantidades__gt=10)
        filtros_aplicados['Stock'] = 'Con stock'

    productos = productos.order_by('nombre')
    vista_previa = productos[:10]
    total_registros = productos.count()

    categorias = CategoriaProducto.objects.all().order_by('nombre')
    marcas = MarcaCosmetico.objects.all().order_by('nombre')

    # Exportar
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_categoria = request.GET.get('incluir_categoria') == 'on'
        incluir_marca = request.GET.get('incluir_marca') == 'on'

        if formato == 'excel':
            return exportar_productos_excel(productos, incluir_categoria, incluir_marca, filtros_aplicados)
        elif formato == 'pdf':
            return HttpResponse("PDF en desarrollo", content_type="text/plain")

    context = {
        'productos': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
        'categorias': categorias,
        'marcas': marcas,
        'estados': Producto.ESTADO_CHOICES,
    }

    return render(request, 'respaldo/respaldo_productos.html', context)


# ==================== COMPRAS ====================

@login_required
@permission_required('apl_euphoria.view_compra', raise_exception=True)
def respaldo_compras(request):
    """Vista para exportar compras con filtros personalizados"""

    compras = Compra.objects.all().select_related('proveedor', 'producto', 'administrador')

    filtros_aplicados = {}

    estado = request.GET.get('estado')
    if estado:
        compras = compras.filter(estado=estado)
        filtros_aplicados['Estado'] = dict(Compra.ESTADO_CHOICES).get(estado)

    proveedor_id = request.GET.get('proveedor')
    if proveedor_id:
        compras = compras.filter(proveedor_id=proveedor_id)
        try:
            proveedor = Proveedor.objects.get(id_proveedor=proveedor_id)
            filtros_aplicados['Proveedor'] = proveedor.nombre_Empresa
        except:
            pass

    metodo_pago = request.GET.get('metodo_pago')
    if metodo_pago:
        compras = compras.filter(metodo_pago=metodo_pago)
        filtros_aplicados['Método'] = dict(Compra.METODO_PAGO_CHOICES).get(metodo_pago)

    # Filtro por fecha - CORREGIDO ✅
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')

    if fecha_inicio:
        try:
            fecha_inicio_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            compras = compras.filter(fecha__gte=fecha_inicio_obj)
            filtros_aplicados['Desde'] = fecha_inicio_obj.strftime('%d/%m/%Y')
        except ValueError:
            pass

    if fecha_fin:
        try:
            fecha_fin_obj = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
            compras = compras.filter(fecha__lte=fecha_fin_obj)
            filtros_aplicados['Hasta'] = fecha_fin_obj.strftime('%d/%m/%Y')
        except ValueError:
            pass

    compras = compras.order_by('-fecha_compra')
    vista_previa = compras[:10]
    total_registros = compras.count()

    proveedores = Proveedor.objects.all().order_by('nombre_Empresa')

    # Exportar
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_producto = request.GET.get('incluir_producto') == 'on'
        incluir_proveedor = request.GET.get('incluir_proveedor') == 'on'

        if formato == 'excel':
            return exportar_compras_excel(compras, incluir_producto, incluir_proveedor, filtros_aplicados)
        elif formato == 'pdf':
            return HttpResponse("PDF en desarrollo", content_type="text/plain")

    context = {
        'compras': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
        'proveedores': proveedores,
        'estados': Compra.ESTADO_CHOICES,
        'metodos_pago': Compra.METODO_PAGO_CHOICES,
    }

    return render(request, 'respaldo/respaldo_compras.html', context)

# ==================== FACTURAS ====================

from django.utils import timezone
from datetime import datetime

@login_required
@permission_required('apl_euphoria.view_factura', raise_exception=True)
def respaldo_facturas(request):
    """Vista para exportar facturas - SOLO COMPLETADAS - COPIADO DE LISTAR FACTURAS"""

    print("\n" + "=" * 80)
    print("🔍 DEPURACIÓN - RESPALDO FACTURAS")
    print("=" * 80)
    print(f"📋 Parámetros GET: {dict(request.GET)}")

    # ✅ Solo facturas completadas
    facturas = Factura.objects.filter(estado='completada').select_related('venta')
    print(f"📊 Facturas iniciales: {facturas.count()}")

    filtros_aplicados = {}

    # === FILTRO POR FECHAS - COPIADO EXACTO DE views/facturas/views.py ===
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')

    if fecha_inicio:
        try:
            fecha_inicio_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d')
            fecha_inicio_obj = timezone.make_aware(fecha_inicio_obj)
            facturas = facturas.filter(fecha_emision__gte=fecha_inicio_obj)
            filtros_aplicados['Desde'] = fecha_inicio_obj.strftime('%d/%m/%Y')
            print(f"✅ Filtro inicio: {fecha_inicio_obj} → {facturas.count()} facturas")
        except (ValueError, TypeError) as e:
            print(f"❌ Error fecha_inicio: {e}")

    if fecha_fin:
        try:
            fecha_fin_obj = datetime.strptime(fecha_fin, '%Y-%m-%d')
            fecha_fin_obj = fecha_fin_obj.replace(hour=23, minute=59, second=59)
            fecha_fin_obj = timezone.make_aware(fecha_fin_obj)
            facturas = facturas.filter(fecha_emision__lte=fecha_fin_obj)
            filtros_aplicados['Hasta'] = fecha_fin_obj.strftime('%d/%m/%Y')
            print(f"✅ Filtro fin: {fecha_fin_obj} → {facturas.count()} facturas")
        except (ValueError, TypeError) as e:
            print(f"❌ Error fecha_fin: {e}")

    print(f"📊 TOTAL FINAL: {facturas.count()} facturas")
    print(f"🔍 Filtros: {filtros_aplicados}")
    print("=" * 80 + "\n")

    facturas = facturas.order_by('-fecha_emision')
    vista_previa = facturas[:10]
    total_registros = facturas.count()

    print(f"📄 Enviando al template: {len(vista_previa)} facturas")
    if vista_previa:
        for f in vista_previa:
            print(f"   - {f.numero_factura} | {f.fecha_emision.date()} | {f.nombre_cliente}")

    # Exportar
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_venta = request.GET.get('incluir_venta') == 'on'

        if formato == 'excel':
            return exportar_facturas_excel(facturas, incluir_venta, filtros_aplicados)
        elif formato == 'pdf':
            return exportar_facturas_pdf(facturas, incluir_venta, filtros_aplicados)

    context = {
        'facturas': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
    }

    return render(request, 'respaldo/respaldo_facturas.html', context)
# ==================== FUNCIONES DE EXPORTACIÓN EXCEL ====================

def exportar_ventas_excel(ventas, incluir_productos, incluir_cliente, incluir_vendedor, filtros):
    """Exporta ventas a Excel - CORREGIDO"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Ventas"

    header_fill = PatternFill(start_color="6B4FA3", end_color="6B4FA3", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    ws.merge_cells('A1:J1')
    ws['A1'] = 'REPORTE DE VENTAS - EUPHORIA'
    ws['A1'].font = Font(bold=True, size=14, color="6B4FA3")
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    row = 3

    if filtros:
        ws.merge_cells(f'A{row}:J{row}')
        filtros_text = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        ws[f'A{row}'] = f'Filtros: {filtros_text}'
        ws[f'A{row}'].font = Font(italic=True, size=9)
        row += 1

    ws.merge_cells(f'A{row}:J{row}')
    ws[f'A{row}'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws[f'A{row}'].font = Font(italic=True, size=9)
    row += 2

    headers = ['ID', 'Fecha', 'Tipo', 'Estado', 'Método', 'Total']

    if incluir_vendedor:
        headers.append('Vendedor')
    if incluir_cliente:
        headers.extend(['Cliente', 'Email'])
    if incluir_productos:
        headers.append('Productos')

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row += 1
    total_general = Decimal('0.00')

    for venta in ventas:
        col = 1

        ws.cell(row=row, column=col, value=venta.id_venta).border = border
        col += 1

        ws.cell(row=row, column=col, value=venta.fecha.strftime('%d/%m/%Y')).border = border
        col += 1

        tipo = "Pedido Web" if venta.id_pedido_web else "Presencial"
        ws.cell(row=row, column=col, value=tipo).border = border
        col += 1

        ws.cell(row=row, column=col, value=venta.get_estado_pago_display()).border = border
        col += 1

        metodo = venta.get_metodo_pago_display() if venta.metodo_pago else "—"
        ws.cell(row=row, column=col, value=metodo).border = border
        col += 1

        total = Decimal(str(venta.total)) if venta.total else Decimal('0.00')
        cell = ws.cell(row=row, column=col, value=float(total))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1
        total_general += total

        if incluir_vendedor:
            if venta.id_pedido_web:
                vendedor = "Venta Web"
            else:
                vendedor = venta.id_vendedor.nombre_completo if venta.id_vendedor else "Sin vendedor"
            ws.cell(row=row, column=col, value=vendedor).border = border
            col += 1

        if incluir_cliente:
            cliente = venta.id_cliente.nombre_completo if venta.id_cliente else "Cliente Ocasional"
            ws.cell(row=row, column=col, value=cliente).border = border
            col += 1

            email = venta.id_cliente.user.email if venta.id_cliente and venta.id_cliente.user else "—"
            ws.cell(row=row, column=col, value=email).border = border
            col += 1

        if incluir_productos:
            productos = venta.detalles.all()
            productos_text = ", ".join([f"{d.producto.nombre} (x{d.cantidad})" for d in productos])
            ws.cell(row=row, column=col, value=productos_text).border = border
            col += 1

        row += 1

    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    summary_row = row + 1
    ws.cell(row=summary_row, column=1, value="TOTAL VENTAS:").font = Font(bold=True)
    ws.cell(row=summary_row, column=2, value=ventas.count())

    ws.cell(row=summary_row + 1, column=1, value="TOTAL RECAUDADO:").font = Font(bold=True)
    ws.cell(row=summary_row + 1, column=2, value=float(total_general))
    ws.cell(row=summary_row + 1, column=2).number_format = '$#,##0.00'

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=ventas_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    wb.save(response)
    return response


def exportar_pedidos_excel(pedidos, incluir_productos, incluir_cliente, filtros):
    """Exporta pedidos a Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Pedidos"

    header_fill = PatternFill(start_color="6B4FA3", end_color="6B4FA3", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'),
                    bottom=Side(style='thin'))

    ws.merge_cells('A1:J1')
    ws['A1'] = 'REPORTE DE PEDIDOS - EUPHORIA'
    ws['A1'].font = Font(bold=True, size=14, color="6B4FA3")
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    row = 3

    if filtros:
        ws.merge_cells(f'A{row}:J{row}')
        filtros_text = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        ws[f'A{row}'] = f'Filtros: {filtros_text}'
        ws[f'A{row}'].font = Font(italic=True, size=9)
        row += 1

    ws.merge_cells(f'A{row}:J{row}')
    ws[f'A{row}'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws[f'A{row}'].font = Font(italic=True, size=9)
    row += 2

    headers = ['ID', 'Fecha', 'Estado Envío', 'Estado Pago', 'Método', 'Total', 'Dirección']

    if incluir_cliente:
        headers.extend(['Cliente', 'Teléfono'])
    if incluir_productos:
        headers.append('Productos')

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row += 1
    total_general = Decimal('0.00')

    for pedido in pedidos:
        col = 1

        ws.cell(row=row, column=col, value=pedido.id_pedido).border = border
        col += 1

        ws.cell(row=row, column=col, value=pedido.fecha.strftime('%d/%m/%Y')).border = border
        col += 1

        ws.cell(row=row, column=col, value=pedido.get_estado_envio_display()).border = border
        col += 1

        ws.cell(row=row, column=col, value=pedido.get_estado_pago_display()).border = border
        col += 1

        ws.cell(row=row, column=col, value=pedido.get_metodo_pago_display()).border = border
        col += 1

        total = Decimal(str(pedido.total)) if pedido.total else Decimal('0.00')
        cell = ws.cell(row=row, column=col, value=float(total))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1
        total_general += total

        ws.cell(row=row, column=col, value=pedido.direccion_entrega).border = border
        col += 1

        if incluir_cliente:
            cliente = pedido.id_cliente.nombre_completo if pedido.id_cliente else "—"
            ws.cell(row=row, column=col, value=cliente).border = border
            col += 1

            ws.cell(row=row, column=col, value=pedido.telefono_contacto).border = border
            col += 1

        if incluir_productos:
            productos = pedido.detalles.all()
            productos_text = ", ".join([f"{d.producto.nombre} (x{d.cantidad})" for d in productos])
            ws.cell(row=row, column=col, value=productos_text).border = border
            col += 1

        row += 1

    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    summary_row = row + 1
    ws.cell(row=summary_row, column=1, value="TOTAL PEDIDOS:").font = Font(bold=True)
    ws.cell(row=summary_row, column=2, value=pedidos.count())

    ws.cell(row=summary_row + 1, column=1, value="TOTAL MONTO:").font = Font(bold=True)
    ws.cell(row=summary_row + 1, column=2, value=float(total_general))
    ws.cell(row=summary_row + 1, column=2).number_format = '$#,##0.00'

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=pedidos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    wb.save(response)
    return response


def exportar_pagos_excel(pagos, incluir_venta, incluir_cliente, filtros):
    """Exporta pagos a Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Pagos"

    header_fill = PatternFill(start_color="6B4FA3", end_color="6B4FA3", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'),
                    bottom=Side(style='thin'))

    ws.merge_cells('A1:H1')
    ws['A1'] = 'REPORTE DE PAGOS - EUPHORIA'
    ws['A1'].font = Font(bold=True, size=14, color="6B4FA3")
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    row = 3

    if filtros:
        ws.merge_cells(f'A{row}:H{row}')
        filtros_text = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        ws[f'A{row}'] = f'Filtros: {filtros_text}'
        ws[f'A{row}'].font = Font(italic=True, size=9)
        row += 1

    ws.merge_cells(f'A{row}:H{row}')
    ws[f'A{row}'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws[f'A{row}'].font = Font(italic=True, size=9)
    row += 2

    headers = ['ID', 'Fecha', 'Estado', 'Método', 'Monto', 'Referencia']

    if incluir_venta:
        headers.append('ID Venta')
    if incluir_cliente:
        headers.append('Cliente')

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row += 1
    total_general = Decimal('0.00')

    for pago in pagos:
        col = 1

        ws.cell(row=row, column=col, value=pago.id_pago).border = border
        col += 1

        ws.cell(row=row, column=col,
                value=pago.fecha_pago.strftime('%d/%m/%Y') if pago.fecha_pago else "—").border = border
        col += 1

        ws.cell(row=row, column=col, value=pago.get_estado_display()).border = border
        col += 1

        ws.cell(row=row, column=col, value=pago.get_metodo_pago_display()).border = border
        col += 1

        monto = Decimal(str(pago.monto_total)) if pago.monto_total else Decimal('0.00')
        cell = ws.cell(row=row, column=col, value=float(monto))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1
        total_general += monto

        ws.cell(row=row, column=col, value=pago.referencia_pago or "—").border = border
        col += 1

        if incluir_venta:
            ws.cell(row=row, column=col, value=pago.venta.id_venta if pago.venta else "—").border = border
            col += 1

        if incluir_cliente:
            cliente = pago.cliente.nombre_completo if pago.cliente else "—"
            ws.cell(row=row, column=col, value=cliente).border = border
            col += 1

        row += 1

    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    summary_row = row + 1
    ws.cell(row=summary_row, column=1, value="TOTAL PAGOS:").font = Font(bold=True)
    ws.cell(row=summary_row, column=2, value=pagos.count())

    ws.cell(row=summary_row + 1, column=1, value="TOTAL RECAUDADO:").font = Font(bold=True)
    ws.cell(row=summary_row + 1, column=2, value=float(total_general))
    ws.cell(row=summary_row + 1, column=2).number_format = '$#,##0.00'

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=pagos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    wb.save(response)
    return response


def exportar_productos_excel(productos, incluir_categoria, incluir_marca, filtros):
    """Exporta productos a Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Productos"

    header_fill = PatternFill(start_color="6B4FA3", end_color="6B4FA3", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'),
                    bottom=Side(style='thin'))

    ws.merge_cells('A1:G1')
    ws['A1'] = 'REPORTE DE PRODUCTOS - EUPHORIA'
    ws['A1'].font = Font(bold=True, size=14, color="6B4FA3")
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    row = 3

    if filtros:
        ws.merge_cells(f'A{row}:G{row}')
        filtros_text = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        ws[f'A{row}'] = f'Filtros: {filtros_text}'
        ws[f'A{row}'].font = Font(italic=True, size=9)
        row += 1

    ws.merge_cells(f'A{row}:G{row}')
    ws[f'A{row}'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws[f'A{row}'].font = Font(italic=True, size=9)
    row += 2

    headers = ['ID', 'Nombre', 'Precio', 'Stock', 'Estado']

    if incluir_categoria:
        headers.append('Categoría')
    if incluir_marca:
        headers.append('Marca')

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row += 1

    for producto in productos:
        col = 1

        ws.cell(row=row, column=col, value=producto.id_producto).border = border
        col += 1

        ws.cell(row=row, column=col, value=producto.nombre).border = border
        col += 1

        cell = ws.cell(row=row, column=col, value=float(producto.precio))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1

        ws.cell(row=row, column=col, value=producto.cantidades).border = border
        col += 1

        ws.cell(row=row, column=col, value=producto.get_estado_display()).border = border
        col += 1

        if incluir_categoria:
            categoria = producto.categoria.nombre if producto.categoria else "—"
            ws.cell(row=row, column=col, value=categoria).border = border
            col += 1

        if incluir_marca:
            marca = producto.marca.nombre if producto.marca else "—"
            ws.cell(row=row, column=col, value=marca).border = border
            col += 1

        row += 1

    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    summary_row = row + 1
    ws.cell(row=summary_row, column=1, value="TOTAL PRODUCTOS:").font = Font(bold=True)
    ws.cell(row=summary_row, column=2, value=productos.count())

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=productos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    wb.save(response)
    return response


def exportar_compras_excel(compras, incluir_producto, incluir_proveedor, filtros):
    """Exporta compras a Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Compras"

    header_fill = PatternFill(start_color="6B4FA3", end_color="6B4FA3", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'),
                    bottom=Side(style='thin'))

    ws.merge_cells('A1:H1')
    ws['A1'] = 'REPORTE DE COMPRAS - EUPHORIA'
    ws['A1'].font = Font(bold=True, size=14, color="6B4FA3")
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    row = 3

    if filtros:
        ws.merge_cells(f'A{row}:H{row}')
        filtros_text = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        ws[f'A{row}'] = f'Filtros: {filtros_text}'
        ws[f'A{row}'].font = Font(italic=True, size=9)
        row += 1

    ws.merge_cells(f'A{row}:H{row}')
    ws[f'A{row}'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws[f'A{row}'].font = Font(italic=True, size=9)
    row += 2

    headers = ['ID', 'Fecha', 'Estado', 'Cantidad', 'Precio Unit.', 'Total']

    if incluir_producto:
        headers.append('Producto')
    if incluir_proveedor:
        headers.append('Proveedor')

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row += 1
    total_general = Decimal('0.00')

    for compra in compras:
        col = 1

        ws.cell(row=row, column=col, value=compra.id_compra).border = border
        col += 1

        ws.cell(row=row, column=col, value=compra.fecha_compra.strftime('%d/%m/%Y')).border = border
        col += 1

        ws.cell(row=row, column=col, value=compra.get_estado_display()).border = border
        col += 1

        ws.cell(row=row, column=col, value=compra.cantidad).border = border
        col += 1

        cell = ws.cell(row=row, column=col, value=float(compra.precio_unitario))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1

        total = Decimal(str(compra.total)) if compra.total else Decimal('0.00')
        cell = ws.cell(row=row, column=col, value=float(total))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1
        total_general += total

        if incluir_producto:
            producto = compra.producto.nombre if compra.producto else "—"
            ws.cell(row=row, column=col, value=producto).border = border
            col += 1

        if incluir_proveedor:
            proveedor = compra.proveedor.nombre_Empresa if compra.proveedor else "—"
            ws.cell(row=row, column=col, value=proveedor).border = border
            col += 1

        row += 1

    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    summary_row = row + 1
    ws.cell(row=summary_row, column=1, value="TOTAL COMPRAS:").font = Font(bold=True)
    ws.cell(row=summary_row, column=2, value=compras.count())

    ws.cell(row=summary_row + 1, column=1, value="TOTAL INVERTIDO:").font = Font(bold=True)
    ws.cell(row=summary_row + 1, column=2, value=float(total_general))
    ws.cell(row=summary_row + 1, column=2).number_format = '$#,##0.00'

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=compras_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    wb.save(response)
    return response


def exportar_facturas_excel(facturas, incluir_venta, filtros):
    """Exporta facturas a Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Facturas"

    header_fill = PatternFill(start_color="6B4FA3", end_color="6B4FA3", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'),
                    bottom=Side(style='thin'))

    ws.merge_cells('A1:G1')
    ws['A1'] = 'REPORTE DE FACTURAS - EUPHORIA'
    ws['A1'].font = Font(bold=True, size=14, color="6B4FA3")
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    row = 3

    if filtros:
        ws.merge_cells(f'A{row}:G{row}')
        filtros_text = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        ws[f'A{row}'] = f'Filtros: {filtros_text}'
        ws[f'A{row}'].font = Font(italic=True, size=9)
        row += 1

    ws.merge_cells(f'A{row}:G{row}')
    ws[f'A{row}'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws[f'A{row}'].font = Font(italic=True, size=9)
    row += 2

    headers = ['Número', 'Fecha', 'Cliente', 'Subtotal', 'Impuesto', 'Total']

    if incluir_venta:
        headers.append('ID Venta')

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row += 1
    total_general = Decimal('0.00')

    for factura in facturas:
        col = 1

        ws.cell(row=row, column=col, value=factura.numero_factura).border = border
        col += 1

        ws.cell(row=row, column=col, value=factura.fecha_emision.strftime('%d/%m/%Y %H:%M')).border = border
        col += 1

        ws.cell(row=row, column=col, value=factura.nombre_cliente).border = border
        col += 1

        cell = ws.cell(row=row, column=col, value=float(factura.subtotal))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1

        cell = ws.cell(row=row, column=col, value=float(factura.impuesto))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1

        total = Decimal(str(factura.total)) if factura.total else Decimal('0.00')
        cell = ws.cell(row=row, column=col, value=float(total))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1
        total_general += total

        if incluir_venta:
            ws.cell(row=row, column=col, value=factura.venta.id_venta if factura.venta else "—").border = border
            col += 1

        row += 1

    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    summary_row = row + 1
    ws.cell(row=summary_row, column=1, value="TOTAL FACTURAS:").font = Font(bold=True)
    ws.cell(row=summary_row, column=2, value=facturas.count())

    ws.cell(row=summary_row + 1, column=1, value="TOTAL FACTURADO:").font = Font(bold=True)
    ws.cell(row=summary_row + 1, column=2, value=float(total_general))
    ws.cell(row=summary_row + 1, column=2).number_format = '$#,##0.00'

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=facturas_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    wb.save(response)
    return response


# ==================== IMPORTS PARA RESPALDO ====================
from django.contrib.auth.decorators import login_required, permission_required
from django.http import HttpResponse
from django.shortcuts import render
from django.db.models import Sum, F, Q
from decimal import Decimal
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime, timedelta
from django.utils import timezone

# IMPORTS PARA PDF
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_CENTER

from apl_euphoria.models import (
    Venta, Pedido, PagoNuevo, Producto, Compra, Factura,
    Vendedor, Cliente, Proveedor, CategoriaProducto, MarcaCosmetico,
    EstadoPago, metodoPago
)


# ==================== VISTA INDEX ====================

@login_required
@permission_required('apl_euphoria.view_administrador', raise_exception=True)
def respaldo_index(request):
    """Vista principal del módulo de Respaldo y Reportes"""

    # ✅ CORREGIDO: Contar solo pedidos activos
    total_pedidos_locales = Pedido.objects.filter(activo=True).count()
    total_pedidos_web = 0

    # Intentar obtener pedidos del carrito si existe la app
    try:
        from django.apps import apps
        if apps.is_installed('carrito'):
            PedidoCarrito = apps.get_model('carrito', 'PedidoCarrito')
            # Si tu modelo PedidoCarrito también tiene campo 'activo', úsalo
            total_pedidos_web = PedidoCarrito.objects.count()
    except:
        pass

    stats = {
        'total_ventas': Venta.objects.count(),
        'total_pedidos': total_pedidos_locales + total_pedidos_web,  # ✅ Suma de ambos
        'total_pagos': PagoNuevo.objects.count(),
        'total_productos': Producto.objects.count(),
        'total_compras': Compra.objects.count(),
        'total_facturas': Factura.objects.filter(estado='completada').count(),
    }

    context = {'stats': stats}
    return render(request, 'respaldo/respaldo_index.html', context)


# ==================== PAGOS ====================

@login_required
@permission_required('apl_euphoria.view_pagonuevo', raise_exception=True)
def respaldo_pagos(request):
    """Vista para exportar pagos con filtros personalizados - CORREGIDO"""

    pagos = PagoNuevo.objects.all().select_related('venta', 'cliente')

    filtros_aplicados = {}

    # Filtro por estado
    estado = request.GET.get('estado')
    if estado:
        pagos = pagos.filter(estado=estado)
        filtros_aplicados['Estado'] = dict(EstadoPago.choices).get(estado)

    # Filtro por método de pago
    metodo_pago = request.GET.get('metodo_pago')
    if metodo_pago:
        pagos = pagos.filter(metodo_pago=metodo_pago)
        filtros_aplicados['Método'] = dict(metodoPago.choices).get(metodo_pago)

    # Filtro por fecha - MÉTODO CORRECTO
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')

    if fecha_inicio:
        try:
            fecha_inicio_dt = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            pagos = pagos.filter(fecha_pago__gte=fecha_inicio_dt)
            filtros_aplicados['Desde'] = fecha_inicio_dt.strftime('%d/%m/%Y')
        except:
            pass

    if fecha_fin:
        try:
            fecha_fin_dt = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
            pagos = pagos.filter(fecha_pago__lte=fecha_fin_dt)
            filtros_aplicados['Hasta'] = fecha_fin_dt.strftime('%d/%m/%Y')
        except:
            pass

    pagos = pagos.order_by('-fecha_creacion')
    vista_previa = pagos[:10]
    total_registros = pagos.count()

    # Exportar
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_venta = request.GET.get('incluir_venta') == 'on'
        incluir_cliente = request.GET.get('incluir_cliente') == 'on'

        if formato == 'excel':
            return exportar_pagos_excel(pagos, incluir_venta, incluir_cliente, filtros_aplicados)
        elif formato == 'pdf':
            return exportar_pagos_pdf(pagos, incluir_venta, incluir_cliente, filtros_aplicados)

    context = {
        'pagos': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
        'estados': EstadoPago.choices,
        'metodos_pago': metodoPago.choices,
    }

    return render(request, 'respaldo/respaldo_pagos.html', context)


# ==================== PRODUCTOS ====================

@login_required
@permission_required('apl_euphoria.view_producto', raise_exception=True)
def respaldo_productos(request):
    """Vista para exportar productos con filtros personalizados"""

    productos = Producto.objects.all().select_related('categoria', 'marca')

    filtros_aplicados = {}

    estado = request.GET.get('estado')
    if estado:
        productos = productos.filter(estado=estado)
        filtros_aplicados['Estado'] = dict(Producto.ESTADO_CHOICES).get(estado)

    categoria_id = request.GET.get('categoria')
    if categoria_id:
        productos = productos.filter(categoria_id=categoria_id)
        try:
            categoria = CategoriaProducto.objects.get(id_categoria=categoria_id)
            filtros_aplicados['Categoría'] = categoria.nombre
        except:
            pass

    marca_id = request.GET.get('marca')
    if marca_id:
        productos = productos.filter(marca_id=marca_id)
        try:
            marca = MarcaCosmetico.objects.get(id_marca=marca_id)
            filtros_aplicados['Marca'] = marca.nombre
        except:
            pass

    stock = request.GET.get('stock')
    if stock == 'sin_stock':
        productos = productos.filter(cantidades=0)
        filtros_aplicados['Stock'] = 'Sin stock'
    elif stock == 'bajo_stock':
        productos = productos.filter(cantidades__lte=10, cantidades__gt=0)
        filtros_aplicados['Stock'] = 'Bajo stock'
    elif stock == 'con_stock':
        productos = productos.filter(cantidades__gt=10)
        filtros_aplicados['Stock'] = 'Con stock'

    productos = productos.order_by('nombre')
    vista_previa = productos[:10]
    total_registros = productos.count()

    categorias = CategoriaProducto.objects.all().order_by('nombre')
    marcas = MarcaCosmetico.objects.all().order_by('nombre')

    # Exportar
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_categoria = request.GET.get('incluir_categoria') == 'on'
        incluir_marca = request.GET.get('incluir_marca') == 'on'

        if formato == 'excel':
            return exportar_productos_excel(productos, incluir_categoria, incluir_marca, filtros_aplicados)
        elif formato == 'pdf':
            return exportar_productos_pdf(productos, incluir_categoria, incluir_marca, filtros_aplicados)

    context = {
        'productos': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
        'categorias': categorias,
        'marcas': marcas,
        'estados': Producto.ESTADO_CHOICES,
    }

    return render(request, 'respaldo/respaldo_productos.html', context)


# ==================== COMPRAS ====================

@login_required
@permission_required('apl_euphoria.view_compra', raise_exception=True)
def respaldo_compras(request):
    """Vista para exportar compras con filtros personalizados - CORREGIDO"""

    compras = Compra.objects.all().select_related('proveedor', 'producto', 'administrador')

    filtros_aplicados = {}

    estado = request.GET.get('estado')
    if estado:
        compras = compras.filter(estado=estado)
        filtros_aplicados['Estado'] = dict(Compra.ESTADO_CHOICES).get(estado)

    proveedor_id = request.GET.get('proveedor')
    if proveedor_id:
        compras = compras.filter(proveedor_id=proveedor_id)
        try:
            proveedor = Proveedor.objects.get(id_proveedor=proveedor_id)
            filtros_aplicados['Proveedor'] = proveedor.nombre_Empresa
        except:
            pass

    metodo_pago = request.GET.get('metodo_pago')
    if metodo_pago:
        compras = compras.filter(metodo_pago=metodo_pago)
        filtros_aplicados['Método'] = dict(Compra.METODO_PAGO_CHOICES).get(metodo_pago)

    # Filtro por fecha - MÉTODO CORRECTO
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')

    if fecha_inicio:
        try:
            fecha_inicio_dt = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            compras = compras.filter(fecha_compra__gte=fecha_inicio_dt)
            filtros_aplicados['Desde'] = fecha_inicio_dt.strftime('%d/%m/%Y')
        except:
            pass

    if fecha_fin:
        try:
            fecha_fin_dt = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
            compras = compras.filter(fecha_compra__lte=fecha_fin_dt)
            filtros_aplicados['Hasta'] = fecha_fin_dt.strftime('%d/%m/%Y')
        except:
            pass

    compras = compras.order_by('-fecha_compra')
    vista_previa = compras[:10]
    total_registros = compras.count()

    proveedores = Proveedor.objects.all().order_by('nombre_Empresa')

    # Exportar
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_producto = request.GET.get('incluir_producto') == 'on'
        incluir_proveedor = request.GET.get('incluir_proveedor') == 'on'

        if formato == 'excel':
            return exportar_compras_excel(compras, incluir_producto, incluir_proveedor, filtros_aplicados)
        elif formato == 'pdf':
            return exportar_compras_pdf(compras, incluir_producto, incluir_proveedor, filtros_aplicados)

    context = {
        'compras': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
        'proveedores': proveedores,
        'estados': Compra.ESTADO_CHOICES,
        'metodos_pago': Compra.METODO_PAGO_CHOICES,
    }

    return render(request, 'respaldo/respaldo_compras.html', context)





# ==================== FUNCIÓN AUXILIAR ====================

def obtener_fecha_spanish_colombia():
    """Obtiene la fecha actual en español de Colombia"""
    meses = {
        1: 'enero', 2: 'febrero', 3: 'marzo', 4: 'abril',
        5: 'mayo', 6: 'junio', 7: 'julio', 8: 'agosto',
        9: 'septiembre', 10: 'octubre', 11: 'noviembre', 12: 'diciembre'
    }
    ahora = timezone.now()
    return f"{ahora.day} de {meses[ahora.month]} de {ahora.year}"


# ==================== FUNCIONES EXCEL (LAS QUE YA TIENES) ====================
# Aquí van tus funciones Excel que ya tienes funcionando
# exportar_ventas_excel, exportar_pedidos_excel, etc.


# ==================== FUNCIONES PDF (LAS QUE TE FALTAN) ====================

def exportar_ventas_pdf(ventas, incluir_productos, incluir_cliente, incluir_vendedor, filtros):
    """Exporta ventas a PDF"""

    response = HttpResponse(content_type='application/pdf')
    response[
        'Content-Disposition'] = f'attachment; filename=ventas_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'

    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=40,
                            bottomMargin=30)

    elements = []
    styles = getSampleStyleSheet()

    # Título
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B4FA3'),
                                 alignment=TA_CENTER, spaceAfter=10, fontName='Helvetica-Bold')
    elements.append(Paragraph("REPORTE DE VENTAS - EUPHORIA", title_style))

    fecha = obtener_fecha_spanish_colombia()
    subtitle_style = ParagraphStyle('Subtitle', fontSize=11, textColor=colors.HexColor('#555555'), alignment=TA_CENTER,
                                    spaceAfter=20)
    elements.append(Paragraph(f"Reporte generado el {fecha}", subtitle_style))
    elements.append(Spacer(1, 0.2 * inch))

    # Filtros
    if filtros:
        filtros_texto = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        filtros_style = ParagraphStyle('Filtros', parent=styles['Normal'], fontSize=10,
                                       textColor=colors.HexColor('#666666'), alignment=TA_CENTER, spaceAfter=15)
        elements.append(Paragraph(f"<b>Filtros aplicados:</b> {filtros_texto}", filtros_style))

    elements.append(Spacer(1, 0.2 * inch))

    # Tabla
    if ventas.count() > 0:
        headers = ['ID', 'FECHA', 'TIPO', 'ESTADO', 'TOTAL']
        if incluir_vendedor:
            headers.append('VENDEDOR')
        if incluir_cliente:
            headers.append('CLIENTE')

        data = [headers]
        total_recaudado = Decimal('0.00')

        for venta in ventas:
            try:
                row = []
                row.append(str(venta.id_venta)[:10])
                row.append(venta.fecha.strftime("%d/%m/%Y") if venta.fecha else "—")
                row.append("Web" if venta.id_pedido_web else "Presencial")

                estado_map = {'PA': 'Pagado', 'PE': 'Pendiente', 'PC': 'Parcial', 'CA': 'Cancelado'}
                row.append(estado_map.get(venta.estado_pago or '', str(venta.estado_pago or '')[:12]))

                total = Decimal(str(venta.total)) if venta.total else Decimal('0.00')
                row.append(f"${total:,.2f}")
                total_recaudado += total

                if incluir_vendedor:
                    vendedor = "Venta Web" if venta.id_pedido_web else (
                        venta.id_vendedor.nombre_completo[:20] if venta.id_vendedor else "Sin vendedor")
                    row.append(vendedor)

                if incluir_cliente:
                    row.append(venta.id_cliente.nombre_completo[:20] if venta.id_cliente else "Ocasional")

                data.append(row)
            except Exception as e:
                print(f"Error con venta {venta.id_venta}: {e}")
                continue

        col_widths = [0.8 * inch, 1.2 * inch, 1.0 * inch, 1.0 * inch, 1.0 * inch]
        if incluir_vendedor:
            col_widths.append(1.2 * inch)
        if incluir_cliente:
            col_widths.append(1.2 * inch)

        table = Table(data, colWidths=col_widths, repeatRows=1)
        table_style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#DDDDDD")),
            ('BOX', (0, 0), (-1, -1), 1.5, colors.HexColor("#8B4FA3")),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#FAF0FA'), colors.white]),
        ])
        table.setStyle(table_style)
        elements.append(table)

        # Resumen
        elements.append(Spacer(1, 0.4 * inch))
        summary_data = [
            ['RESUMEN DE VENTAS'],
            [f'Total de ventas: {ventas.count()}'],
            [f'Total recaudado: ${total_recaudado:,.2f}']
        ]
        summary_table = Table(summary_data, colWidths=[4.5 * inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ]))
        elements.append(summary_table)

    doc.build(elements)
    return response


def exportar_pedidos_pdf(pedidos, incluir_productos, incluir_cliente, filtros):
    """Exporta pedidos a PDF"""
    response = HttpResponse(content_type='application/pdf')
    response[
        'Content-Disposition'] = f'attachment; filename=pedidos_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=40,
                            bottomMargin=30)

    elements = []
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B4FA3'),
                                 alignment=TA_CENTER, fontName='Helvetica-Bold')
    elements.append(Paragraph("REPORTE DE PEDIDOS - EUPHORIA", title_style))
    elements.append(Spacer(1, 0.2 * inch))

    if pedidos.count() > 0:
        data = [['ID', 'FECHA', 'CLIENTE', 'ESTADO ENVÍO', 'ESTADO PAGO', 'TOTAL']]
        total_monto = Decimal('0.00')

        for pedido in pedidos:
            total = Decimal(str(pedido.total)) if pedido.total else Decimal('0.00')
            total_monto += total
            data.append([
                str(pedido.id_pedido),
                pedido.fecha.strftime("%d/%m/%Y") if pedido.fecha else "—",
                pedido.id_cliente.nombre_completo[:20] if pedido.id_cliente else "—",
                pedido.get_estado_envio_display() if hasattr(pedido, 'get_estado_envio_display') else "—",
                pedido.get_estado_pago_display() if hasattr(pedido, 'get_estado_pago_display') else "—",
                f"${total:,.2f}"
            ])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)

    doc.build(elements)
    return response


def exportar_pagos_pdf(pagos, incluir_venta, incluir_cliente, filtros):
    """Exporta pagos a PDF"""
    response = HttpResponse(content_type='application/pdf')
    response[
        'Content-Disposition'] = f'attachment; filename=pagos_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=40,
                            bottomMargin=30)

    elements = []
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B4FA3'),
                                 alignment=TA_CENTER, fontName='Helvetica-Bold')
    elements.append(Paragraph("REPORTE DE PAGOS - EUPHORIA", title_style))
    elements.append(Spacer(1, 0.2 * inch))

    if pagos.count() > 0:
        data = [['ID', 'FECHA', 'CLIENTE', 'MÉTODO', 'MONTO', 'ESTADO']]
        total_recaudado = Decimal('0.00')

        for pago in pagos:
            monto = Decimal(str(pago.monto_total)) if pago.monto_total else Decimal('0.00')
            total_recaudado += monto
            data.append([
                str(pago.id_pago),
                pago.fecha_pago.strftime("%d/%m/%Y") if pago.fecha_pago else "—",
                pago.cliente.nombre_completo[:20] if pago.cliente else "—",
                pago.get_metodo_pago_display() if hasattr(pago, 'get_metodo_pago_display') else "—",
                f"${monto:,.2f}",
                pago.get_estado_display() if hasattr(pago, 'get_estado_display') else "—"
            ])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)

    doc.build(elements)
    return response


def exportar_productos_pdf(productos, incluir_categoria, incluir_marca, filtros):
    """Exporta productos a PDF"""
    response = HttpResponse(content_type='application/pdf')
    response[
        'Content-Disposition'] = f'attachment; filename=productos_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=40,
                            bottomMargin=30)

    elements = []
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B4FA3'),
                                 alignment=TA_CENTER, fontName='Helvetica-Bold')
    elements.append(Paragraph("REPORTE DE PRODUCTOS - EUPHORIA", title_style))
    elements.append(Spacer(1, 0.2 * inch))

    if productos.count() > 0:
        data = [['ID', 'NOMBRE', 'PRECIO', 'STOCK', 'CATEGORÍA', 'MARCA', 'ESTADO']]

        for producto in productos:
            precio = Decimal(str(producto.precio)) if producto.precio else Decimal('0.00')
            data.append([
                str(producto.id_producto),
                producto.nombre[:25],
                f"${precio:,.2f}",
                str(producto.cantidades),
                producto.categoria.nombre[:15] if producto.categoria else "—",
                producto.marca.nombre[:15] if producto.marca else "—",
                "Activo" if producto.estado == 'A' else "Inactivo"
            ])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)

    doc.build(elements)
    return response


def exportar_compras_pdf(compras, incluir_producto, incluir_proveedor, filtros):
    """Exporta compras a PDF"""
    response = HttpResponse(content_type='application/pdf')
    response[
        'Content-Disposition'] = f'attachment; filename=compras_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=40,
                            bottomMargin=30)

    elements = []
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B4FA3'),
                                 alignment=TA_CENTER, fontName='Helvetica-Bold')
    elements.append(Paragraph("REPORTE DE COMPRAS - EUPHORIA", title_style))
    elements.append(Spacer(1, 0.2 * inch))

    if compras.count() > 0:
        data = [['ID', 'FECHA', 'PROVEEDOR', 'PRODUCTO', 'CANTIDAD', 'PRECIO UNIT.', 'TOTAL']]
        total_invertido = Decimal('0.00')

        for compra in compras:
            precio_unit = Decimal(str(compra.precio_unitario)) if compra.precio_unitario else Decimal('0.00')
            total = precio_unit * compra.cantidad
            total_invertido += total

            data.append([
                str(compra.id_compra),
                compra.fecha_compra.strftime("%d/%m/%Y") if compra.fecha_compra else "—",
                compra.proveedor.nombre_Empresa[:20] if compra.proveedor else "—",
                compra.producto.nombre[:20] if compra.producto else "—",
                str(compra.cantidad),
                f"${precio_unit:,.2f}",
                f"${total:,.2f}"
            ])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)

    doc.build(elements)
    return response


def exportar_facturas_pdf(facturas, incluir_venta, filtros):
    """Exporta facturas a PDF"""
    response = HttpResponse(content_type='application/pdf')
    response[
        'Content-Disposition'] = f'attachment; filename=facturas_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=40,
                            bottomMargin=30)

    elements = []
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B4FA3'),
                                 alignment=TA_CENTER, fontName='Helvetica-Bold')
    elements.append(Paragraph("REPORTE DE FACTURAS - EUPHORIA", title_style))
    elements.append(Spacer(1, 0.2 * inch))

    if facturas.count() > 0:
        data = [['NÚMERO', 'FECHA', 'CLIENTE', 'ESTADO', 'SUBTOTAL', 'TOTAL']]
        total_facturado = Decimal('0.00')

        for factura in facturas:
            subtotal = Decimal(str(factura.subtotal)) if factura.subtotal else Decimal('0.00')
            total = Decimal(str(factura.total)) if factura.total else Decimal('0.00')
            total_facturado += total

            data.append([
                factura.numero_factura,
                factura.fecha_emision.strftime("%d/%m/%Y") if factura.fecha_emision else "—",
                factura.nombre_cliente[:25] if factura.nombre_cliente else "—",
                "Completada",
                f"${subtotal:,.2f}",
                f"${total:,.2f}"
            ])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)

    doc.build(elements)
    return response