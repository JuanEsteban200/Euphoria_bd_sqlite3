from django.db.models import Count,Sum
from django.utils import timezone
from django.db.models.functions import TruncMonth
from datetime import timedelta
from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from apl_euphoria.models import *
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.units import inch
import os

# --- DASHBOARD ---
def dashboard(request):
    # Estado legible del pedido (solo si existe)
    estado_pedido_legible = None
    if 'ultimo_pedido' in locals() and ultimo_pedido:
        try:
            estado_pedido_legible = dict(Pedido.ESTADO_CHOICES).get(ultimo_pedido.estado, 'No disponible')
        except Exception:
            estado_pedido_legible = 'No disponible'

    # Estado legible del pago de la última venta (solo si existe)
    estado_pago_venta_legible = None
    if 'ultima_venta' in locals() and ultima_venta:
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
    total_pedidos = Pedido.objects.count()

    # Últimos registros
    ultimo_cliente = Cliente.objects.order_by('-id_cliente').first()
    ultimo_producto = Producto.objects.order_by('-id_producto').first()
    ultima_venta = Venta.objects.order_by('-id_venta').first()
    ultimo_pedido = Pedido.objects.order_by('-id_pedido').first()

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

    # Estado de pago del último pedido (si tiene venta asociada)
    estado_pago_pedido = None
    if ultimo_pedido:
        venta_pedido = Venta.objects.filter(id_pedido=ultimo_pedido).first()
        if venta_pedido:
            pagos = venta_pedido.pagos.all()
            if pagos.exists():
                estado_pago_pedido = pagos.last().get_estado_display()
            else:
                estado_pago_pedido = 'Sin pagos registrados'
        else:
            estado_pago_pedido = 'No asociado a venta'

    # Productos más vendidos (por cantidad en DetalleVenta)
    productos_mas_vendidos = (
        DetalleVenta.objects.values('producto__nombre')
        .annotate(cantidad=models.Sum('cantidad'))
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
    color_morado_header = colors.HexColor("#8B4789")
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

    # HEADER CON LOGO
    logo_path = os.path.join('apl_euphoria', 'static', 'img-pagina', 'logo index.png')
    logo_displayed = False
    
    possible_paths = [
        logo_path,
        os.path.join('static', 'img-pagina', 'logo index.png'),
        os.path.join('apl_euphoria', 'static', 'img-pagina', 'logo index.png'),
        os.path.join('static', 'img-pagina', 'logo index.png'),
    ]
    
    for logo_path in possible_paths:
        if os.path.exists(logo_path):
            try:
                img = Image(logo_path, width=200, height=65)
                img.hAlign = 'CENTER'
                elements.append(img)
                elements.append(Spacer(1, 8))
                logo_displayed = True
                break
            except:
                continue
    
    if not logo_displayed:
        elements.append(Paragraph("EUPHORIA", style_factura_title))
        elements.append(Spacer(1, 8))
    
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
    elements.append(Table([['']], colWidths=[500], style=[
        ('LINEABOVE', (0,0), (0,0), 1, color_borde),
    ]))
    elements.append(Spacer(1, 12))
    
    # DATOS DE LA VENTA
    elements.append(Paragraph("DATOS DE LA VENTA", style_section_title))
    elements.append(Spacer(1, 4))
    
    fecha_vencimiento = (venta.fecha + timedelta(days=30)).strftime('%d/%m/%Y')
    vendedor_nombre = venta.id_vendedor.nombre if venta.id_vendedor else 'mariana'
    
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
    
    cliente_nombre = venta.id_cliente.nombre if venta.id_cliente else "jose gomez"
    cliente_email = venta.id_cliente.correo if venta.id_cliente else "jose@jhjsad"
    
    
    if venta.id_cliente:
        if hasattr(venta.id_cliente, 'telefono') and venta.id_cliente.telefono:
            cliente_telefono = venta.id_cliente.telefono
        else:
            cliente_telefono = "[Teléfono del cliente]"
    else:
        cliente_telefono = "[Teléfono del cliente]"
    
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
    
    productos_table = Table(productos_data, colWidths=[90, 140, 70, 100, 100])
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
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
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

# Create your views here.
# productos
# def Productos(request):
#     return render(request, 'productos.html')

# # administrador
# def Administrador(request):
#     return render(request, 'administrador.html')
# #compras
# def Compras(request):
#     return render(request, 'compras.html')
# # ventas
# def Ventas(request):
#     return render(request, 'ventas.html')
# #vendedor
# def Vendedor(request):
#     return render(request, 'vendedor.html')

# # clientes
# def Clientes(request):
#     clientes =  {
#         'client': Cliente.objects.all()
#         } 
#     return render(request,'clientes.html', {'cliente': clientes})

# #proveedor
# def Proveedor(request):
#     return render(request,'proveedores.html')

# #pedido
# def Pedido(request):
#     return render(request,'pedidos.html')

# #pago
# def Pago(request):
#     return render(request,'pagos.html')

# #factura
# def Factura(request):
#     return render(request,'factura.html')

# #detallepedido
# def DetallePedido(request):
#     return render(request,'detallepedido.html')
# #pqr
# def Pqr(request):
#     return render(request,'pqr.html')
# def vista1(request):
#     return HttpResponse("esta es mi primera vista")
# #marca cosmeticos
# def Marcacosmeticos(request):
#     return render(request,'marcacosmeticos.html')

# def vista2(request):
#     persona = {
#         'nombre': 'Edward',
#         'edad': 30,
#         'correo': 'edward@example.com'
#     }
#     return HttpResponse(persona)

# def vista3(request):
#     return render(request, 'index.html')
# #Categoria
# def Categoria(request):
#     return render(request,'Categoria.html')

def index(request):
    return render(request, 'Pagina_Ventas/Pagina-Ventas.html')

def gestion(request):
    return render(request, 'pagina_ventas/home.html')

#--------------------------------------------------------
def login(request):
    return render(request, 'Pagina_ventas/login.html')

def productos(request):
    return render(request,'Pagina_ventas/productos.html')

def ubicacion(request):
    return render(request,'Pagina_ventas/ubicacion.html')

def comentario_view(request):
    return render(request, 'Pagina_ventas/comentarios.html')