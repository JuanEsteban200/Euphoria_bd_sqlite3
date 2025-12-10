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
from apl_euphoria.models import Producto
from datetime import datetime


# ====================== EXCEL ======================
def exportar_productos_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Productos"

    # Encabezados
    ws.append(["ID", "Nombre", "Precio", "Cantidad", "Categoría", "Marca", "Descripción", "Estado"])

    # Datos
    for p in Producto.objects.all():
        ws.append([
            p.id_producto,
            p.nombre,
            float(p.precio),
            p.cantidades,
            p.categoria.nombre if p.categoria else "",
            p.marca.nombre if p.marca else "",
            p.descripcion_breve or "",
            "Activo" if p.estado == "A" else "Inactivo"
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="productos_euphoria.xlsx"'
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

from django.http import HttpResponse
from openpyxl import Workbook
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from apl_euphoria.models import Producto
from datetime import datetime


# ====================== EXPORTAR A EXCEL ======================
def exportar_productos_excel(request):
    # Crear libro y hoja
    wb = Workbook()
    ws = wb.active
    ws.title = "Productos"

    # Encabezados
    ws.append(["ID", "Nombre", "Precio", "Cantidad", "Categoría", "Marca", "Descripción", "Estado"])

    # Datos de productos
    for p in Producto.objects.all():
        ws.append([
            p.id_producto,
            p.nombre,
            float(p.precio),
            p.cantidades,
            p.categoria.nombre if p.categoria else "Sin categoría",
            p.marca.nombre if p.marca else "Sin marca",
            p.descripcion_breve or "Sin descripción",
            "Activo" if p.estado == "A" else "Inactivo"
        ])

    # Respuesta HTTP con archivo Excel
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response['Content-Disposition'] = 'attachment; filename="productos_euphoria.xlsx"'
    wb.save(response)
    return response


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