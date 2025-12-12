# apl_euphoria/views_export.py
from django.http import HttpResponse
from openpyxl import Workbook
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from apl_euphoria.models import Producto,CategoriaProducto,MarcaCosmetico,Promocion,Compra,Proveedor,Cliente,Administrador,Vendedor,User,Venta
from datetime import datetime


# ====================== EXCEL PRODUCTOS ======================
def exportar_productos_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Productos"

    # Encabezados
    ws.append(["ID", "Nombre", "Precio", "Cantidad", "Categoría", "Marca", "Descripción", "Estado"])

    # Datos
    for pro in Producto.objects.all():
        ws.append([
            pro.id_producto,
            pro.nombre,
            float(pro.precio),
            pro.cantidades,
            pro.categoria.nombre if pro.categoria else "",
            pro.marca.nombre if pro.marca else "",
            pro.descripcion_breve or "",
            "Activo" if pro.estado == "A" else "Inactivo"
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="productos_euphoria.xlsx"'
    wb.save(response)
    return response

# ====================== EXCEL CATEGORIAS ======================
def exportar_CategoriaProducto_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Categoria productos"

    # Encabezados
    ws.append(["ID", "Nombre","Descripción"])

    # Datos
    for C in CategoriaProducto.objects.all():
        ws.append([
            C.id_categoria,
            C.nombre,
            C.descripcion or "",
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="categoria_euphoria.xlsx"'
    wb.save(response)
    return response

# ====================== EXCEL MARCAS ======================
def exportar_MarcaCosmetico_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Marca Cosmeticos"

    # Encabezados
    ws.append(["ID", "Marca","Detalles"])

    # Datos
    for M in MarcaCosmetico.objects.all():
        ws.append([
            M.id_marca,
            M.nombre,
            M.detalles or ""
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="MarcaCosmetico_euphoria.xlsx"'
    wb.save(response)
    return response

# ====================== EXCEL PROMOCIONES ======================
def exportar_promocion_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Promociones"

    # Encabezados
    ws.append(["ID", "Descripción", "Fecha inicio", "Fecha fin", "Descuento", "Producto", "Requisitos", "Estado"])

    # Datos
    for p in Promocion.objects.all():
        ws.append([
            p.id_promocion,
            p.descripcion or"",
            p.fecha_inicio.strftime("%Y-%m-%d %H:%M:%S") if p.fecha_inicio else "",
            p.fecha_fin.strftime("%Y-%m-%d %H:%M:%S") if p.fecha_fin else "",
            float(p.descuento),
            p.producto.nombre if p.producto else "",  # Cambio aquí
            p.requisitos or "",
            p.estado_promocion
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="Promocion_euphoria.xlsx"'
    wb.save(response)
    return response

# ====================== EXCEL COMPRAS======================
def exportar_compra_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Compras"

    # Encabezados
    ws.append(["ID", "Proveedor", "Cantidades", "Precio Unitario","Producto", "Fecha Compra", "Administrador"])

    # Datos
    for co in Compra.objects.all():
        ws.append([
            co.id_compra,
            co.proveedor.id_proveedor if co.proveedor else "",
            co.cantidad,
            float(co.precio_unitario),
            co.producto.nombre if co.producto else "",  # Cambio aquí
            co.fecha_compra.strftime("%Y-%m-%d %H:%M:%S") if co.fecha_compra else "",
            co.administrador.nombre if co.administrador else ""
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="Compra_euphoria.xlsx"'
    wb.save(response)
    return response

# ====================== EXCEL PROVEEDOR ======================
def exportar_proveedor_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Proveedores"

    # Encabezados
    ws.append(["ID", "Nombre Empresa", "Nit", "Representante","Dirección", "Telefono", "Correo", "Ciudad", "Productos/Servicios"])

    # Datos
    for pr in Proveedor.objects.all():
        ws.append([
            pr.id_proveedor,
            pr.nombre_Empresa,
            pr.representante,
            pr.Nit,
            pr.direccion,
            pr.telefono,
            pr.correo,
            pr.ciudad,
            pr.productos_servicios.nombre if pr.productos_servicios else ""  # Cambio aquí

        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="Proveedor_euphoria.xlsx"'
    wb.save(response)
    return response

# ====================== EXCEL CLIENTES ======================
def exportar_cliente_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Clientes"

    # Encabezados
    ws.append(["User","ID cliente","Nombre completo", "Tipo documento", "Numero documento", "Numero telefono", "Fecha registro"])

    # Datos
    for cl in Cliente.objects.all():
        ws.append([
            cl.user.username if cl.user else "",
            cl.id_cliente,
            cl.nombre_completo,
            cl.Tipo_documento,
            cl.numero_documento,
            cl.numero_telefono,
            cl.fecha_registro.strftime("%Y-%m-%d %H:%M:%S") if cl.fecha_registro else "",

        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="Cliente_euphoria.xlsx"'
    wb.save(response)
    return response

# ====================== EXCEL ADMINISTRADOR ======================
def exportar_administrador_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Administradores"

    # Encabezados
    ws.append(["Username","ID administrador","Nombre", "Tipo documento", "Numero documento","Direccion","Telefono"])

    # Datos
    for a in Administrador.objects.all():
        ws.append([
            a.user.username if a.user else "",
            a.id_administrador,
            a.nombre,
            a.tipo_documento,
            a.numero_documento,
            a.direccion,
            a.telefono
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="Administrador_euphoria.xlsx"'
    wb.save(response)
    return response

# ====================== EXCEL VENDEDOR ======================
def exportar_vendedor_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Vendedores"

    # Encabezados
    ws.append(["ID vendedor","Nombre completo", "Tipo documento", "Numero documento","Direccion","Telefono","Estado"])

    # Datos
    for v in Vendedor.objects.all():
        ws.append([
            v.id_vendedor,
            v.nombre_completo,
            v.tipo_documento,
            v.numero_documento,
            v.direccion,
            v.telefono,
            dict(v.ESTADOV_CHOICES).get(v.estado, 'Desconocido')
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="Vendedor_euphoria.xlsx"'
    wb.save(response)
    return response

# ====================== EXCEL USUARIO ======================
def exportar_usuarios_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Usuarios"

    # Encabezados
    headers = ["ID Usuario","Username","Email","Nombre Completo","Rol Asignado","Estado","Fecha Registro","Último Login"]
    ws.append(headers)

    # Obtener todos los usuarios
    usuarios = User.objects.prefetch_related(
         'cliente', 'vendedor', 'administrador'
    ).all()

    for user in usuarios:
        # Determinar rol real basado en modelos relacionados
        rol_real = "DESCONOCIDO"

        # Verificar todos los modelos posibles
        if hasattr(user, 'vendedor') and user.vendedor:
            rol_real = "Vendedor"
        elif hasattr(user, 'cliente') and user.cliente:
            rol_real = "Cliente"

        elif hasattr(user, 'administrador') and user.administrador:
            rol_real = "Administrador"

        ws.append([
            user.id,
            user.username,
            user.email or "",
            user.get_full_name() or "",
            rol_real,
            "Activo" if user.is_active else "Inactivo",
            user.date_joined.strftime("%Y-%m-%d"),
            user.last_login.strftime("%Y-%m-%d %H:%M") if user.last_login else "Nunca"
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="usuarios_roles_reales.xlsx"'
    wb.save(response)
    return response

# ====================== EXCEL VENTA ======================
def exportar_ventas_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Ventas"

    # Encabezados según tu tabla
    headers = [
        "ID Venta",
        "Fecha",
        "Vendedor",
        "ID Vendedor",
        "Cliente",
        "Email Cliente",
        "Método de Pago",
        "Tipo de Venta",  # Nueva columna
        "Estado de Pago",
        "Total",
        "Fecha Exportación"
    ]
    ws.append(headers)

    # Obtener ventas con todas las relaciones necesarias
    ventas = Venta.objects.select_related(
        'id_vendedor',
        'id_cliente',
        'id_cliente__user',
        'id_pedido',
        'id_pedido_web'
    ).prefetch_related('detalles').all()

    for venta in ventas:
        # Información del vendedor
        vendedor_nombre = "Sin vendedor"
        vendedor_id = ""
        if venta.id_vendedor:
            vendedor_nombre = venta.id_vendedor.nombre_completo
            vendedor_id = venta.id_vendedor.id_vendedor

        # Información del cliente
        cliente_nombre = "Sin cliente"
        cliente_email = "Sin email"

        if venta.id_cliente:
            # Nombre del cliente
            if venta.id_cliente.nombre_completo:
                cliente_nombre = venta.id_cliente.nombre_completo
            elif venta.id_cliente.user.get_full_name():
                cliente_nombre = venta.id_cliente.user.get_full_name()
            else:
                cliente_nombre = "Cliente sin nombre"

            # Email del cliente
            if venta.id_cliente.user.email:
                cliente_email = venta.id_cliente.user.email
            else:
                cliente_email = "Sin email"

        # Determinar TIPO DE VENTA
        tipo_venta = "VENTA LOCAL"  # Por defecto

        if venta.id_pedido_web:
            tipo_venta = "PEDIDO WEB"
        elif venta.id_pedido:
            tipo_venta = "PEDIDO LOCAL"
        # Si no tiene ni pedido local ni web, es VENTA DIRECTA (LOCAL)

        # Estado de pago legible
        estado_pago_dict = dict(Venta.ESTADO_PAGO_CHOICES)
        estado_pago = estado_pago_dict.get(venta.estado_pago, 'Desconocido')

        # Método de pago (usando choices de MetodoPago si existe)
        if hasattr(venta, 'get_metodo_pago_display') and venta.metodo_pago:
            metodo_pago = venta.get_metodo_pago_display()
        else:
            # Si no hay choices definidos, usar el valor directamente
            metodo_pago = venta.metodo_pago or "No especificado"

        ws.append([
            venta.id_venta,
            venta.fecha.strftime("%d/%m/%Y") if venta.fecha else "",
            vendedor_nombre,
            vendedor_id,
            cliente_nombre,
            cliente_email,
            metodo_pago,
            tipo_venta,
            estado_pago,
            f"${float(venta.total):,.2f}" if venta.total else "$0.00",
            datetime.now().strftime("%d/%m/%Y %H:%M")
        ])

    # Ajustar anchos de columna automáticamente
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                cell_length = len(str(cell.value))
                if cell_length > max_length:
                    max_length = cell_length
            except:
                pass
        adjusted_width = min(max_length + 2, 30)
        ws.column_dimensions[column_letter].width = adjusted_width

    # Aplicar formato de moneda a la columna Total
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=10, max_col=10):
        for cell in row:
            cell.number_format = '"$"#,##0.00'

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="ventas_euphoria.xlsx"'
    wb.save(response)
    return response

# ====================== PDF ======================
def exportar_productos_pdf(request):
    # Crear respuesta HTTP
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="productos_euphoria.pdf"'

    # Documento en horizontal
    doc = SimpleDocTemplate(
        response,
        pagesize=landscape(A4),
        rightMargin=30, leftMargin=30,
        topMargin=40, bottomMargin=30
    )

    elements = []
    styles = getSampleStyleSheet()

    # Título principal
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=22,
        textColor=colors.HexColor('#8B4789'),
        spaceAfter=8,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    elements.append(Paragraph("<b>LISTA DE PRODUCTOS - EUPHORIA</b>", title_style))

    # Subtítulo con fecha
    subtitle_style = ParagraphStyle(
        'CustomSubtitle',
        parent=styles['Normal'],
        fontSize=11,
        textColor=colors.HexColor('#6B6B6B'),
        spaceAfter=20,
        alignment=TA_CENTER
    )
    fecha = datetime.now().strftime("%d de %M de %Y - %H:%M")
    elements.append(Paragraph(f"Reporte generado el {fecha}", subtitle_style))
    elements.append(Spacer(1, 0.2 * inch))

    # Datos de la tabla
    data = [['ID', 'Nombre', 'Precio', 'Cantidad', 'Categoría', 'Marca', 'Descripción', 'Estado']]
    productos = Producto.objects.all()

    for p in productos:
        descripcion = (p.descripcion_breve[:40] + '...') if p.descripcion_breve and len(p.descripcion_breve) > 40 else (p.descripcion_breve or '-')
        data.append([
            str(p.id_producto),
            p.nombre[:30],
            f"${float(p.precio):,.2f}",
            str(p.cantidades),
            str(p.categoria)[:20] if p.categoria else '-',
            str(p.marca)[:20] if p.marca else '-',
            descripcion,
            'Activo' if p.estado == 'A' else 'Inactivo'
        ])


    # Generar PDF
    doc.build(elements)
    return response



# apl_euphoria/views_export.py
# EXPORTAR PRODUCTOS A EXCEL Y PDF - 100% FUNCIONAL Y ELEGANTE





# ====================== EXPORTAR A PDF (DISEÑO PROFESIONAL) ======================
def exportar_productos_pdf(request):
    # Crear respuesta HTTP
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="productos_euphoria.pdf"'

    # Documento en horizontal (más espacio para columnas)
    doc = SimpleDocTemplate(
        response,
        pagesize=landscape(A4),
        rightMargin=30, leftMargin=30,
        topMargin=40, bottomMargin=30
    )

    # Contenedor de elementos
    elements = []
    styles = getSampleStyleSheet()

    # Título principal
    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#8B4789'),
        alignment=TA_CENTER,
        spaceAfter=10,
        fontName='Helvetica-Bold'
    )
    elements.append(Paragraph("LISTA DE PRODUCTOS - EUPHORIA", title_style))

    # Subtítulo con fecha
    fecha = datetime.now().strftime("%d de %B de %Y - %H:%M")
    subtitle_style = ParagraphStyle(
        'Subtitle',
        fontSize=11,
        textColor=colors.HexColor('#555555'),
        alignment=TA_CENTER,
        spaceAfter=20
    )
    elements.append(Paragraph(f"Reporte generado el {fecha}", subtitle_style))
    elements.append(Spacer(1, 0.2 * inch))

    # Preparar datos de la tabla
    data = [['ID', 'Nombre', 'Precio', 'Cantidad', 'Categoría', 'Marca', 'Descripción', 'Estado']]
    productos = Producto.objects.all()

    for p in productos:
        descripcion = (p.descripcion_breve[:45] + '...') if p.descripcion_breve and len(p.descripcion_breve) > 45 else (p.descripcion_breve or '-')
        data.append([
            str(p.id_producto),
            p.nombre[:32],
            f"${float(p.precio):,.2f}",
            str(p.cantidades),
            str(p.categoria)[:20] if p.categoria else '-',
            str(p.marca)[:20] if p.marca else '-',
            descripcion,
            'Activo' if p.estado == 'A' else 'Inactivo'
        ])

    # Anchos de columnas optimizados
    col_widths = [
        0.6*inch,  # ID
        2.0*inch,  # Nombre
        1.0*inch,  # Precio
        0.8*inch,  # Cantidad
        1.4*inch,  # Categoría
        1.4*inch,  # Marca
        2.3*inch,  # Descripción
        0.9*inch   # Estado
    ]

    # Crear tabla
    table = Table(data, colWidths=col_widths, repeatRows=1)

    # Estilo profesional y elegante
    table_style = TableStyle([
        # Encabezado
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4789")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),

        # Celdas de datos
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#DDDDDD")),
        ('BOX', (0, 0), (-1, -1), 1.5, colors.HexColor("#8B4789")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#FAF0FA'), colors.white]),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
    ])

    # Resaltar productos inactivos
    for i, p in enumerate(productos, start=1):
        if p.estado == 'I':
            table_style.add('TEXTCOLOR', (7, i), (7, i), colors.HexColor("#C62828"))  # Rojo
            table_style.add('FONTNAME', (7, i), (7, i), 'Helvetica-Bold')
            table_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor("#FFF5F5"))  # Fondo rojo claro

    table.setStyle(table_style)
    elements.append(table)

    # === RESUMEN FINAL ===
    elements.append(Spacer(1, 0.4 * inch))
    total = productos.count()
    activos = productos.filter(estado='A').count()
    inactivos = total - activos
    stock_total = sum(p.cantidades for p in productos)

    summary_data = [
        ['RESUMEN DEL INVENTARIO'],
        [f'Total de productos: {total}'],
        [f'Productos activos: {activos}'],
        [f'Productos inactivos: {inactivos}'],
        [f'Stock total: {stock_total} unidades'],
    ]

    summary_table = Table(summary_data, colWidths=[5 * inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4789")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor("#FAF0FA")),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('BOX', (0, 0), (-1, -1), 1.5, colors.HexColor("#8B4789")),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(summary_table)

    # === PIE DE PÁGINA ===
    elements.append(Spacer(1, 0.3 * inch))
    footer = Paragraph(
        "© Euphoria - Sistema de Gestión de Belleza | Reporte generado automáticamente",
        ParagraphStyle(name='Footer', fontSize=9, textColor=colors.grey, alignment=TA_CENTER)
    )
    elements.append(footer)

    # === GENERAR EL PDF ===
    doc.build(elements)
    return response