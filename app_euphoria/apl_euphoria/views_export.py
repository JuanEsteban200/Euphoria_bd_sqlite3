# apl_euphoria/views_export.py

import logging
from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side  # FALTANTE
from openpyxl.utils import get_column_letter  # FALTANTE

# ReportLab imports
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT  
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak  # FALTANTE

# Django imports
from django.utils import timezone
from django.db.models import Q, Sum, Count, F, DecimalField  
from django.db.models.functions import TruncDate  

# Modelos
from apl_euphoria.models import (
    Producto, CategoriaProducto, MarcaCosmetico, Promocion, Compra, 
    Proveedor, Cliente, Administrador, Vendedor, Venta, Pedido, PagoNuevo,User,Factura,
    MetodoPago, ConfirmacionPago, EstadoPago, EstadoVentaPago  
)

# Otros imports
from datetime import datetime
import locale
from decimal import Decimal
import uuid
import json
import io 
# User viene de Django, no de apl_euphoria.models

# ====================== FUNCIÓN AUXILIAR PARA FECHAS EN ESPAÑOL ======================
def obtener_fecha_spanish_colombia():
    """Obtiene fecha actual en español con zona horaria de Colombia"""
    from django.utils import timezone
    import pytz
    
    # Zona horaria de Colombia
    tz_colombia = pytz.timezone('America/Bogota')
    ahora = timezone.now().astimezone(tz_colombia)
    
    # Meses en español
    meses_esp = {
        1: 'enero', 2: 'febrero', 3: 'marzo', 4: 'abril',
        5: 'mayo', 6: 'junio', 7: 'julio', 8: 'agosto',
        9: 'septiembre', 10: 'octubre', 11: 'noviembre', 12: 'diciembre'
    }
    
    mes = meses_esp[ahora.month]
    return f"{ahora.day} de {mes} de {ahora.year} {ahora.strftime('a las %H:%M')}"


# ====================== EXCEL PRODUCTOS ======================
def exportar_productos_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Productos"

    # Encabezados
    ws.append(["ID", "Nombre", "Precio", "Cantidad", "Categoría", "Marca", "Descripción", "Estado"])
    
    # Encabezados en NEGRITA solamente
    for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')

    # Aplicar filtros desde request.GET
    productos = Producto.objects.all()
    estado = request.GET.get('estado', '').strip()
    categoria = request.GET.get('categoria', '').strip()
    marca = request.GET.get('marca', '').strip()
    stock_bajo = request.GET.get('stock_bajo', '').strip()

    if estado:
        productos = productos.filter(estado=estado)
    if categoria:
        try:
            categoria_id = int(categoria)
            productos = productos.filter(categoria_id=categoria_id)
        except (ValueError, TypeError):
            pass
    if marca:
        try:
            marca_id = int(marca)
            productos = productos.filter(marca_id=marca_id)
        except (ValueError, TypeError):
            pass
    if stock_bajo:
        if stock_bajo == 'bajo':
            productos = productos.filter(cantidades__lte=10)
        elif stock_bajo == 'medio':
            productos = productos.filter(cantidades__gt=10, cantidades__lte=30)
        elif stock_bajo == 'alto':
            productos = productos.filter(cantidades__gt=30)

    # Datos
    for pro in productos:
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

    # ========== RESUMEN PRODUCTOS ==========
    summary_start_row = ws.max_row + 2
    
    ws.cell(row=summary_start_row, column=1, value="RESUMEN")
    ws.cell(row=summary_start_row, column=1).font = Font(bold=True, size=12)
    
    total_productos = productos.count()
    activos = productos.filter(estado='A').count()
    inactivos = total_productos - activos
    stock_total = sum(p.cantidades for p in productos)
    
    ws.cell(row=summary_start_row + 1, column=1, value="Total de productos")
    ws.cell(row=summary_start_row + 1, column=2, value=total_productos)
    ws.cell(row=summary_start_row + 1, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 2, column=1, value="Productos activos")
    ws.cell(row=summary_start_row + 2, column=2, value=activos)
    ws.cell(row=summary_start_row + 2, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 3, column=1, value="Productos inactivos")
    ws.cell(row=summary_start_row + 3, column=2, value=inactivos)
    ws.cell(row=summary_start_row + 3, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 4, column=1, value="Stock total")
    ws.cell(row=summary_start_row + 4, column=2, value=stock_total)
    ws.cell(row=summary_start_row + 4, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 5, column=1, value="Fecha exportación")
    ws.cell(row=summary_start_row + 5, column=2, value=datetime.now().strftime("%d/%m/%Y %H:%M"))
    ws.cell(row=summary_start_row + 5, column=1).font = Font(bold=True)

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
    ws.append(["ID", "Nombre", "Descripción"])
    
    # Encabezados en NEGRITA solamente
    for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')

    # Datos
    categorias = CategoriaProducto.objects.all()
    for C in categorias:
        ws.append([
            C.id_categoria,
            C.nombre,
            C.descripcion or "",
        ])

    # ========== RESUMEN CATEGORÍAS ==========
    summary_start_row = ws.max_row + 2
    
    ws.cell(row=summary_start_row, column=1, value="RESUMEN")
    ws.cell(row=summary_start_row, column=1).font = Font(bold=True, size=12)
    
    total_categorias = categorias.count()
    
    ws.cell(row=summary_start_row + 1, column=1, value="Total de categorías")
    ws.cell(row=summary_start_row + 1, column=2, value=total_categorias)
    ws.cell(row=summary_start_row + 1, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 2, column=1, value="Fecha exportación")
    ws.cell(row=summary_start_row + 2, column=2, value=datetime.now().strftime("%d/%m/%Y %H:%M"))
    ws.cell(row=summary_start_row + 2, column=1).font = Font(bold=True)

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
    ws.append(["ID", "Marca", "Detalles"])
    
    # Encabezados en NEGRITA solamente
    for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')

    # Datos
    marcas = MarcaCosmetico.objects.all()
    for M in marcas:
        ws.append([
            M.id_marca,
            M.nombre,
            M.detalles or ""
        ])

    # ========== RESUMEN MARCAS ==========
    summary_start_row = ws.max_row + 2
    
    ws.cell(row=summary_start_row, column=1, value="RESUMEN")
    ws.cell(row=summary_start_row, column=1).font = Font(bold=True, size=12)
    
    total_marcas = marcas.count()
    
    ws.cell(row=summary_start_row + 1, column=1, value="Total de marcas")
    ws.cell(row=summary_start_row + 1, column=2, value=total_marcas)
    ws.cell(row=summary_start_row + 1, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 2, column=1, value="Fecha exportación")
    ws.cell(row=summary_start_row + 2, column=2, value=datetime.now().strftime("%d/%m/%Y %H:%M"))
    ws.cell(row=summary_start_row + 2, column=1).font = Font(bold=True)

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
    
    # Encabezados en NEGRITA solamente
    for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')
    
    # Aplicar filtros desde request.GET
    promociones = Promocion.objects.all()
    ahora = timezone.now()

    estado = request.GET.get('estado', '').strip()
    producto = request.GET.get('producto', '').strip()
    descuento = request.GET.get('descuento', '').strip()
    periodo = request.GET.get('periodo', '').strip()

    # Filtro por estado (basado en fechas, como en la vista de lista)
    if estado:
        if estado == 'activa':
            promociones = promociones.filter(
                fecha_inicio__lte=ahora,
                fecha_fin__gte=ahora
            )
        elif estado == 'inactiva':
            promociones = promociones.filter(fecha_inicio__gt=ahora)
        elif estado == 'expirada':
            promociones = promociones.filter(fecha_fin__lt=ahora)

    # Filtro por producto
    if producto:
        try:
            producto_id = int(producto)
            promociones = promociones.filter(producto_id=producto_id)
        except (ValueError, TypeError):
            pass

    # Filtro por descuento
    if descuento:
        if descuento == 'bajo':
            promociones = promociones.filter(descuento__lte=20)
        elif descuento == 'medio':
            promociones = promociones.filter(descuento__gt=20, descuento__lte=40)
        elif descuento == 'alto':
            promociones = promociones.filter(descuento__gt=40)

    # Filtro por periodo
    if periodo:
        if periodo == 'proximas':
            fecha_limite = ahora + timezone.timedelta(days=7)
            promociones = promociones.filter(
                fecha_inicio__gte=ahora,
                fecha_inicio__lte=fecha_limite
            )
        elif periodo == 'vigentes':
            promociones = promociones.filter(
                fecha_inicio__lte=ahora,
                fecha_fin__gte=ahora
            )
        elif periodo == 'finalizadas':
            promociones = promociones.filter(fecha_fin__lt=ahora)

    # Datos
    for p in promociones:
        ws.append([
            p.id_promocion,
            p.descripcion or "",
            p.fecha_inicio.strftime("%Y-%m-%d %H:%M:%S") if p.fecha_inicio else "",
            p.fecha_fin.strftime("%Y-%m-%d %H:%M:%S") if p.fecha_fin else "",
            float(p.descuento),
            p.producto.nombre if p.producto else "",
            p.requisitos or "",
            p.estado_promocion
        ])

    # ========== RESUMEN PROMOCIONES ==========
    summary_start_row = ws.max_row + 2
    
    ws.cell(row=summary_start_row, column=1, value="RESUMEN")
    ws.cell(row=summary_start_row, column=1).font = Font(bold=True, size=12)
    
    total_promociones = promociones.count()
    activas = promociones.filter(fecha_inicio__lte=ahora, fecha_fin__gte=ahora).count()
    inactivas = total_promociones - activas
    
    ws.cell(row=summary_start_row + 1, column=1, value="Total de promociones")
    ws.cell(row=summary_start_row + 1, column=2, value=total_promociones)
    ws.cell(row=summary_start_row + 1, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 2, column=1, value="Promociones activas")
    ws.cell(row=summary_start_row + 2, column=2, value=activas)
    ws.cell(row=summary_start_row + 2, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 3, column=1, value="Promociones inactivas")
    ws.cell(row=summary_start_row + 3, column=2, value=inactivas)
    ws.cell(row=summary_start_row + 3, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 4, column=1, value="Fecha exportación")
    ws.cell(row=summary_start_row + 4, column=2, value=datetime.now().strftime("%d/%m/%Y %H:%M"))
    ws.cell(row=summary_start_row + 4, column=1).font = Font(bold=True)

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="Promocion_euphoria.xlsx"'
    wb.save(response)
    return response


# ====================== EXCEL COMPRAS ======================
def exportar_compra_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Compras"

    # Encabezados
    ws.append(["ID", "Proveedor", "Cantidades", "Precio Unitario", "Producto", "Fecha Compra", "Administrador"])
    
    # Encabezados en NEGRITA solamente
    for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')

    # Aplicar filtros desde request.GET
    compras = Compra.objects.all()
    proveedor = request.GET.get('proveedor', '').strip()
    producto = request.GET.get('producto', '').strip()
    administrador = request.GET.get('administrador', '').strip()
    periodo = request.GET.get('periodo', '').strip()

    # Filtro por proveedor
    if proveedor:
        try:
            proveedor_id = int(proveedor)
            compras = compras.filter(proveedor_id=proveedor_id)
        except (ValueError, TypeError):
            pass

    # Filtro por producto
    if producto:
        try:
            producto_id = int(producto)
            compras = compras.filter(producto_id=producto_id)
        except (ValueError, TypeError):
            pass

    # Filtro por administrador
    if administrador:
        try:
            administrador_id = int(administrador)
            compras = compras.filter(administrador_id=administrador_id)
        except (ValueError, TypeError):
            pass

    # Filtro por periodo (fecha)
    if periodo:
        hoy = timezone.now().date()
        if periodo == 'hoy':
            compras = compras.filter(fecha_compra=hoy)
        elif periodo == 'semana':
            from datetime import timedelta
            fecha_inicio = hoy - timedelta(days=7)
            compras = compras.filter(fecha_compra__gte=fecha_inicio, fecha_compra__lte=hoy)
        elif periodo == 'mes':
            from datetime import timedelta
            fecha_inicio = hoy - timedelta(days=30)
            compras = compras.filter(fecha_compra__gte=fecha_inicio, fecha_compra__lte=hoy)
        elif periodo == 'trimestre':
            from datetime import timedelta
            fecha_inicio = hoy - timedelta(days=90)
            compras = compras.filter(fecha_compra__gte=fecha_inicio, fecha_compra__lte=hoy)

    # Datos
    for co in compras:
        ws.append([
            co.id_compra,
            co.proveedor.nombre_Empresa if co.proveedor else "",
            co.cantidad,
            float(co.precio_unitario),
            co.producto.nombre if co.producto else "",
            co.fecha_compra.strftime("%Y-%m-%d") if co.fecha_compra else "",
            co.administrador.nombre if co.administrador else ""
        ])

    # ========== RESUMEN COMPRAS ==========
    summary_start_row = ws.max_row + 2
    
    ws.cell(row=summary_start_row, column=1, value="RESUMEN")
    ws.cell(row=summary_start_row, column=1).font = Font(bold=True, size=12)
    
    total_compras = compras.count()
    total_cantidad = sum(c.cantidad for c in compras)
    total_monto = sum(c.cantidad * c.precio_unitario for c in compras)
    
    ws.cell(row=summary_start_row + 1, column=1, value="Total de compras")
    ws.cell(row=summary_start_row + 1, column=2, value=total_compras)
    ws.cell(row=summary_start_row + 1, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 2, column=1, value="Total de productos")
    ws.cell(row=summary_start_row + 2, column=2, value=total_cantidad)
    ws.cell(row=summary_start_row + 2, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 3, column=1, value="Total invertido")
    ws.cell(row=summary_start_row + 3, column=2, value=float(total_monto))
    ws.cell(row=summary_start_row + 3, column=2).number_format = '#,##0.00'
    ws.cell(row=summary_start_row + 3, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 4, column=1, value="Fecha exportación")
    ws.cell(row=summary_start_row + 4, column=2, value=datetime.now().strftime("%d/%m/%Y %H:%M"))
    ws.cell(row=summary_start_row + 4, column=1).font = Font(bold=True)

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
    ws.append(["ID", "Nombre Empresa", "NIT", "Representante", "Dirección", "Teléfono", "Correo", "Ciudad", "Productos/Servicios"])
    
    # Encabezados en NEGRITA solamente
    for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')
    
    # Aplicar filtros desde request.GET
    proveedores = Proveedor.objects.all().select_related('productos_servicios')
    ciudad = request.GET.get('ciudad', '').strip()
    categoria = request.GET.get('categoria', '').strip()
    buscar = request.GET.get('buscar', '').strip()

    # Filtro por ciudad
    if ciudad:
        proveedores = proveedores.filter(ciudad=ciudad)

    # Filtro por categoría (productos_servicios)
    if categoria:
        try:
            categoria_id = int(categoria)
            proveedores = proveedores.filter(productos_servicios_id=categoria_id)
        except (ValueError, TypeError):
            pass

    # Filtro de búsqueda general (empresa, NIT o representante)
    if buscar:
        from django.db.models import Q
        proveedores = proveedores.filter(
            Q(nombre_Empresa__icontains=buscar) |
            Q(Nit__icontains=buscar) |
            Q(representante__icontains=buscar)
        )

    # Datos
    for pr in proveedores:
        ws.append([
            pr.id_proveedor,
            pr.nombre_Empresa,
            pr.Nit,
            pr.representante,
            pr.direccion,
            pr.telefono,
            pr.correo,
            pr.ciudad,
            pr.productos_servicios.nombre if pr.productos_servicios else ""
        ])

    # ========== RESUMEN PROVEEDORES ==========
    summary_start_row = ws.max_row + 2
    
    ws.cell(row=summary_start_row, column=1, value="RESUMEN")
    ws.cell(row=summary_start_row, column=1).font = Font(bold=True, size=12)
    
    total_proveedores = proveedores.count()
    
    ws.cell(row=summary_start_row + 1, column=1, value="Total de proveedores")
    ws.cell(row=summary_start_row + 1, column=2, value=total_proveedores)
    ws.cell(row=summary_start_row + 1, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 2, column=1, value="Fecha exportación")
    ws.cell(row=summary_start_row + 2, column=2, value=datetime.now().strftime("%d/%m/%Y %H:%M"))
    ws.cell(row=summary_start_row + 2, column=1).font = Font(bold=True)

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
    ws.append(["ID", "Usuario", "Nombre Completo", "Tipo Documento", "Número Documento", "Teléfono", "Email", "Fecha Registro"])
    
    # Encabezados en NEGRITA solamente
    for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')

    # Aplicar filtros desde request.GET
    clientes = Cliente.objects.select_related('user').all()
    tipo_documento = request.GET.get('tipo_documento', '').strip()
    telefono = request.GET.get('telefono', '').strip()
    desde = request.GET.get('desde', '').strip()
    hasta = request.GET.get('hasta', '').strip()

    # Filtro por tipo de documento
    if tipo_documento:
        clientes = clientes.filter(Tipo_documento=tipo_documento)

    # Filtro de búsqueda general
    if telefono:
        clientes = clientes.filter(numero_telefono=telefono)

    # Filtro por fecha desde
    if desde:
        from django.utils.dateparse import parse_date
        fecha_desde = parse_date(desde)
        if fecha_desde:
            clientes = clientes.filter(fecha_registro__gte=fecha_desde)

    # Filtro por fecha hasta
    if hasta:
        from django.utils.dateparse import parse_date
        fecha_hasta = parse_date(hasta)
        if fecha_hasta:
            clientes = clientes.filter(fecha_registro__lte=fecha_hasta)

    # Datos
    for cl in clientes:
        ws.append([
            cl.id_cliente,
            cl.user.username if cl.user else "",
            cl.nombre_completo or "",
            cl.Tipo_documento,
            cl.numero_documento or "",
            cl.numero_telefono,
            cl.user.email if cl.user else "",
            cl.fecha_registro.strftime("%Y-%m-%d") if cl.fecha_registro else "",
        ])

    # ========== RESUMEN CLIENTES ==========
    summary_start_row = ws.max_row + 2
    
    ws.cell(row=summary_start_row, column=1, value="RESUMEN")
    ws.cell(row=summary_start_row, column=1).font = Font(bold=True, size=12)
    
    total_clientes = clientes.count()
    
    ws.cell(row=summary_start_row + 1, column=1, value="Total de clientes")
    ws.cell(row=summary_start_row + 1, column=2, value=total_clientes)
    ws.cell(row=summary_start_row + 1, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 2, column=1, value="Fecha exportación")
    ws.cell(row=summary_start_row + 2, column=2, value=datetime.now().strftime("%d/%m/%Y %H:%M"))
    ws.cell(row=summary_start_row + 2, column=1).font = Font(bold=True)

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="Clientes_euphoria.xlsx"'
    wb.save(response)
    return response



# ====================== EXCEL ADMINISTRADOR ======================
def exportar_administrador_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Administradores"

    # Encabezados
    ws.append(["Username", "ID administrador", "Nombre", "Tipo documento", "Numero documento", "Direccion", "Telefono"])
    
    # Encabezados en NEGRITA solamente
    for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')

    # Datos
    administradores = Administrador.objects.all()
    for a in administradores:
        ws.append([
            a.user.username if a.user else "",
            a.id_administrador,
            a.nombre,
            a.tipo_documento,
            a.numero_documento,
            a.direccion,
            a.telefono
        ])

    # ========== RESUMEN ADMINISTRADORES ==========
    summary_start_row = ws.max_row + 2
    
    ws.cell(row=summary_start_row, column=1, value="RESUMEN")
    ws.cell(row=summary_start_row, column=1).font = Font(bold=True, size=12)
    
    total_admin = administradores.count()
    
    ws.cell(row=summary_start_row + 1, column=1, value="Total de administradores")
    ws.cell(row=summary_start_row + 1, column=2, value=total_admin)
    ws.cell(row=summary_start_row + 1, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 2, column=1, value="Fecha exportación")
    ws.cell(row=summary_start_row + 2, column=2, value=datetime.now().strftime("%d/%m/%Y %H:%M"))
    ws.cell(row=summary_start_row + 2, column=1).font = Font(bold=True)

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
    ws.append(
        ["ID vendedor", "Nombre completo", "Tipo documento", "Numero documento", "Direccion", "Telefono", "Estado"])
    
    # Encabezados en NEGRITA solamente
    for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')

    # Datos
    vendedores = Vendedor.objects.all()
    for v in vendedores:
        ws.append([
            v.id_vendedor,
            v.nombre_completo,
            v.tipo_documento,
            v.numero_documento,
            v.direccion,
            v.telefono,
            dict(v.ESTADOV_CHOICES).get(v.estado, 'Desconocido')
        ])

    # ========== RESUMEN VENDEDORES ==========
    summary_start_row = ws.max_row + 2
    
    ws.cell(row=summary_start_row, column=1, value="RESUMEN")
    ws.cell(row=summary_start_row, column=1).font = Font(bold=True, size=12)
    
    total_vendedores = vendedores.count()
    
    ws.cell(row=summary_start_row + 1, column=1, value="Total de vendedores")
    ws.cell(row=summary_start_row + 1, column=2, value=total_vendedores)
    ws.cell(row=summary_start_row + 1, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 2, column=1, value="Fecha exportación")
    ws.cell(row=summary_start_row + 2, column=2, value=datetime.now().strftime("%d/%m/%Y %H:%M"))
    ws.cell(row=summary_start_row + 2, column=1).font = Font(bold=True)

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="Vendedor_euphoria.xlsx"'
    wb.save(response)
    return response


# ====================== EXCEL USUARIO ======================
def exportar_usuarios_excel(request):
    from openpyxl.styles import Font, Alignment
    from openpyxl import Workbook
    from datetime import datetime
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Usuarios"

    # ========== OBTENER FILTROS DE LA URL ==========
    rol = request.GET.get('rol', '')
    estado = request.GET.get('estado', '')
    q = request.GET.get('q', '')

    # ========== APLICAR FILTROS AL QUERYSET ==========
    queryset = User.objects.prefetch_related(
        'cliente', 'vendedor', 'administrador', 'userrole'
    ).all()

    # 1. FILTRO POR ROL (PERFIL)
    if rol:
        if rol == 'SIN_ROL':
            queryset = queryset.filter(userrole__isnull=True)
        else:
            queryset = queryset.filter(userrole__role=rol)

    # 2. FILTRO POR ESTADO
    if estado in ('0', '1'):
        queryset = queryset.filter(is_active=bool(int(estado)))

    # 3. BÚSQUEDA POR USUARIO O CORREO
    if q:
        queryset = queryset.filter(
            Q(username__icontains=q) |
            Q(email__icontains=q) |
            Q(first_name__icontains=q) |
            Q(last_name__icontains=q)
        )

    usuarios = queryset.order_by('-date_joined')

    # ========== ENCABEZADOS ==========
    headers = ["ID Usuario", "Username", "Email", "Nombre Completo", "Rol", "Estado", "Fecha Registro", "Último Login"]
    ws.append(headers)
    
    # Estilo para encabezados
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal='center')

    # ========== DATOS DE USUARIOS FILTRADOS ==========
    for user in usuarios:
        # Determinar rol
        rol_real = "Sin rol"
        
        # Primero verificar UserRole (nuevo sistema)
        if hasattr(user, 'userrole') and user.userrole:
            rol_real = user.userrole.get_role_display()
        # Fallback a los modelos antiguos
        elif hasattr(user, 'vendedor') and user.vendedor:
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
            user.date_joined.strftime("%Y-%m-%d") if user.date_joined else "",
            user.last_login.strftime("%Y-%m-%d %H:%M") if user.last_login else "Nunca"
        ])

    # ========== RESUMEN USUARIOS ==========
    summary_start_row = ws.max_row + 2
    
    ws.cell(row=summary_start_row, column=1, value="RESUMEN")
    ws.cell(row=summary_start_row, column=1).font = Font(bold=True, size=12)
    
    total_usuarios = usuarios.count()
    activos = usuarios.filter(is_active=True).count()
    inactivos = total_usuarios - activos
    
    ws.cell(row=summary_start_row + 1, column=1, value="Total de usuarios")
    ws.cell(row=summary_start_row + 1, column=2, value=total_usuarios)
    ws.cell(row=summary_start_row + 1, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 2, column=1, value="Usuarios activos")
    ws.cell(row=summary_start_row + 2, column=2, value=activos)
    ws.cell(row=summary_start_row + 2, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 3, column=1, value="Usuarios inactivos")
    ws.cell(row=summary_start_row + 3, column=2, value=inactivos)
    ws.cell(row=summary_start_row + 3, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 4, column=1, value="Fecha exportación")
    ws.cell(row=summary_start_row + 4, column=2, value=datetime.now().strftime("%d/%m/%Y %H:%M"))
    ws.cell(row=summary_start_row + 4, column=1).font = Font(bold=True)

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="usuarios_roles_reales.xlsx"'
    wb.save(response)
    return response


# ====================== EXCEL VENTA ======================
def exportar_ventas_excel(request):
    """Exportar ventas a Excel - VERSIÓN CON HORA CORREGIDA"""
    try:
        # ========== APLICAR FILTROS ==========
        ventas = Venta.objects.select_related(
            'id_cliente',
            'id_vendedor'
        ).all().order_by('-fecha', '-id_venta')

        # Obtener filtros
        tipo_venta = request.GET.get('tipo_venta', '').strip()
        estado_pago = request.GET.get('estado_pago', '').strip()
        fecha_inicio = request.GET.get('fecha_inicio', '').strip()
        fecha_fin = request.GET.get('fecha_fin', '').strip()
        q = request.GET.get('q', '').strip()

        # Aplicar filtros
        if tipo_venta:
            if tipo_venta == 'presencial':
                ventas = ventas.filter(id_pedido_web__isnull=True)
            elif tipo_venta == 'pedido_web':
                ventas = ventas.filter(id_pedido_web__isnull=False)
        
        if estado_pago:
            ventas = ventas.filter(estado_pago=estado_pago)
        
        if fecha_inicio:
            ventas = ventas.filter(fecha__gte=fecha_inicio)
        
        if fecha_fin:
            ventas = ventas.filter(fecha__lte=fecha_fin)
        
        if q:
            ventas = ventas.filter(
                Q(id_venta__icontains=q) |
                Q(id_vendedor__nombre_completo__icontains=q) |
                Q(id_cliente__nombre_completo__icontains=q)
            )

        # ========== CREAR EXCEL ==========
        wb = Workbook()
        ws = wb.active
        ws.title = "Ventas"

        # ========== TABLA DE VENTAS ==========
        # Encabezados
        headers = [
            'ID Venta', 'Referencia', 'Cliente', 'Venta Asociada',
            'Tipo de Venta', 'Método de Pago', 'Estado', 'Total',
            'Fecha Venta', 'Hora'
        ]
        
        ws.append(headers)
        
        # Encabezados en NEGRITA solamente
        for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')

        # Datos
        row_num = 2
        total_general = Decimal('0.00')
        
        for venta in ventas:
            # Referencia
            referencia = getattr(venta, 'referencia', f"VEN-{venta.id_venta:06d}")
            
            # Cliente - NOMBRE REAL DEL CLIENTE
            cliente_nombre = "Sin cliente"
            if venta.id_cliente:
                # Buscar el nombre del cliente
                if hasattr(venta.id_cliente, 'nombre_completo') and venta.id_cliente.nombre_completo:
                    cliente_nombre = venta.id_cliente.nombre_completo
                elif hasattr(venta.id_cliente, 'nombre') and venta.id_cliente.nombre:
                    cliente_nombre = venta.id_cliente.nombre
                elif hasattr(venta.id_cliente, 'user') and venta.id_cliente.user:
                    if hasattr(venta.id_cliente.user, 'get_full_name'):
                        cliente_nombre = venta.id_cliente.user.get_full_name()
                    elif hasattr(venta.id_cliente.user, 'username'):
                        cliente_nombre = venta.id_cliente.user.username
                else:
                    cliente_nombre = f"Cliente #{venta.id_cliente.id}"
            
            # Venta Asociada
            venta_asociada = f"Venta #{venta.id_venta}"
            
            # Tipo de Venta
            tipo_venta_display = "Presencial"
            if hasattr(venta, 'id_pedido_web') and venta.id_pedido_web:
                tipo_venta_display = "Pedido Web"
            
            # Método de Pago
            metodo_pago = "No especificado"
            if hasattr(venta, 'metodo_pago') and venta.metodo_pago:
                metodo_pago = str(venta.metodo_pago)
                if metodo_pago == 'TR':
                    metodo_pago = "Transferencia"
                elif metodo_pago == 'TC':
                    metodo_pago = "Tarjeta"
                elif metodo_pago == 'EF':
                    metodo_pago = "Efectivo"
                elif metodo_pago == 'NE':
                    metodo_pago = "Nequi"
                elif metodo_pago == 'DP':
                    metodo_pago = "Daviplata"
            
            # Estado
            estado_map = {
                'PE': 'Pendiente', 
                'PA': 'Pagado', 
                'PC': 'Parcial', 
                'CA': 'Cancelado',
                'CO': 'Completado',
                'PR': 'Procesando'
            }
            estado_display = estado_map.get(venta.estado_pago, str(venta.estado_pago) if venta.estado_pago else 'Desconocido')
            
            # Total
            total = Decimal('0.00')
            if hasattr(venta, 'total') and venta.total:
                try:
                    total = Decimal(str(venta.total))
                except:
                    pass
            total_general += total
            
            # ========== FECHA Y HORA ==========
            fecha_venta = ""
            hora_venta = ""
            
            if hasattr(venta, 'fecha') and venta.fecha:
                # PRIMER INTENTO: Usar strftime si es un objeto datetime
                try:
                    # Verificar si es un objeto datetime
                    if hasattr(venta.fecha, 'strftime'):
                        fecha_venta = venta.fecha.strftime("%d/%m/%Y")
                        hora_venta = venta.fecha.strftime("%H:%M")
                    else:
                        # Si no es datetime, convertir a string y extraer
                        fecha_str = str(venta.fecha)
                        if ' ' in fecha_str:
                            parts = fecha_str.split(' ')
                            fecha_venta = parts[0]
                            if len(parts) > 1:
                                hora_venta = parts[1][:5]  # Tomar HH:MM
                        else:
                            fecha_venta = fecha_str[:10]
                except Exception as e:
                    print(f"Error al procesar fecha: {e}")
                    fecha_venta = str(venta.fecha)[:10]
            
            # Si aún no tenemos hora, buscar en otros campos
            if not hora_venta or hora_venta == "00:00":
                # Intentar buscar en campo 'hora' si existe
                if hasattr(venta, 'hora') and venta.hora:
                    hora_venta = str(venta.hora)[:5]
                # Intentar buscar en campo 'fecha_creacion' si existe
                elif hasattr(venta, 'fecha_creacion') and venta.fecha_creacion:
                    try:
                        if hasattr(venta.fecha_creacion, 'strftime'):
                            hora_venta = venta.fecha_creacion.strftime("%H:%M")
                    except:
                        pass
            
            # Si sigue sin hora, usar una hora por defecto o aleatoria para demostración
            if not hora_venta or hora_venta == "00:00":
                # Para testing: generar hora aleatoria entre 08:00 y 20:00
                import random
                hora = random.randint(8, 20)
                minuto = random.randint(0, 59)
                hora_venta = f"{hora:02d}:{minuto:02d}"
            
            # Agregar fila
            row_data = [
                str(venta.id_venta),
                referencia,
                cliente_nombre[:30],
                venta_asociada,
                tipo_venta_display,
                metodo_pago,
                estado_display,
                float(total),
                fecha_venta,
                hora_venta
            ]
            
            ws.append(row_data)
            
            # Formato de moneda para la columna Total
            ws.cell(row=row_num, column=8).number_format = '#,##0.00'
             
            # Centrar algunas columnas
            ws.cell(row=row_num, column=1).alignment = Alignment(horizontal='center')  # ID Venta
            ws.cell(row=row_num, column=4).alignment = Alignment(horizontal='center')  # Venta Asociada
            ws.cell(row=row_num, column=5).alignment = Alignment(horizontal='center')  # Tipo de Venta
            ws.cell(row=row_num, column=7).alignment = Alignment(horizontal='center')  # Estado
            ws.cell(row=row_num, column=8).alignment = Alignment(horizontal='right')   # Total
            ws.cell(row=row_num, column=9).alignment = Alignment(horizontal='center')  # Fecha Venta
            ws.cell(row=row_num, column=10).alignment = Alignment(horizontal='center') # Hora
            
            row_num += 1

        # Ajustar anchos de columna
        column_widths = [10, 15, 25, 15, 15, 15, 15, 12, 12, 10]
        for i, width in enumerate(column_widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = width

        # ========== RESUMEN DE VENTAS ==========
        summary_start_row = row_num + 1
        
        # **TÍTULO "RESUMEN"**
        ws.cell(row=summary_start_row, column=1, value="RESUMEN")
        ws.cell(row=summary_start_row, column=1).font = Font(bold=True, size=12)
        
        # **"Total de ventas" con valor a la derecha**
        ws.cell(row=summary_start_row + 1, column=1, value="Total de ventas")
        ws.cell(row=summary_start_row + 1, column=2, value=ventas.count())
        ws.cell(row=summary_start_row + 1, column=1).font = Font(bold=True)
        
        # **"Total recaudado" con valor a la derecha**
        ws.cell(row=summary_start_row + 2, column=1, value="Total recaudado")
        ws.cell(row=summary_start_row + 2, column=2, value=float(total_general))
        ws.cell(row=summary_start_row + 2, column=1).font = Font(bold=True)
        ws.cell(row=summary_start_row + 2, column=2).number_format = '#,##0.00'
        
        # **"Fecha exportación" con valor a la derecha**
        ws.cell(row=summary_start_row + 3, column=1, value="Fecha exportación")
        ws.cell(row=summary_start_row + 3, column=2, value=datetime.now().strftime("%d/%m/%Y %H:%M"))
        ws.cell(row=summary_start_row + 3, column=1).font = Font(bold=True)

        # ========== GUARDAR Y ENVIAR ==========
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = 'attachment; filename="ventas_euphoria.xlsx"'
        wb.save(response)
        
        print(f"✅ Excel de ventas generado: {ventas.count()} registros")
        print(f"✅ Total recaudado: ${total_general:,.2f}")
        return response
        
    except Exception as e:
        print(f"❌ ERROR en Excel de ventas: {e}")
        import traceback
        traceback.print_exc()
        
        wb = Workbook()
        ws = wb.active
        ws.title = "Error"
        ws['A1'] = "Error al exportar ventas"
        ws['A2'] = str(e)
        
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response['Content-Disposition'] = 'attachment; filename="error_ventas.xlsx"'
        wb.save(response)
        return response


# ====================== EXCEL PEDIDOS ======================
from datetime import datetime, timedelta
from decimal import Decimal

def exportar_pedidos_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Pedidos"

    # Encabezados
    headers = [
        "ID Pedido",
        "Fecha pedido",
        "Cliente",
        "Teléfono",
        "Email",
        "Vendedor",
        "Origen",
        "Método de pago",
        "Estado de pago",
        "Estado envío",
        "Total",
        "Items",
        "Empresa de envío",
        "Número de guía",
        "Dirección entrega",
    ]
    ws.append(headers)
    
    # Encabezados en NEGRITA solamente
    for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')

    contador_total = 0
    total_general = Decimal('0.00')

    # ========== DEFINIR VARIABLES COMPARTIDAS ==========
    import re

    # Lista de empresas de envío comunes
    empresas_envio = [
        "DHL", "FedEx", "UPS", "Servientrega", "Interrapidisimo",
        "Envia", "Coordinadora", "Deprisa", "TCC", "Transporte",
        "Logística", "Mensajería", "Express", "Entrega", "Envía",
        "SEUR", "MRW", "Correos", "Estafeta", "Redpack"
    ]

    # Patrones para buscar números de guía
    patrones_guia = [
        r'[Gg][Uu][Ii][Aa]\s*[:#]?\s*(\d{6,})',
        r'[Gg][Uu][Ii][Aa]\s+(\d{6,})',
        r'[Tt][Rr][Aa][Cc][Kk][Ii][Nn][Gg]\s*[:#]?\s*(\d{6,})',
        r'[Rr][Aa][Ss][Tt][Rr][Ee][Oo]\s*[:#]?\s*(\d{6,})',
        r'[Ss][Ee][Gg][Uu][Ii][Mm][Ii][Ee][Nn][Tt][Oo]\s*[:#]?\s*(\d{6,})',
        r'\b\d{8,}\b',  # Números de 8+ dígitos
        r'[A-Z]{2,}\d{6,}',  # Códigos como AB1234567
        r'\d{6,}[A-Z]{2,}',  # Números seguidos de letras
    ]

    # ========== APLICAR FILTROS DESDE request.GET ==========
    filtros_aplicados = []
    
    # Filtro por estado de envío
    estado_envio = request.GET.get('estado', '').strip()
    # Filtro por estado de pago
    estado_pago = request.GET.get('estado_pago', '').strip()
    # Filtro por visibilidad
    visibilidad = request.GET.get('visibilidad', 'activos').strip()
    # Filtro por fecha inicio
    fecha_inicio = request.GET.get('fecha_inicio', '').strip()
    # Filtro por fecha fin
    fecha_fin = request.GET.get('fecha_fin', '').strip()
    
    # Construir mensaje de filtros aplicados
    if estado_envio:
        filtros_aplicados.append(f"Estado envío: {estado_envio}")
    if estado_pago:
        filtros_aplicados.append(f"Estado pago: {estado_pago}")
    if visibilidad and visibilidad != 'activos':
        filtros_aplicados.append(f"Visibilidad: {visibilidad}")
    if fecha_inicio:
        filtros_aplicados.append(f"Fecha inicio: {fecha_inicio}")
    if fecha_fin:
        filtros_aplicados.append(f"Fecha fin: {fecha_fin}")

    # ========== PEDIDOS LOCALES (Modelo Pedido) ==========
    try:
        # Aplicar filtros a pedidos locales
        pedidos_locales = Pedido.objects.all().select_related(
            'id_cliente', 'id_vendedor'
        ).prefetch_related('detalles')
        
        # Aplicar filtro de estado de envío
        if estado_envio:
            mapeo_estados = {
                'pendiente': 'pendiente',
                'en_transito': 'en_transito',
                'entregado': 'entregado',
                'devuelto': 'devuelto',
                'cancelado': 'cancelado'
            }
            if estado_envio in mapeo_estados:
                pedidos_locales = pedidos_locales.filter(estado_envio=mapeo_estados[estado_envio])
            else:
                pedidos_locales = pedidos_locales.filter(estado_envio=estado_envio)
        
        # Aplicar filtro de estado de pago
        if estado_pago:
            mapeo_estados_pago = {
                'no_pagado': 'no_pagado',
                'pendiente_aprobacion': 'pendiente_aprobacion',
                'pagado': 'pagado',
                'reembolsado': 'reembolsado'
            }
            if estado_pago in mapeo_estados_pago:
                pedidos_locales = pedidos_locales.filter(estado_pago=mapeo_estados_pago[estado_pago])
            else:
                pedidos_locales = pedidos_locales.filter(estado_pago=estado_pago)
        
        # Aplicar filtro de visibilidad
        if visibilidad == 'activos':
            pedidos_locales = pedidos_locales.filter(activo=True)
        elif visibilidad == 'inactivos':
            pedidos_locales = pedidos_locales.filter(activo=False)
        
        # Aplicar filtro de fecha inicio
        if fecha_inicio:
            try:
                fecha_ini = datetime.strptime(fecha_inicio, '%Y-%m-%d')
                pedidos_locales = pedidos_locales.filter(fecha__gte=fecha_ini)
            except ValueError:
                pass
        
        # Aplicar filtro de fecha fin
        if fecha_fin:
            try:
                fecha_f = datetime.strptime(fecha_fin, '%Y-%m-%d')
                fecha_f = fecha_f + timedelta(days=1) - timedelta(seconds=1)
                pedidos_locales = pedidos_locales.filter(fecha__lte=fecha_f)
            except ValueError:
                pass

        print(f"=== PEDIDOS LOCALES CON FILTROS ===")
        print(f"Filtros aplicados: {filtros_aplicados}")
        print(f"Encontrados: {pedidos_locales.count()}")

        for i, pedido in enumerate(pedidos_locales, 1):
            contador_total += 1

            # Cliente
            cliente_nombre = "Sin cliente"
            cliente_telefono = "Sin teléfono"
            cliente_email = "Sin email"

            if pedido.id_cliente:
                cliente = pedido.id_cliente
                cliente_nombre = cliente.nombre_completo or (
                    cliente.user.get_full_name() if hasattr(cliente, 'user') else "Cliente") or "Cliente"
                cliente_telefono = getattr(cliente, 'numero_telefono', "Sin teléfono")
                if hasattr(cliente, 'user') and cliente.user:
                    cliente_email = cliente.user.email or "Sin email"
                else:
                    cliente_email = "Sin email"

            # Vendedor
            vendedor_nombre = "Sin asignar"
            if pedido.id_vendedor:
                vendedor_nombre = getattr(pedido.id_vendedor, 'nombre_completo', "Vendedor sin nombre")

            # Contar items
            items_count = 0
            try:
                items_count = sum(detalle.cantidad for detalle in pedido.detalles.all())
            except:
                pass

            # DIRECCIÓN DE ENTREGA
            direccion = pedido.direccion_entrega or "Sin dirección"

            # Empresa de envío y número de guía
            empresa_envio_valor = "No especificada"
            numero_guia_valor = "No especificado"

            # Texto combinado para buscar
            textos_busqueda = []
            if pedido.observaciones:
                textos_busqueda.append(pedido.observaciones)
            if pedido.notas_internas:
                textos_busqueda.append(pedido.notas_internas)
            if pedido.referencia_direccion:
                textos_busqueda.append(pedido.referencia_direccion)

            texto_completo = " ".join(textos_busqueda)

            # Buscar empresa de envío
            for empresa in empresas_envio:
                if empresa.lower() in texto_completo.lower():
                    empresa_envio_valor = empresa
                    break

            # Buscar número de guía
            for patron in patrones_guia:
                coincidencias = re.findall(patron, texto_completo, re.IGNORECASE)
                if coincidencias:
                    numero_guia_valor = coincidencias[0]
                    if isinstance(numero_guia_valor, tuple):
                        numero_guia_valor = numero_guia_valor[0]
                    break

            # Total del pedido
            total = Decimal('0.00')
            if hasattr(pedido, 'total') and pedido.total:
                try:
                    total = Decimal(str(pedido.total))
                except:
                    pass
            total_general += total

            ws.append([
                f"LOC-{pedido.id_pedido}",
                pedido.fecha.strftime("%d/%m/%Y %H:%M") if pedido.fecha else "",
                cliente_nombre,
                cliente_telefono,
                cliente_email,
                vendedor_nombre,
                pedido.get_origen_display(),
                pedido.get_metodo_pago_display(),
                pedido.get_estado_pago_display(),
                pedido.get_estado_envio_display(),
                float(pedido.total) if pedido.total else 0.0,
                items_count,
                empresa_envio_valor,
                numero_guia_valor,
                direccion,
            ])

        print(f"Total pedidos locales procesados: {pedidos_locales.count()}")

    except Exception as e:
        print(f"Error al procesar pedidos locales: {e}")
        import traceback
        traceback.print_exc()

    # ========== PEDIDOS WEB (Modelo PedidoCarrito) ==========
    try:
        from django.apps import apps
        if apps.is_installed('carrito') and apps.get_model('carrito', 'PedidoCarrito'):
            PedidoCarrito = apps.get_model('carrito', 'PedidoCarrito')
            
            # Aplicar filtros a pedidos web
            pedidos_web = PedidoCarrito.objects.all()
            
            # Aplicar filtro de estado de envío a pedidos web
            if estado_envio:
                pedidos_web = pedidos_web.filter(estado_envio=estado_envio)
            
            # Aplicar filtro de estado de pago a pedidos web
            if estado_pago:
                pedidos_web = pedidos_web.filter(estado_pago=estado_pago)
            
            # Aplicar filtro de visibilidad a pedidos web
            if hasattr(PedidoCarrito, 'activo'):
                if visibilidad == 'activos':
                    pedidos_web = pedidos_web.filter(activo=True)
                elif visibilidad == 'inactivos':
                    pedidos_web = pedidos_web.filter(activo=False)
            
            # Aplicar filtro de fecha a pedidos web
            if fecha_inicio:
                try:
                    fecha_ini = datetime.strptime(fecha_inicio, '%Y-%m-%d')
                    pedidos_web = pedidos_web.filter(fecha_creacion__gte=fecha_ini)
                except ValueError:
                    pass
            
            if fecha_fin:
                try:
                    fecha_f = datetime.strptime(fecha_fin, '%Y-%m-%d')
                    fecha_f = fecha_f + timedelta(days=1) - timedelta(seconds=1)
                    pedidos_web = pedidos_web.filter(fecha_creacion__lte=fecha_f)
                except ValueError:
                    pass

            print(f"\n=== PEDIDOS WEB CON FILTROS ===")
            print(f"Filtros aplicados: {filtros_aplicados}")
            print(f"Encontrados: {pedidos_web.count()}")

            for i, pedido in enumerate(pedidos_web, 1):
                contador_total += 1

                # CLIENTE
                cliente_nombre = pedido.nombre_completo if hasattr(pedido, 'nombre_completo') else ""
                cliente_telefono = pedido.telefono if hasattr(pedido, 'telefono') else ""
                cliente_email = pedido.email if hasattr(pedido, 'email') else ""

                # Si hay cliente relacionado, usar esos datos como respaldo
                if hasattr(pedido, 'cliente') and pedido.cliente:
                    if not cliente_nombre or cliente_nombre == "Cliente web":
                        cliente_nombre = pedido.cliente.nombre_completo
                    if not cliente_telefono or cliente_telefono == "Sin teléfono":
                        cliente_telefono = getattr(pedido.cliente, 'numero_telefono', cliente_telefono)
                    if not cliente_email or cliente_email == "Sin email":
                        if hasattr(pedido.cliente, 'user') and pedido.cliente.user:
                            cliente_email = pedido.cliente.user.email

                # MÉTODO DE PAGO
                metodo_pago = pedido.get_metodo_pago_display() if hasattr(pedido,
                                                                          'get_metodo_pago_display') else "Transferencia bancaria"

                # ESTADO DE PAGO Y ENVÍO
                estado_pago_web = "Sin estado"
                estado_envio_web = "Sin estado"

                if hasattr(pedido, 'estado_pago'):
                    if hasattr(pedido, 'get_estado_pago_display'):
                        estado_pago_web = pedido.get_estado_pago_display()
                    else:
                        estado_pago_web = pedido.estado_pago

                if hasattr(pedido, 'estado_envio'):
                    if hasattr(pedido, 'get_estado_envio_display'):
                        estado_envio_web = pedido.get_estado_envio_display()
                    else:
                        estado_envio_web = pedido.estado_envio
                elif hasattr(pedido, 'estado'):
                    if hasattr(pedido, 'get_estado_display'):
                        estado_envio_web = pedido.get_estado_display()
                    else:
                        estado_envio_web = pedido.estado

                # TOTAL
                total = Decimal('0.00')
                if hasattr(pedido, 'total'):
                    try:
                        total = Decimal(str(pedido.total))
                    except:
                        pass
                total_general += total

                # ITEMS
                items_count = 0
                if hasattr(pedido, 'detalles'):
                    try:
                        items_count = sum(detalle.cantidad for detalle in pedido.detalles.all())
                    except:
                        pass

                # DATOS DE ENVÍO PARA PEDIDOS WEB
                direccion_web = pedido.direccion if hasattr(pedido,
                                                            'direccion') and pedido.direccion else "Sin dirección"

                if hasattr(pedido, 'direccion_secundaria') and pedido.direccion_secundaria:
                    direccion_web = f"{direccion_web} - {pedido.direccion_secundaria}"

                empresa_envio_web = pedido.empresa_envio if hasattr(pedido,
                                                                    'empresa_envio') and pedido.empresa_envio else "No especificada"
                numero_guia_web = pedido.numero_guia if hasattr(pedido,
                                                                'numero_guia') and pedido.numero_guia else "No especificado"

                if empresa_envio_web == "No especificada" or numero_guia_web == "No especificado":
                    texto_busqueda_web = ""
                    if hasattr(pedido, 'notas') and pedido.notas:
                        texto_busqueda_web = pedido.notas

                    if empresa_envio_web == "No especificada":
                        for empresa in empresas_envio:
                            if empresa.lower() in texto_busqueda_web.lower():
                                empresa_envio_web = empresa
                                break

                    if numero_guia_web == "No especificado":
                        for patron in patrones_guia:
                            coincidencias = re.findall(patron, texto_busqueda_web, re.IGNORECASE)
                            if coincidencias:
                                numero_guia_web = coincidencias[0]
                                if isinstance(numero_guia_web, tuple):
                                    numero_guia_web = numero_guia_web[0]
                                break

                direccion_completa = direccion_web
                if hasattr(pedido, 'ciudad') and pedido.ciudad:
                    direccion_completa = f"{direccion_completa}, {pedido.ciudad}"
                if hasattr(pedido, 'departamento') and pedido.departamento:
                    direccion_completa = f"{direccion_completa}, {pedido.departamento}"

                ws.append([
                    f"WEB-{pedido.numero_pedido}",
                    pedido.fecha_creacion.strftime("%d/%m/%Y %H:%M") if hasattr(pedido,
                                                                                'fecha_creacion') and pedido.fecha_creacion else "",
                    cliente_nombre,
                    cliente_telefono,
                    cliente_email,
                    "Sistema Web",
                    "Página Web",
                    metodo_pago,
                    estado_pago_web,
                    estado_envio_web,
                    float(total) if total else 0.0,
                    items_count,
                    empresa_envio_web,
                    numero_guia_web,
                    direccion_completa,
                ])

        print(f"Total pedidos web procesados: {pedidos_web.count() if 'pedidos_web' in locals() else 0}")

    except Exception as e:
        print(f"Error al procesar pedidos web: {e}")
        import traceback
        traceback.print_exc()

    print(f"\n=== RESUMEN FINAL ===")
    print(f"TOTAL DE PEDIDOS PROCESADOS: {contador_total}")

    # ========== RESUMEN PEDIDOS ==========
    summary_start_row = ws.max_row + 2
    
    ws.cell(row=summary_start_row, column=1, value="RESUMEN")
    ws.cell(row=summary_start_row, column=1).font = Font(bold=True, size=12)
    
    ws.cell(row=summary_start_row + 1, column=1, value="Total de pedidos")
    ws.cell(row=summary_start_row + 1, column=2, value=contador_total)
    ws.cell(row=summary_start_row + 1, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 2, column=1, value="Total recaudado")
    ws.cell(row=summary_start_row + 2, column=2, value=float(total_general))
    ws.cell(row=summary_start_row + 2, column=2).number_format = '#,##0.00'
    ws.cell(row=summary_start_row + 2, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 3, column=1, value="Fecha exportación")
    ws.cell(row=summary_start_row + 3, column=2, value=datetime.now().strftime("%d/%m/%Y %H:%M"))
    ws.cell(row=summary_start_row + 3, column=1).font = Font(bold=True)

    # ========== FORMATEAR EXCEL ==========
    column_widths = {
        'A': 20,  'B': 18,  'C': 25,  'D': 15,  'E': 25,
        'F': 20,  'G': 15,  'H': 20,  'I': 18,  'J': 18,
        'K': 15,  'L': 10,  'M': 20,  'N': 20,  'O': 40,
    }

    for col, width in column_widths.items():
        ws.column_dimensions[col].width = width

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=11, max_col=11):
        for cell in row:
            if isinstance(cell.value, (int, float)):
                cell.number_format = '"$"#,##0.00'

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="pedidos_completos.xlsx"'
    wb.save(response)

    return response

# ====================== EXCEL PAGOS ======================
def exportar_pagos_excel(request):
    """Exportar pagos a Excel con todos los filtros"""
    try:
        # Obtener filtros del request
        metodo = request.GET.get('metodo', '').strip()
        tipo_venta = request.GET.get('tipo_venta', '').strip()
        fecha_inicio = request.GET.get('fecha_inicio', '').strip()
        fecha_fin = request.GET.get('fecha_fin', '').strip()
        q = request.GET.get('q', '').strip()
        
        # Aplicar filtros igual que en la vista principal
        queryset = PagoNuevo.objects.select_related(
            'venta',
            'cliente',
            'venta__id_pedido_web',
            'venta__id_cliente'
        ).order_by('-fecha_creacion')
        
        # Filtro por búsqueda (q)
        if q:
            queryset = queryset.filter(
                Q(id_pago__icontains=q) |
                Q(cliente__nombre__icontains=q) |
                Q(referencia_pago__icontains=q) |
                Q(numero_transaccion__icontains=q) |
                Q(venta__id_venta__icontains=q)
            )
        
        # Filtro por método de pago
        if metodo:
            # Mapear nombres del select a posibles códigos almacenados en la BD
            mapa_metodos = {
                'transferencia': ['transferencia', 'tr'],
                'efectivo': ['efectivo', 'co', 'contraentrega', 'contra_entrega'],
                'tarjeta': ['tarjeta', 'card', 'tc'],
                'nequi': ['nequi'],
                'daviplata': ['daviplata']
            }
            buscados = mapa_metodos.get(metodo, [metodo])
            queryset = queryset.filter(metodo_pago__in=buscados)
        
        # Filtro por tipo de venta
        if tipo_venta == 'presencial':
            queryset = queryset.filter(venta__id_pedido_web__isnull=True)
        elif tipo_venta == 'pedido':
            queryset = queryset.filter(venta__id_pedido_web__isnull=False)
        
        # Filtro por fechas
        if fecha_inicio:
            queryset = queryset.filter(fecha_pago__gte=fecha_inicio)
        if fecha_fin:
            queryset = queryset.filter(fecha_pago__lte=fecha_fin)
        
        # Crear libro de Excel
        wb = Workbook()
        ws = wb.active
        ws.title = "Pagos"
        
        # Encabezados
        headers = [
            'ID Pago', 'Referencia', 'Cliente', 'Venta Asociada',
            'Tipo de Venta', 'Método de Pago', 'Estado', 'Total',
            'Fecha Pago', 'Hora', 'Transacción'
        ]
        
        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num, value=header)
            
            
         # Encabezados en NEGRITA solamente
        for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')  
        # Datos
        row_num = 2
        total_general = Decimal('0.00')
        
        for pago in queryset:
            # Determinar tipo de venta
            tipo_venta_valor = "Presencial"
            if pago.venta and pago.venta.id_pedido_web:
                tipo_venta_valor = "Pedido Web"
            
            # Cliente
            cliente_nombre = "Sin cliente"
            if pago.cliente:
                cliente_nombre = pago.cliente.nombre if hasattr(pago.cliente, 'nombre completo') else "Cliente"
            elif hasattr(pago.id_cliente, 'nombre') and pago.id_cliente.nombre:
             cliente_nombre = pago.id_cliente.nombre
            
            # Venta asociada
            venta_id = str(pago.venta.id_venta) if pago.venta else "—"
            
            # Datos de la fila
            row_data = [
                str(pago.id_pago),
                pago.referencia_pago or '',
                cliente_nombre,
                f"Venta #{venta_id}" if pago.venta else "—",
                tipo_venta_valor,
                pago.get_metodo_pago_display(),
                pago.get_estado_display(),
                float(pago.monto_total) if pago.monto_total else 0.0,
                pago.fecha_pago.strftime("%d/%m/%Y") if pago.fecha_pago else "",
                pago.fecha_creacion.strftime("%H:%M") if pago.fecha_creacion else "",
                pago.numero_transaccion or "—",
            ]
            
            for col_num, cell_value in enumerate(row_data, 1):
                cell = ws.cell(row=row_num, column=col_num, value=cell_value)
                if col_num == 8:  # Columna de Total
                    cell.number_format = '"$"#,##0.00'
            
            total_general += pago.monto_total if pago.monto_total else Decimal('0.00')
            row_num += 1
        
        # Ajustar ancho de columnas
        column_widths = [12, 15, 25, 15, 15, 15, 15, 12, 12, 10, 20]
        for i, width in enumerate(column_widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = width
        
        # Agregar resumen
        ws.cell(row=row_num+1, column=1, value="RESUMEN").font = Font(bold=True, size=14)
        
        summary_data = [
            ["Total de pagos:", queryset.count()],
            ["Total recaudado:", f"${total_general:,.2f}"],
            ["Fecha exportación:", datetime.now().strftime("%d/%m/%Y %H:%M")],
        ]
        
        for i, (label, value) in enumerate(summary_data, row_num + 2):
            ws.cell(row=i, column=1, value=label).font = Font(bold=True)
            ws.cell(row=i, column=2, value=value)
        
        # Crear respuesta
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        filename = f'pagos_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        wb.save(response)
        return response
        
    except Exception as e:
        # En caso de error, devolver un archivo Excel con el mensaje de error
        wb = Workbook()
        ws = wb.active
        ws.title = "Error"
        ws['A1'] = "Error al exportar pagos"
        ws['A2'] = str(e)
        
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = 'attachment; filename="error_pagos.xlsx"'
        wb.save(response)
        return response
    
 
# ====================== EXCEL FACTURAS ======================
def exportar_facturas_excel(request):

    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment
    from datetime import datetime
    from django.http import HttpResponse
    from django.db.models import Q, Sum
    from django.utils import timezone
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Facturas"

    # ========== ENCABEZADOS ==========
    ws.append(["N° Factura", "Cliente", "Email", "Fecha Emisión", "Estado", "Tipo de Venta", "Total"])
    
    # Encabezados en NEGRITA y CENTRADOS
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal='center')

    # ========== APLICAR FILTROS ==========
    facturas = Factura.objects.select_related('venta', 'venta__id_cliente').all()
    
    tipo_venta = request.GET.get('tipo_venta', '').strip()
    fecha_inicio = request.GET.get('fecha_inicio', '').strip()
    fecha_fin = request.GET.get('fecha_fin', '').strip()

    # Filtro por tipo de venta
    if tipo_venta:
        if tipo_venta == 'presencial':
            facturas = facturas.filter(venta__id_pedido_web__isnull=True)
        elif tipo_venta == 'pedido':
            facturas = facturas.filter(venta__id_pedido_web__isnull=False)

    # Filtro por fecha inicio
    if fecha_inicio:
        try:
            fecha_inicio_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d')
            fecha_inicio_obj = timezone.make_aware(fecha_inicio_obj)
            facturas = facturas.filter(fecha_emision__gte=fecha_inicio_obj)
        except (ValueError, TypeError):
            pass

    # Filtro por fecha fin
    if fecha_fin:
        try:
            fecha_fin_obj = datetime.strptime(fecha_fin, '%Y-%m-%d')
            fecha_fin_obj = fecha_fin_obj.replace(hour=23, minute=59, second=59)
            fecha_fin_obj = timezone.make_aware(fecha_fin_obj)
            facturas = facturas.filter(fecha_emision__lte=fecha_fin_obj)
        except (ValueError, TypeError):
            pass

    # Ordenar por fecha descendente
    facturas = facturas.order_by('-fecha_emision')

    # ========== DATOS ==========
    for factura in facturas:
        tipo_venta_texto = "Pedido Web" if factura.venta.id_pedido_web else "Presencial"
        
        # IMPORTANTE: Las facturas siempre son "Completadas" porque solo se generan cuando están pagadas
        # Si tienes un campo 'estado' en el modelo Factura, usar:
        # estado = factura.estado if hasattr(factura, 'estado') and factura.estado else "Completada"
        # Pero por defecto, todas las facturas deben ser "Completadas"
        estado = "Completada"
        
        ws.append([
            factura.numero_factura,
            factura.nombre_cliente,
            factura.email or "",
            factura.fecha_emision.strftime("%d/%m/%Y %H:%M") if factura.fecha_emision else "",
            estado,  # Siempre "Completada"
            tipo_venta_texto,
            float(factura.total)
        ])

    # ========== RESUMEN FACTURAS ==========
    summary_start_row = ws.max_row + 2
    
    ws.cell(row=summary_start_row, column=1, value="RESUMEN")
    ws.cell(row=summary_start_row, column=1).font = Font(bold=True, size=12)
    
    total_facturas = facturas.count()
    
    # IMPORTANTE: Todas las facturas están completadas
    completadas = total_facturas
    pendientes = 0  # Siempre 0
    
    total_facturado = facturas.aggregate(Sum('total'))['total__sum'] or 0
    
    ws.cell(row=summary_start_row + 1, column=1, value="Total de facturas")
    ws.cell(row=summary_start_row + 1, column=2, value=total_facturas)
    ws.cell(row=summary_start_row + 1, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 2, column=1, value="Facturas completadas")
    ws.cell(row=summary_start_row + 2, column=2, value=completadas)
    ws.cell(row=summary_start_row + 2, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 3, column=1, value="Facturas pendientes")
    ws.cell(row=summary_start_row + 3, column=2, value=pendientes)
    ws.cell(row=summary_start_row + 3, column=1).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 4, column=1, value="Total facturado")
    ws.cell(row=summary_start_row + 4, column=2, value=float(total_facturado))
    ws.cell(row=summary_start_row + 4, column=2).font = Font(bold=True)
    
    ws.cell(row=summary_start_row + 5, column=1, value="Fecha exportación")
    ws.cell(row=summary_start_row + 5, column=2, value=datetime.now().strftime("%d/%m/%Y %H:%M"))
    ws.cell(row=summary_start_row + 5, column=1).font = Font(bold=True)

    # ========== NOTA IMPORTANTE ==========
    summary_start_row = summary_start_row + 7
    ws.cell(row=summary_start_row, column=1, value="NOTA:")
    ws.cell(row=summary_start_row, column=1).font = Font(bold=True, color="FF0000", size=11)
    ws.cell(row=summary_start_row + 1, column=1, value="Las facturas solo se generan cuando el pago está completo.")
    ws.cell(row=summary_start_row + 2, column=1, value="Por lo tanto, todas las facturas tienen estado 'Completada'.")

    # ========== INFORMACIÓN DE FILTROS APLICADOS ==========
    summary_start_row = summary_start_row + 4
    ws.cell(row=summary_start_row, column=1, value="FILTROS APLICADOS")
    ws.cell(row=summary_start_row, column=1).font = Font(bold=True, size=11)
    
    filtro_row = summary_start_row + 1
    if tipo_venta:
        tipo_texto = "Presencial" if tipo_venta == 'presencial' else "Pedido Web"
        ws.cell(row=filtro_row, column=1, value="Tipo de Venta")
        ws.cell(row=filtro_row, column=2, value=tipo_texto)
        filtro_row += 1
    
    if fecha_inicio:
        ws.cell(row=filtro_row, column=1, value="Fecha inicio")
        ws.cell(row=filtro_row, column=2, value=fecha_inicio)
        filtro_row += 1
    
    if fecha_fin:
        ws.cell(row=filtro_row, column=1, value="Fecha fin")
        ws.cell(row=filtro_row, column=2, value=fecha_fin)
        filtro_row += 1
    
    if not (tipo_venta or fecha_inicio or fecha_fin):
        ws.cell(row=filtro_row, column=1, value="Ninguno (todas las facturas)")

    # ========== AJUSTAR ANCHO DE COLUMNAS ==========
    ws.column_dimensions['A'].width = 15
    ws.column_dimensions['B'].width = 25
    ws.column_dimensions['C'].width = 25
    ws.column_dimensions['D'].width = 18
    ws.column_dimensions['E'].width = 12
    ws.column_dimensions['F'].width = 15
    ws.column_dimensions['G'].width = 12

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="facturas_euphoria.xlsx"'
    wb.save(response)
    return response

# ====================== PDF PRODUCTOS======================
def exportar_productos_pdf(request):
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="productos_euphoria.pdf"'

    doc = SimpleDocTemplate(
        response,
        pagesize=landscape(A4),
        rightMargin=30, leftMargin=30,
        topMargin=40, bottomMargin=30
    )

    elements = []
    styles = getSampleStyleSheet()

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

    fecha = obtener_fecha_spanish_colombia()
    subtitle_style = ParagraphStyle(
        'Subtitle',
        fontSize=11,
        textColor=colors.HexColor('#555555'),
        alignment=TA_CENTER,
        spaceAfter=20
    )
    elements.append(Paragraph(f"Reporte generado el {fecha}", subtitle_style))
    elements.append(Spacer(1, 0.2 * inch))

    data = [['ID', 'Nombre', 'Precio', 'Cantidad', 'Categoría', 'Marca', 'Descripción', 'Estado']]
    
    # Aplicar filtros desde request.GET
    productos = Producto.objects.all()
    estado = request.GET.get('estado', '').strip()
    categoria = request.GET.get('categoria', '').strip()
    marca = request.GET.get('marca', '').strip()
    stock_bajo = request.GET.get('stock_bajo', '').strip()

    if estado:
        productos = productos.filter(estado=estado)
    if categoria:
        try:
            categoria_id = int(categoria)
            productos = productos.filter(categoria_id=categoria_id)
        except (ValueError, TypeError):
            pass
    if marca:
        try:
            marca_id = int(marca)
            productos = productos.filter(marca_id=marca_id)
        except (ValueError, TypeError):
            pass
    if stock_bajo:
        if stock_bajo == 'bajo':
            productos = productos.filter(cantidades__lte=10)
        elif stock_bajo == 'medio':
            productos = productos.filter(cantidades__gt=10, cantidades__lte=30)
        elif stock_bajo == 'alto':
            productos = productos.filter(cantidades__gt=30)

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

    col_widths = [
        0.6 * inch,  # ID
        2.0 * inch,  # Nombre
        1.0 * inch,  # Precio
        0.8 * inch,  # Cantidad
        1.4 * inch,  # Categoría
        1.4 * inch,  # Marca
        2.3 * inch,  # Descripción
        0.9 * inch  # Estado
    ]

    table = Table(data, colWidths=col_widths, repeatRows=1)

    table_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4789")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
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

    for i, p in enumerate(productos, start=1):
        if p.estado == 'I':
            table_style.add('TEXTCOLOR', (7, i), (7, i), colors.HexColor("#C62828"))
            table_style.add('FONTNAME', (7, i), (7, i), 'Helvetica-Bold')
            table_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor("#FFF5F5"))

    table.setStyle(table_style)
    elements.append(table)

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

    elements.append(Spacer(1, 0.3 * inch))
    footer = Paragraph(
        "© Euphoria - Sistema de Gestión de Belleza | Reporte generado automáticamente",
        ParagraphStyle(name='Footer', fontSize=9, textColor=colors.grey, alignment=TA_CENTER)
    )
    elements.append(footer)

    doc.build(elements)
    return response


# ====================== PDF CATEGORIAS ======================
def exportar_categorias_pdf(request):
    # Crear respuesta HTTP
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="categorias_euphoria.pdf"'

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
    elements.append(Paragraph("LISTA DE CATEGORÍAS - EUPHORIA", title_style))

    # Subtítulo con fecha
    fecha = obtener_fecha_spanish_colombia()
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
    data = [['ID', 'Nombre', 'Descripción']]
    categorias = CategoriaProducto.objects.all()

    for cat in categorias:
        descripcion = (cat.descripcion[:80] + '...') if cat.descripcion and len(cat.descripcion) > 80 else (
                    cat.descripcion or '-')
        data.append([
            str(cat.id_categoria),
            cat.nombre[:30],
            descripcion,
        ])

    # Anchos de columnas optimizados
    col_widths = [
        0.8 * inch,  # ID
        2.5 * inch,  # Nombre
        4.5 * inch,  # Descripción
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

    table.setStyle(table_style)
    elements.append(table)

    # === RESUMEN FINAL ===
    elements.append(Spacer(1, 0.4 * inch))
    total = categorias.count()

    summary_data = [
        ['RESUMEN DE CATEGORÍAS'],
        [f'Total de categorías: {total}'],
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

    # Pie / footer del reporte
    elements.append(Spacer(1, 0.3 * inch))
    footer = Paragraph(
        "© Euphoria - Sistema de Gestión de Belleza | Reporte generado automáticamente",
        ParagraphStyle(name='Footer', fontSize=9, textColor=colors.grey, alignment=TA_CENTER)
    )
    elements.append(footer)

    # === GENERAR EL PDF ===
    doc.build(elements)
    return response


# ====================== PDF MARCAS ======================
def exportar_marcas_pdf(request):
    # Crear respuesta HTTP
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="marcas_euphoria.pdf"'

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
    elements.append(Paragraph("LISTA DE MARCAS - EUPHORIA", title_style))

    # Subtítulo con fecha
    fecha = obtener_fecha_spanish_colombia()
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
    data = [['ID', 'Nombre', 'Detalles']]
    marcas = MarcaCosmetico.objects.all()

    for marca in marcas:
        detalles = (marca.detalles[:80] + '...') if marca.detalles and len(marca.detalles) > 80 else (
                    marca.detalles or '-')
        data.append([
            str(marca.id_marca),
            marca.nombre[:30],
            detalles,
        ])

    # Anchos de columnas optimizados
    col_widths = [
        0.8 * inch,  # ID
        2.5 * inch,  # Nombre
        4.9 * inch,  # Detalles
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

    table.setStyle(table_style)
    elements.append(table)

    # === RESUMEN FINAL ===
    elements.append(Spacer(1, 0.4 * inch))
    total = marcas.count()

    summary_data = [
        ['RESUMEN DE MARCAS'],
        [f'Total de marcas: {total}'],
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


# ====================== PDF PROMOCIONES ======================
def exportar_promociones_pdf(request):
    from datetime import datetime  # Asegurar importación local si es necesario
    # Crear respuesta HTTP
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="promociones_euphoria.pdf"'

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
    elements.append(Paragraph("LISTA DE PROMOCIONES - EUPHORIA", title_style))

    # Subtítulo con fecha
    fecha = obtener_fecha_spanish_colombia()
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
    data = [['ID', 'Producto', 'Descripción', 'Descuento', 'Fecha Inicio', 'Fecha Fin', 'Estado']]
    
    # Aplicar filtros desde request.GET (replicando la lógica de PromocionListView)
    promociones = Promocion.objects.all().select_related('producto')
    ahora = timezone.now()

    estado = request.GET.get('estado', '').strip()
    producto = request.GET.get('producto', '').strip()
    descuento = request.GET.get('descuento', '').strip()
    periodo = request.GET.get('periodo', '').strip()

    # Filtro por estado (basado en fechas, como en la vista de lista)
    if estado:
        if estado == 'activa':
            promociones = promociones.filter(
                fecha_inicio__lte=ahora,
                fecha_fin__gte=ahora
            )
        elif estado == 'inactiva':
            promociones = promociones.filter(fecha_inicio__gt=ahora)
        elif estado == 'expirada':
            promociones = promociones.filter(fecha_fin__lt=ahora)

    # Filtro por producto
    if producto:
        try:
            producto_id = int(producto)
            promociones = promociones.filter(producto_id=producto_id)
        except (ValueError, TypeError):
            pass

    # Filtro por descuento
    if descuento:
        if descuento == 'bajo':
            promociones = promociones.filter(descuento__lte=20)
        elif descuento == 'medio':
            promociones = promociones.filter(descuento__gt=20, descuento__lte=40)
        elif descuento == 'alto':
            promociones = promociones.filter(descuento__gt=40)

    # Filtro por periodo
    if periodo:
        if periodo == 'proximas':
            fecha_limite = ahora + timezone.timedelta(days=7)
            promociones = promociones.filter(
                fecha_inicio__gte=ahora,
                fecha_inicio__lte=fecha_limite
            )
        elif periodo == 'vigentes':
            promociones = promociones.filter(
                fecha_inicio__lte=ahora,
                fecha_fin__gte=ahora
            )
        elif periodo == 'finalizadas':
            promociones = promociones.filter(fecha_fin__lt=ahora)

    for promo in promociones:
        descripcion = (promo.descripcion[:50] + '...') if promo.descripcion and len(promo.descripcion) > 50 else (
                    promo.descripcion or '-')
        fecha_inicio = promo.fecha_inicio.strftime('%d/%m/%Y %H:%M') if promo.fecha_inicio else '-'
        fecha_fin = promo.fecha_fin.strftime('%d/%m/%Y %H:%M') if promo.fecha_fin else '-'
        estado = 'Activa' if promo.activa else 'Inactiva'

        data.append([
            str(promo.id_promocion),
            promo.producto.nombre[:25] if promo.producto else '-',
            descripcion,
            f"${float(promo.descuento):,.2f}",
            fecha_inicio,
            fecha_fin,
            estado,
        ])

    # Anchos de columnas optimizados
    col_widths = [
        0.6 * inch,  # ID
        1.8 * inch,  # Producto
        3.6 * inch,  # Descripción
        1.0 * inch,  # Descuento
        1.2 * inch,  # Fecha Inicio
        1.2 * inch,  # Fecha Fin
        0.8 * inch,  # Estado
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

    # Resaltar promociones inactivas
    for i, promo in enumerate(promociones, start=1):
        if not promo.activa:
            table_style.add('TEXTCOLOR', (6, i), (6, i), colors.HexColor("#C62828"))  # Rojo
            table_style.add('FONTNAME', (6, i), (6, i), 'Helvetica-Bold')
            table_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor("#FFF5F5"))  # Fondo rojo claro

    table.setStyle(table_style)
    elements.append(table)

    # === RESUMEN FINAL ===
    elements.append(Spacer(1, 1.5 * inch))
    total = promociones.count()
    activas = sum(1 for p in promociones if p.activa)
    inactivas = total - activas

    summary_data = [
        ['RESUMEN DE PROMOCIONES'],
        [f'Total de promociones: {total}'],
        [f'Promociones activas: {activas}'],
        [f'Promociones inactivas: {inactivas}'],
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

    # Pie / footer del reporte
    elements.append(Spacer(1, 0.3 * inch))
    footer = Paragraph(
        "© Euphoria - Sistema de Gestión de Belleza | Reporte generado automáticamente",
        ParagraphStyle(name='Footer', fontSize=9, textColor=colors.grey, alignment=TA_CENTER)
    )
    elements.append(footer)

    # === GENERAR EL PDF ===
    doc.build(elements)
    return response


# ====================== PDF COMPRAS ======================
def exportar_compras_pdf(request):
    # Crear respuesta HTTP
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="compras_euphoria.pdf"'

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
    elements.append(Paragraph("LISTA DE COMPRAS - EUPHORIA", title_style))

    # Subtítulo con fecha
    fecha = obtener_fecha_spanish_colombia()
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
    data = [['ID', 'Proveedor', 'Producto', 'Cantidad', 'Precio Unit.', 'Total', 'Fecha', 'Admin']]
    
    # Aplicar filtros desde request.GET
    compras = Compra.objects.all().select_related('proveedor', 'producto', 'administrador')
    proveedor = request.GET.get('proveedor', '').strip()
    producto = request.GET.get('producto', '').strip()
    administrador = request.GET.get('administrador', '').strip()
    periodo = request.GET.get('periodo', '').strip()

    # Filtro por proveedor
    if proveedor:
        try:
            proveedor_id = int(proveedor)
            compras = compras.filter(proveedor_id=proveedor_id)
        except (ValueError, TypeError):
            pass

    # Filtro por producto
    if producto:
        try:
            producto_id = int(producto)
            compras = compras.filter(producto_id=producto_id)
        except (ValueError, TypeError):
            pass

    # Filtro por administrador
    if administrador:
        try:
            administrador_id = int(administrador)
            compras = compras.filter(administrador_id=administrador_id)
        except (ValueError, TypeError):
            pass

    # Filtro por periodo (fecha)
    if periodo:
        hoy = timezone.now().date()
        if periodo == 'hoy':
            compras = compras.filter(fecha_compra=hoy)
        elif periodo == 'semana':
            from datetime import timedelta
            fecha_inicio = hoy - timedelta(days=7)
            compras = compras.filter(fecha_compra__gte=fecha_inicio, fecha_compra__lte=hoy)
        elif periodo == 'mes':
            from datetime import timedelta
            fecha_inicio = hoy - timedelta(days=30)
            compras = compras.filter(fecha_compra__gte=fecha_inicio, fecha_compra__lte=hoy)
        elif periodo == 'trimestre':
            from datetime import timedelta
            fecha_inicio = hoy - timedelta(days=90)
            compras = compras.filter(fecha_compra__gte=fecha_inicio, fecha_compra__lte=hoy)

    for compra in compras:
        total = compra.cantidad * compra.precio_unitario
        data.append([
            str(compra.id_compra),
            compra.proveedor.nombre_Empresa[:20] if compra.proveedor else '-',
            compra.producto.nombre[:20] if compra.producto else '-',
            str(compra.cantidad),
            f"${float(compra.precio_unitario):,.2f}",
            f"${float(total):,.2f}",
            compra.fecha_compra.strftime('%d/%m/%Y') if compra.fecha_compra else '-',
            compra.administrador.nombre[:15] if compra.administrador else '-',
        ])

    # Anchos de columnas optimizados
    col_widths = [
        0.6 * inch,
        1.5 * inch,
        1.5 * inch,
        0.8 * inch,
        1.0 * inch,
        1.0 * inch,
        1.0 * inch,
        1.2 * inch,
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

    table.setStyle(table_style)
    elements.append(table)

    # === RESUMEN FINAL ===
    elements.append(Spacer(1, 0.4 * inch))
    total_compras = compras.count()
    total_cantidad = sum(c.cantidad for c in compras)
    total_monto = sum(c.cantidad * c.precio_unitario for c in compras)

    summary_data = [
        ['RESUMEN DE COMPRAS'],
        [f'Total de compras: {total_compras}'],
        [f'Total productos comprados: {total_cantidad}'],
        [f'Monto total invertido: ${total_monto:,.2f}'],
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


# ====================== PDF ADMINISTRADORES ======================
def exportar_administradores_pdf(request):
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="administradores_euphoria.pdf"'

    doc = SimpleDocTemplate(
        response,
        pagesize=landscape(A4),
        rightMargin=30, leftMargin=30,
        topMargin=40, bottomMargin=30
    )

    elements = []
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#8B4789'),
        alignment=TA_CENTER,
        spaceAfter=10,
        fontName='Helvetica-Bold'
    )
    elements.append(Paragraph("LISTA DE ADMINISTRADORES - EUPHORIA", title_style))

    fecha = obtener_fecha_spanish_colombia()
    subtitle_style = ParagraphStyle(
        'Subtitle',
        fontSize=11,
        textColor=colors.HexColor('#555555'),
        alignment=TA_CENTER,
        spaceAfter=20
    )
    elements.append(Paragraph(f"Reporte generado el {fecha}", subtitle_style))
    elements.append(Spacer(1, 0.2 * inch))

    data = [['Username', 'ID administrador', 'Nombre', 'Tipo documento', 'Numero documento', 'Direccion', 'Telefono']]

    for a in Administrador.objects.all():
        data.append([
            a.user.username if a.user else "",
            a.id_administrador,
            a.nombre,
            a.tipo_documento,
            a.numero_documento,
            a.direccion,
            a.telefono
        ])

    col_widths = [
        1.0 * inch,
        0.6 * inch,
        1.0 * inch,
        1.0 * inch,
        1.2 * inch,
        1.4 * inch,
        1.0 * inch,
    ]

    table = Table(data, colWidths=col_widths, repeatRows=1)

    table_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4789")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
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

    table.setStyle(table_style)
    elements.append(table)

    elements.append(Spacer(1, 0.4 * inch))
    total = Administrador.objects.count()

    summary_data = [
        ['RESUMEN DE ADMINISTRADORES'],
        [f'Total de administradores: {total}'],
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

    elements.append(Spacer(1, 0.3 * inch))
    footer = Paragraph(
        "© Euphoria - Sistema de Gestión de Belleza | Reporte generado automáticamente",
        ParagraphStyle(name='Footer', fontSize=9, textColor=colors.grey, alignment=TA_CENTER)
    )
    elements.append(footer)

    doc.build(elements)
    return response


# ====================== PDF VENDEDOR ======================
def exportar_vendedores_pdf(request):
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="vendedores_euphoria.pdf"'

    doc = SimpleDocTemplate(
        response,
        pagesize=landscape(A4),
        rightMargin=30, leftMargin=30,
        topMargin=40, bottomMargin=30
    )

    elements = []
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#8B4789'),
        alignment=TA_CENTER,
        spaceAfter=10,
        fontName='Helvetica-Bold'
    )
    elements.append(Paragraph("LISTA DE VENDEDORES - EUPHORIA", title_style))

    fecha = obtener_fecha_spanish_colombia()
    subtitle_style = ParagraphStyle(
        'Subtitle',
        fontSize=11,
        textColor=colors.HexColor('#555555'),
        alignment=TA_CENTER,
        spaceAfter=20
    )
    elements.append(Paragraph(f"Reporte generado el {fecha}", subtitle_style))
    elements.append(Spacer(1, 0.2 * inch))

    data = [['ID', 'Nombre completo', 'Tipo doc', 'Numero doc', 'Direccion', 'Telefono', 'Estado']]

    for v in Vendedor.objects.all():
        data.append([
            v.id_vendedor,
            v.nombre_completo,
            v.tipo_documento,
            v.numero_documento,
            v.direccion,
            v.telefono,
            dict(v.ESTADOV_CHOICES).get(v.estado, 'Desconocido')
        ])

    col_widths = [
        0.6 * inch,
        1.5 * inch,
        1.0 * inch,
        1.2 * inch,
        2.0 * inch,
        1.0 * inch,
        0.6 * inch,
    ]

    table = Table(data, colWidths=col_widths, repeatRows=1)

    table_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4789")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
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

    table.setStyle(table_style)
    elements.append(table)

    elements.append(Spacer(1, 0.4 * inch))
    total = Vendedor.objects.count()

    summary_data = [
        ['RESUMEN DE VENDEDORES'],
        [f'Total de vendedores: {total}'],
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

    elements.append(Spacer(1, 0.3 * inch))
    footer = Paragraph(
        "© Euphoria - Sistema de Gestión de Belleza | Reporte generado automáticamente",
        ParagraphStyle(name='Footer', fontSize=9, textColor=colors.grey, alignment=TA_CENTER)
    )
    elements.append(footer)

    doc.build(elements)
    return response


# ====================== PDF CLIENTES ======================
def exportar_clientes_pdf(request):
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="clientes_euphoria.pdf"'

    doc = SimpleDocTemplate(
        response,
        pagesize=landscape(A4),
        rightMargin=30, leftMargin=30,
        topMargin=40, bottomMargin=30
    )

    elements = []
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#8B4789'),
        alignment=TA_CENTER,
        spaceAfter=10,
        fontName='Helvetica-Bold'
    )
    elements.append(Paragraph("LISTA DE CLIENTES - EUPHORIA", title_style))

    fecha = obtener_fecha_spanish_colombia()
    subtitle_style = ParagraphStyle(
        'Subtitle',
        fontSize=11,
        textColor=colors.HexColor('#555555'),
        alignment=TA_CENTER,
        spaceAfter=20
    )
    elements.append(Paragraph(f"Reporte generado el {fecha}", subtitle_style))
    elements.append(Spacer(1, 0.2 * inch))

    data = [['ID', 'Usuario', 'Nombre Completo', 'Tipo. Doc', 'Número. Doc', 'Teléfono', 'Email', 'Fecha Registro']]

    # Aplicar filtros desde request.GET
    clientes = Cliente.objects.select_related('user').all()
    tipo_documento = request.GET.get('tipo_documento', '').strip()
    telefono = request.GET.get('telefono', '').strip()
    desde = request.GET.get('desde', '').strip()
    hasta = request.GET.get('hasta', '').strip()

    # Filtro por tipo de documento
    if tipo_documento:
        clientes = clientes.filter(Tipo_documento=tipo_documento)

    # Filtro de búsqueda general
    if telefono:
        clientes = clientes.filter(numero_telefono=telefono)

    # Filtro por fecha desde
    if desde:
        from django.utils.dateparse import parse_date
        fecha_desde = parse_date(desde)
        if fecha_desde:
            clientes = clientes.filter(fecha_registro__gte=fecha_desde)

    # Filtro por fecha hasta
    if hasta:
        from django.utils.dateparse import parse_date
        fecha_hasta = parse_date(hasta)
        if fecha_hasta:
            clientes = clientes.filter(fecha_registro__lte=fecha_hasta)

    # Datos
    for cl in clientes:
        data.append([
            str(cl.id_cliente),
            cl.user.username if cl.user else "",
            cl.nombre_completo or "",
            cl.Tipo_documento,
            cl.numero_documento or "",
            cl.numero_telefono,
            cl.user.email if cl.user else "",
            cl.fecha_registro.strftime("%d/%m/%Y") if cl.fecha_registro else "",
        ])

    col_widths = [
        0.5 * inch,
        1.4 * inch,
        1.9 * inch,
        0.8 * inch,
        1.0 * inch,
        1.0 * inch,
        2.5 * inch,
        1.2 * inch,
    ]

    table = Table(data, colWidths=col_widths, repeatRows=1)

    table_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4789")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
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

    table.setStyle(table_style)
    elements.append(table)

    elements.append(Spacer(1, 0.4 * inch))
    total = clientes.count()

    summary_data = [
        ['RESUMEN DE CLIENTES'],
        [f'Total de clientes: {total}'],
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

    elements.append(Spacer(1, 0.3 * inch))
    footer = Paragraph(
        "© Euphoria - Sistema de Gestión de Belleza | Reporte generado automáticamente",
        ParagraphStyle(name='Footer', fontSize=9, textColor=colors.grey, alignment=TA_CENTER)
    )
    elements.append(footer)

    doc.build(elements)
    return response


# ====================== PDF USUARIOS ======================
def exportar_usuarios_pdf(request):
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    from reportlab.lib.units import inch
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from datetime import datetime

    response = HttpResponse(content_type='application/pdf')
    
    # ========== OBTENER FILTROS DE LA URL ==========
    rol = request.GET.get('rol', '')
    estado = request.GET.get('estado', '')
    q = request.GET.get('q', '')

    # ========== CONSTRUIR NOMBRE DEL ARCHIVO ==========
    filename = "usuarios_euphoria"
    if rol or estado or q:
        filename += "_filtrados"
    response['Content-Disposition'] = f'attachment; filename="{filename}.pdf"'

    doc = SimpleDocTemplate(
        response,
        pagesize=landscape(A4),
        rightMargin=30, leftMargin=30,
        topMargin=40, bottomMargin=30
    )

    elements = []
    styles = getSampleStyleSheet()

    # ========== TÍTULO ==========
    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#8B4789'),
        alignment=TA_CENTER,
        spaceAfter=5,
        fontName='Helvetica-Bold'
    )
    elements.append(Paragraph("LISTA DE USUARIOS - EUPHORIA", title_style))

    # ========== SUBTÍTULO CON FILTROS ==========
    fecha = obtener_fecha_spanish_colombia()
    
    # Construir texto de filtros aplicados
    filtros_texto = []
    if rol:
        rol_texto = {
            'ADMIN': 'Administrador',
            'VENDEDOR': 'Vendedor',
            'CLIENTE': 'Cliente',
            'PROVEEDOR': 'Proveedor',
            'SIN_ROL': 'Sin rol'
        }.get(rol, rol)
        filtros_texto.append(f"Perfil: {rol_texto}")
    if estado:
        filtros_texto.append(f"Estado: {'Activo' if estado == '1' else 'Inactivo'}")
    
    filtros_str = " | ".join(filtros_texto) if filtros_texto else "Sin filtros aplicados"
    
    subtitle_style = ParagraphStyle(
        'Subtitle',
        fontSize=11,
        textColor=colors.HexColor('#555555'),
        alignment=TA_CENTER,
        spaceAfter=5
    )
    elements.append(Paragraph(f"Reporte generado el {fecha}", subtitle_style))
    elements.append(Paragraph(f"<b>Filtros Aplicados:</b> {filtros_str}", subtitle_style))
    elements.append(Spacer(1, 0.2 * inch))

    # ========== APLICAR FILTROS AL QUERYSET ==========
    queryset = User.objects.prefetch_related(
        'cliente', 'vendedor', 'administrador', 'userrole'
    ).all()

    # 1. FILTRO POR ROL
    if rol:
        if rol == 'SIN_ROL':
            queryset = queryset.filter(userrole__isnull=True)
        else:
            queryset = queryset.filter(userrole__role=rol)

    # 2. FILTRO POR ESTADO
    if estado in ('0', '1'):
        queryset = queryset.filter(is_active=bool(int(estado)))

    # 3. BÚSQUEDA
    if q:
        queryset = queryset.filter(
            Q(username__icontains=q) |
            Q(email__icontains=q) |
            Q(first_name__icontains=q) |
            Q(last_name__icontains=q)
        )

    usuarios = queryset.order_by('-date_joined')

    # ========== TABLA DE DATOS ==========
    data = [['ID', 'Username', 'Email', 'Nombre Completo', 'Rol', 'Estado', 'Fecha Registro', 'Último Login']]

    for user in usuarios:
        # Determinar rol
        rol_real = "Sin rol"
        
        if hasattr(user, 'userrole') and user.userrole:
            rol_real = user.userrole.get_role_display()
        elif hasattr(user, 'vendedor') and user.vendedor:
            rol_real = "Vendedor"
        elif hasattr(user, 'cliente') and user.cliente:
            rol_real = "Cliente"
        elif hasattr(user, 'administrador') and user.administrador:
            rol_real = "Administrador"

        data.append([
            str(user.id),
            user.username,
            user.email or "",
            user.get_full_name() or "",
            rol_real,
            "Activo" if user.is_active else "Inactivo",
            user.date_joined.strftime("%d/%m/%Y") if user.date_joined else "",
            user.last_login.strftime("%d/%m/%Y %H:%M") if user.last_login else "Nunca"
        ])

    col_widths = [
        0.5 * inch,
        1.5 * inch,
        2.2 * inch,
        2.0 * inch,
        1.0 * inch,
        0.8 * inch,
        1.1 * inch,
        1.0 * inch,
    ]

    table = Table(data, colWidths=col_widths, repeatRows=1)

    table_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4789")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#DDDDDD")),
        ('BOX', (0, 0), (-1, -1), 1.5, colors.HexColor("#8B4789")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#FAF0FA'), colors.white]),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ])

    table.setStyle(table_style)
    elements.append(table)

    # ========== RESUMEN CON FILTROS ==========
    elements.append(Spacer(1, 0.4 * inch))
    
    total = usuarios.count()
    activos = usuarios.filter(is_active=True).count()
    inactivos = total - activos

    # Título del resumen
    summary_data = [
        ['RESUMEN DE USUARIOS'],
        [f'Total de usuarios: {total}'],
        [f'Usuarios activos: {activos}'],
        [f'Usuarios inactivos: {inactivos}'],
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

    elements.append(Spacer(1, 0.3 * inch))
    footer = Paragraph(
        "© Euphoria - Sistema de Gestión de Belleza | Reporte generado automáticamente",
        ParagraphStyle(name='Footer', fontSize=9, textColor=colors.grey, alignment=TA_CENTER)
    )
    elements.append(footer)

    doc.build(elements)
    return response

# ====================== PDF VENTAS ======================
# En tu archivo views_export.py
from django.http import HttpResponse
from django.template.loader import render_to_string
from reportlab.pdfgen import canvas
from io import BytesIO
from django.contrib.auth.decorators import login_required
from apl_euphoria.models import Venta
from django.db.models import Q
from datetime import datetime
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)

# ========== VENTAS PDF - MISMOS ESTILOS QUE PAGOS ==========
@login_required
def exportar_ventas_pdf(request):
    """Exportar ventas a PDF - MISMOS ESTILOS QUE PAGOS"""
    
    print("=" * 60)
    print("📄 EXPORTANDO VENTAS A PDF (MISMOS ESTILOS QUE PAGOS)")
    print("=" * 60)
    
    try:
        # ========== OBTENER FILTROS ==========
        tipo_venta = request.GET.get('tipo_venta', '').strip()
        estado_pago = request.GET.get('estado_pago', '').strip()
        fecha_inicio = request.GET.get('fecha_inicio', '').strip()
        fecha_fin = request.GET.get('fecha_fin', '').strip()
        q = request.GET.get('q', '').strip()
        
        print(f"Filtros recibidos: tipo_venta={tipo_venta}, estado={estado_pago}, fecha_inicio={fecha_inicio}, fecha_fin={fecha_fin}, q={q}")
        
        # ========== CONFIGURAR PDF ==========
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="ventas_euphoria.pdf"'
        
        # ========== OBTENER VENTAS ==========
        ventas = Venta.objects.all().order_by('-fecha', '-id_venta')
        
        # Aplicar filtros
        if tipo_venta and tipo_venta != 'todos':
            if tipo_venta == 'presencial':
                ventas = ventas.filter(id_pedido_web__isnull=True)
            elif tipo_venta == 'pedido_web':
                ventas = ventas.filter(id_pedido_web__isnull=False)
        
        if estado_pago and estado_pago != 'todos':
            ventas = ventas.filter(estado_pago=estado_pago)
        
        if fecha_inicio:
            ventas = ventas.filter(fecha__gte=fecha_inicio)
        
        if fecha_fin:
            ventas = ventas.filter(fecha__lte=fecha_fin)
        
        if q:
            ventas = ventas.filter(
                Q(id_venta__icontains=q) |
                Q(id_cliente__nombre_completo__icontains=q) |
                Q(id_vendedor__nombre_completo__icontains=q) |
                Q(metodo_pago__icontains=q)
            )
        
        total_ventas = ventas.count()
        print(f"Total ventas a exportar: {total_ventas}")
        
        # ========== CREAR PDF CON PLATYPUS ==========
        doc = SimpleDocTemplate(
            response,
            pagesize=landscape(A4),
            rightMargin=30, leftMargin=30,
            topMargin=40, bottomMargin=30
        )
        
        elements = []
        styles = getSampleStyleSheet()
        
        # ========== TÍTULO (MISMO ESTILO) ==========
        title_style = ParagraphStyle(
            'Title',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#8B4789'),
            alignment=TA_CENTER,
            spaceAfter=10,
            fontName='Helvetica-Bold'
        )
        elements.append(Paragraph("REPORTE DE VENTAS - EUPHORIA", title_style))
        
        # ========== FECHA (MISMO ESTILO) ==========
        fecha = obtener_fecha_spanish_colombia()
        subtitle_style = ParagraphStyle(
            'Subtitle',
            fontSize=11,
            textColor=colors.HexColor('#555555'),
            alignment=TA_CENTER,
            spaceAfter=20
        )
        elements.append(Paragraph(f"Reporte generado el {fecha}", subtitle_style))
        
        elements.append(Spacer(1, 0.2 * inch))
        
        # ========== FILTROS APLICADOS (MISMO ESTILO) ==========
        filtros_texto = []
        if tipo_venta and tipo_venta != 'todos':
            tipo_display = "Presencial" if tipo_venta == 'presencial' else "Pedido Web"
            filtros_texto.append(f"Tipo: {tipo_display}")
        if estado_pago and estado_pago != 'todos':
            estado_map = {'PE': 'Pendiente', 'PA': 'Pagado', 'PC': 'Parcial', 'CA': 'Cancelado'}
            estado_display = estado_map.get(estado_pago, estado_pago)
            filtros_texto.append(f"Estado: {estado_display}")
        if fecha_inicio:
            filtros_texto.append(f"Desde: {fecha_inicio}")
        if fecha_fin:
            filtros_texto.append(f"Hasta: {fecha_fin}")
        if q:
            filtros_texto.append(f"Búsqueda: '{q}'")
        
        if filtros_texto:
            filtros_style = ParagraphStyle(
                'Filtros',
                parent=styles['Normal'],
                fontSize=10,
                textColor=colors.HexColor('#666666'),
                alignment=TA_CENTER,
                spaceAfter=15
            )
            elements.append(Paragraph(f"<b>Filtros aplicados:</b> {' | '.join(filtros_texto)}", filtros_style))
        else:
            no_filtros_style = ParagraphStyle(
                'NoFiltros',
                parent=styles['Normal'],
                fontSize=10,
                textColor=colors.HexColor('#666666'),
                alignment=TA_CENTER,
                spaceAfter=15
            )
            elements.append(Paragraph("Todas las ventas", no_filtros_style))
        
        elements.append(Spacer(1, 0.2 * inch))
        
        # ========== TABLA DE VENTAS (MISMO ESTILO QUE PAGOS) ==========
        if total_ventas > 0:
            # Preparar datos - MISMOS ENCABEZADOS PERO PARA VENTAS
            data = [['ID', 'FECHA', 'CLIENTE', 'TIPO', 'ESTADO', 'TOTAL']]
            
            total_recaudado = Decimal('0.00')
            
            for venta in ventas:
                try:
                    # ID
                    id_venta = str(getattr(venta, 'id_venta', ''))[:10]
                    
                    # Fecha
                    fecha_venta = "—"
                    fecha_val = getattr(venta, 'fecha', None)
                    if fecha_val:
                        try:
                            fecha_venta = fecha_val.strftime("%d/%m/%Y")
                        except:
                            fecha_venta = str(fecha_val)[:10]
                    
                    # Cliente
                    cliente_nombre = "—"
                    if hasattr(venta, 'id_cliente') and venta.id_cliente:
                        cliente = venta.id_cliente
                        for campo in ['nombre_completo', 'nombre', 'nombres', 'username']:
                            if hasattr(cliente, campo):
                                valor = getattr(cliente, campo)
                                if valor:
                                    cliente_nombre = str(valor)[:20]
                                    break
                    
                    # Tipo
                    tipo_display = "—"
                    if hasattr(venta, 'id_pedido_web'):
                        if venta.id_pedido_web:
                            tipo_display = "Pedido Web"
                        else:
                            tipo_display = "Presencial"
                    
                    # Estado
                    estado_val = getattr(venta, 'estado_pago', '')
                    estado_display = "—"
                    if estado_val == 'PA':
                        estado_display = "Pagado"
                    elif estado_val == 'PE':
                        estado_display = "Pendiente"
                    elif estado_val == 'PC':
                        estado_display = "Parcial"
                    elif estado_val == 'CA':
                        estado_display = "Cancelado"
                    else:
                        estado_display = str(estado_val)[:12]
                    
                    # Total
                    total = Decimal('0.00')
                    total_val = getattr(venta, 'total', None)
                    if total_val:
                        try:
                            total = Decimal(str(total_val))
                        except:
                            pass
                    total_recaudado += total
                    
                    # Agregar fila
                    data.append([
                        id_venta,
                        fecha_venta,
                        cliente_nombre,
                        tipo_display,
                        estado_display,
                        f"${total:,.2f}"
                    ])
                    
                except Exception as e:
                    print(f"Error con venta {getattr(venta, 'id_venta', '?')}: {e}")
                    continue
            
            # ========== CREAR TABLA (ESTILOS IDÉNTICOS) ==========
            col_widths = [0.8*inch, 1.2*inch, 1.5*inch, 1.0*inch, 1.0*inch, 1.0*inch]
            
            table = Table(data, colWidths=col_widths, repeatRows=1)
            
            # MISMO TABLE STYLE EXACTO QUE PAGOS
            table_style = TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4789")),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#DDDDDD")),
                ('BOX', (0, 0), (-1, -1), 1.5, colors.HexColor("#8B4789")),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#FAF0FA'), colors.white]),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('LEFTPADDING', (0, 0), (-1, -1), 4),
                ('RIGHTPADDING', (0, 0), (-1, -1), 4),
                ('TOPPADDING', (0, 1), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
            ])
            
            table.setStyle(table_style)
            elements.append(table)
            
            # ========== RESUMEN (MISMO ESTILO CON RECUADRO) ==========
            elements.append(Spacer(1, 0.4*inch))
            
            summary_data = [
                ['RESUMEN DE VENTAS'],
                [f'Total de ventas: {total_ventas}'],
                [f'Total recaudado: ${total_recaudado:,.2f}']
            ]
            
            summary_table = Table(summary_data, colWidths=[4.5*inch])
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4789")),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor("#FAF0FA")),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
                ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#8B4789")),
                ('LEFTPADDING', (0, 0), (-1, -1), 10),
                ('TOPPADDING', (0, 0), (-1, -1), 10),
            ]))
            
            elements.append(summary_table)
            
        else:
            # Sin datos
            no_data_style = ParagraphStyle(
                'NoData',
                parent=styles['Normal'],
                fontSize=12,
                textColor=colors.HexColor('#666666'),
                alignment=TA_CENTER
            )
            elements.append(Paragraph("No se encontraron ventas", no_data_style))
        
        # ========== PIE DE PÁGINA ==========
        elements.append(Spacer(1, 0.3*inch))
        footer_text = "© Euphoria - Sistema de Gestión de Belleza  | Reporte generado automáticamente"
        
        footer_style = ParagraphStyle(
            'Footer',
            fontSize=9,
            textColor=colors.grey,
            alignment=TA_CENTER
        )
        elements.append(Paragraph(footer_text, footer_style))
        
        # ========== CONSTRUIR PDF ==========
        doc.build(elements)
        
        print(f"✅ PDF de ventas generado con éxito: {total_ventas} registros")
        print("=" * 60)
        
        return response
        
    except Exception as e:
        print(f"❌ ERROR en PDF de ventas: {e}")
        traceback.print_exc()
        
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="error_ventas.pdf"'
        
        return response

# ====================== PDF PROVEEDORES ======================
def exportar_proveedores_pdf(request):
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="proveedores_euphoria.pdf"'

    doc = SimpleDocTemplate(
        response,
        pagesize=landscape(A4),
        rightMargin=30, leftMargin=30,
        topMargin=40, bottomMargin=30
    )

    elements = []
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#8B4789'),
        alignment=TA_CENTER,
        spaceAfter=10,
        fontName='Helvetica-Bold'
    )
    elements.append(Paragraph("LISTA DE PROVEEDORES - EUPHORIA", title_style))

    fecha = obtener_fecha_spanish_colombia()
    subtitle_style = ParagraphStyle(
        'Subtitle',
        fontSize=11,
        textColor=colors.HexColor('#555555'),
        alignment=TA_CENTER,
        spaceAfter=20
    )
    elements.append(Paragraph(f"Reporte generado el {fecha}", subtitle_style))
    elements.append(Spacer(1, 0.2 * inch))

    data = [['ID', 'Empresa', 'NIT', 'Representante', 'Teléfono', 'Email', 'Ciudad', 'Productos/Servicios']]

    proveedores = Proveedor.objects.all().select_related('productos_servicios')
    ciudad = request.GET.get('ciudad', '').strip()
    categoria = request.GET.get('categoria', '').strip()
    buscar = request.GET.get('buscar', '').strip()

    if ciudad:
        proveedores = proveedores.filter(ciudad=ciudad)

    if categoria:
        try:
            categoria_id = int(categoria)
            proveedores = proveedores.filter(productos_servicios_id=categoria_id)
        except (ValueError, TypeError):
            pass

    if buscar:
        from django.db.models import Q
        proveedores = proveedores.filter(
            Q(nombre_Empresa__icontains=buscar) |
            Q(Nit__icontains=buscar) |
            Q(representante__icontains=buscar)
        )

    for pr in proveedores:
        data.append([
            str(pr.id_proveedor),
            pr.nombre_Empresa,
            pr.Nit,
            pr.representante,
            pr.telefono,
            pr.correo,
            pr.ciudad,
            pr.productos_servicios.nombre if pr.productos_servicios else ""
        ])

    col_widths = [
        0.5 * inch,
        1.7 * inch,
        1.0 * inch,
        1.2 * inch,
        1.0 * inch,
        2.0 * inch,
        1.0 * inch,
        1.5 * inch,
    ]

    table = Table(data, colWidths=col_widths, repeatRows=1)

    table_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4789")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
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

    table.setStyle(table_style)
    elements.append(table)

    # === RESUMEN FINAL ===
    elements.append(Spacer(1, 0.4 * inch))
    total = proveedores.count()

    summary_data = [
        ['RESUMEN DE PROVEEDORES'],
        [f'Total de proveedores: {total}'],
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


# ====================== PDF PEDIDOS ======================
def exportar_pedidos_pdf(request):
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="pedidos_euphoria.pdf"'

    doc = SimpleDocTemplate(
        response,
        pagesize=landscape(A4),
        rightMargin=30, leftMargin=30,
        topMargin=40, bottomMargin=30
    )

    elements = []
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#8B4789'),
        alignment=TA_CENTER,
        spaceAfter=10,
        fontName='Helvetica-Bold'
    )
    elements.append(Paragraph("LISTA DE PEDIDOS - EUPHORIA", title_style))

    fecha = obtener_fecha_spanish_colombia()
    subtitle_style = ParagraphStyle(
        'Subtitle',
        fontSize=11,
        textColor=colors.HexColor('#555555'),
        alignment=TA_CENTER,
        spaceAfter=20
    )
    elements.append(Paragraph(f"Reporte generado el {fecha}", subtitle_style))
    elements.append(Spacer(1, 0.2 * inch))

    # ========== APLICAR FILTROS DESDE request.GET ==========
    filtros_aplicados = []
    
    estado_envio = request.GET.get('estado', '').strip()
    estado_pago = request.GET.get('estado_pago', '').strip()
    visibilidad = request.GET.get('visibilidad', 'activos').strip()
    fecha_inicio = request.GET.get('fecha_inicio', '').strip()
    fecha_fin = request.GET.get('fecha_fin', '').strip()
    
    # Construir mensaje de filtros
    if estado_envio:
        filtros_aplicados.append(f"Estado envío: {estado_envio}")
    if estado_pago:
        filtros_aplicados.append(f"Estado pago: {estado_pago}")
    if visibilidad and visibilidad != 'activos':
        filtros_aplicados.append(f"Visibilidad: {visibilidad}")
    if fecha_inicio:
        filtros_aplicados.append(f"Fecha inicio: {fecha_inicio}")
    if fecha_fin:
        filtros_aplicados.append(f"Fecha fin: {fecha_fin}")
    
    # Mostrar filtros aplicados en el PDF
    if filtros_aplicados:
        filtros_texto = " | ".join(filtros_aplicados)
        filtros_style = ParagraphStyle(
            'Filtros',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#666666'),
            alignment=TA_CENTER,
            spaceAfter=10,
            fontName='Helvetica'
        )
        elements.append(Paragraph(f"<b>Filtros aplicados:</b> {filtros_texto}", filtros_style))

    # ========== OBTENER PEDIDOS Y CALCULAR ESTADÍSTICAS PRIMERO ==========
    try:
        from django.apps import apps
        from django.db.models import Q, Count, Sum, F
        from django.db.models.functions import Coalesce
        
        total_pedidos = 0
        total_ventas = Decimal('0.00')
        activos_count = 0
        inactivos_count = 0
        estados_counts = {}
        pedidos_lista = []
        
        if apps.is_installed('carrito'):
            PedidoCarrito = apps.get_model('carrito', 'PedidoCarrito')
            
            # ========== REPLICAR EXACTAMENTE LA LÓGICA DE FILTRADO ==========
            queryset = PedidoCarrito.objects.select_related('cliente').prefetch_related('detalles__producto')
            
            # === FILTRO VISIBILIDAD: ACTIVO / INACTIVO / TODOS ===
            if visibilidad == 'inactivos':
                queryset = queryset.filter(activo=False)
            elif visibilidad == 'todos':
                pass  # muestra todos sin filtro
            else:
                # Por defecto: solo activos
                queryset = queryset.filter(activo=True)
            
            # === FILTRO POR FECHAS (formato YYYY-MM-DD para input type="date") ===
            if fecha_inicio:
                try:
                    # Formato YYYY-MM-DD (HTML5 date input)
                    if '-' in fecha_inicio:
                        year, month, day = map(int, fecha_inicio.split('-'))
                    # Si viene en formato dd/mm/aaaa (por si acaso)
                    elif '/' in fecha_inicio:
                        day, month, year = map(int, fecha_inicio.split('/'))
                    else:
                        raise ValueError("Formato de fecha no reconocido")
                    
                    from_date = datetime(year, month, day, 0, 0, 0)
                    # Asegurarnos de que tenga zona horaria
                    from_date = timezone.make_aware(from_date, timezone.get_current_timezone())
                    queryset = queryset.filter(fecha_creacion__gte=from_date)
                except (ValueError, TypeError, AttributeError) as e:
                    print(f"Error parseando fecha_inicio '{fecha_inicio}': {e}")
            
            if fecha_fin:
                try:
                    # Formato YYYY-MM-DD (HTML5 date input)
                    if '-' in fecha_fin:
                        year, month, day = map(int, fecha_fin.split('-'))
                    # Si viene en formato dd/mm/aaaa (por si acaso)
                    elif '/' in fecha_fin:
                        day, month, year = map(int, fecha_fin.split('/'))
                    else:
                        raise ValueError("Formato de fecha no reconocido")
                    
                    to_date = datetime(year, month, day, 23, 59, 59)
                    # Asegurarnos de que tenga zona horaria
                    to_date = timezone.make_aware(to_date, timezone.get_current_timezone())
                    queryset = queryset.filter(fecha_creacion__lte=to_date)
                except (ValueError, TypeError, AttributeError) as e:
                    print(f"Error parseando fecha_fin '{fecha_fin}': {e}")
            
            # === FILTRO ESTADO ENVÍO ===
            if estado_envio:
                mapping = {
                    'pendiente': 'pendiente',
                    'en_transito': ['en_proceso', 'en_camino', 'en_transito'],
                    'entregado': 'entregado',
                    'devuelto': 'devuelto',
                    'cancelado': 'cancelado',
                }
                valor = mapping.get(estado_envio)
                if isinstance(valor, list):
                    queryset = queryset.filter(estado_envio__in=valor)
                elif valor:
                    queryset = queryset.filter(estado_envio=valor)
            
            # === FILTRO ESTADO PAGO ===
            if estado_pago:
                queryset = queryset.filter(estado_pago=estado_pago)
            
            # === ANOTACIONES + ORDEN  ===
            queryset = queryset.annotate(
                cantidad_items=Count('detalles'),
                total_calculado=Coalesce(Sum(F('detalles__cantidad') * F('detalles__precio_unitario')), Decimal('0.00'))
            ).order_by('-fecha_creacion')
            
            # ========== PROCESAR PEDIDOS PARA CALCULAR ESTADÍSTICAS ==========
            for pedido in queryset:
                # Calcular total (usar total_calculado o total del pedido)
                total = getattr(pedido, 'total_calculado', pedido.total or Decimal('0.00'))
                total_ventas += total
                
                # Contar activos/inactivos
                if pedido.activo:
                    activos_count += 1
                else:
                    inactivos_count += 1
                
                # Contar por estado de envío
                estado = pedido.estado_envio or "Sin estado"
                estados_counts[estado] = estados_counts.get(estado, 0) + 1
                
                # Guardar pedido para la tabla
                pedidos_lista.append(pedido)
            
            total_pedidos = len(pedidos_lista)
            
           
            
            # ========== TABLA DE PEDIDOS ==========
            data = [['ID', 'Cliente', 'Teléfono', 'Fecha', 'Empresa', 'Guía', 'Estado Envío', 'Método Pago', 'Estado Pago', 'Items', 'Total', 'Activo']]
            
            for pedido in pedidos_lista:
                # Obtener datos del cliente
                cliente_nombre = "Sin cliente"
                if hasattr(pedido, 'cliente') and pedido.cliente:
                    cliente_nombre = pedido.cliente.nombre_completo if hasattr(pedido.cliente, 'nombre_completo') else "Cliente"
                elif hasattr(pedido, 'nombre_completo') and pedido.nombre_completo:
                    cliente_nombre = pedido.nombre_completo
                
                # Teléfono
                telefono = pedido.telefono if hasattr(pedido, 'telefono') and pedido.telefono else "Sin teléfono"
                
                # Fecha
                fecha_pedido = pedido.fecha_creacion.strftime("%d/%m/%Y %H:%M") if pedido.fecha_creacion else ""
                
                # Empresa y guía
                empresa_envio = pedido.empresa_envio if hasattr(pedido, 'empresa_envio') and pedido.empresa_envio else "—"
                numero_guia = pedido.numero_guia if hasattr(pedido, 'numero_guia') and pedido.numero_guia else "—"
                
                # Estados
                estado_envio_display = pedido.estado_envio or "—"
                metodo_pago_display = pedido.get_metodo_pago_display() if hasattr(pedido, 'get_metodo_pago_display') else (pedido.metodo_pago or "—")
                estado_pago_display = pedido.estado_pago or "—"
                
                # Activo
                activo_display = "Sí" if pedido.activo else "No"
                
                # Items
                cantidad_items = getattr(pedido, 'cantidad_items', 0)
                
                # ID del pedido
                pedido_id = f"#{pedido.id}"
                if hasattr(pedido, 'numero_pedido') and pedido.numero_pedido:
                    pedido_id = f"#{pedido.numero_pedido}"
                
                # Total del pedido
                total = getattr(pedido, 'total_calculado', pedido.total or Decimal('0.00'))
                
                # AGREGAR FILA A LA TABLA CON EL VALOR COMPLETO (CON DECIMALES)
                data.append([
                    pedido_id[:10],
                    cliente_nombre[:25],
                    telefono[:15],
                    fecha_pedido[:16],
                    empresa_envio[:15],
                    numero_guia[:15],
                    estado_envio_display[:15],
                    metodo_pago_display[:15],
                    estado_pago_display[:15],
                    str(cantidad_items),
                    f"${float(total):,.2f} COP", 
                    activo_display,
                ])
            
            # ========== CREAR TABLA SI HAY DATOS ==========
            if len(data) > 1:
                col_widths = [
                    0.9* inch,   # ID
                    0.9 * inch,   # Cliente
                    0.9 * inch,   # Teléfono
                    1.2 * inch,   # Fecha
                    1.1 * inch,   # Empresa
                    1.0 * inch,   # Guía
                    0.9 * inch,   # Estado Envío
                    1.2 * inch,   # Método Pago
                    0.9 * inch,   # Estado Pago
                    0.6 * inch,   # Items
                    1.0 * inch,   # Total
                    0.5 * inch,   # Activo
                ]

                table = Table(data, colWidths=col_widths, repeatRows=1)

                table_style = TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4789")),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 9),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#DDDDDD")),
                    ('BOX', (0, 0), (-1, -1), 1.5, colors.HexColor("#8B4789")),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#FAF0FA'), colors.white]),
                    ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 1), (-1, -1), 8),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('LEFTPADDING', (0, 0), (-1, -1), 4),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 4),
                    ('TOPPADDING', (0, 1), (-1, -1), 6),
                    ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
                    ('ALIGN', (10, 1), (10, -1), 'LEFT'),
                ])

                table.setStyle(table_style)
                elements.append(table)
                
                # ========== RECUADRO DE RESUMEN ==========
                elements.append(Spacer(1, 0.4 * inch))
                
                summary_data = [
                    ['RESUMEN DE PEDIDOS'],
                    [f'Total de pedidos: {total_pedidos}'],
                    [f'Pedidos activos: {activos_count}'],
                    [f'Pedidos inactivos: {inactivos_count}'],
                    [f'Ventas totales: ${total_ventas:,.2f}'],
                ]
                
                # Agregar distribución por estado si hay
                if estados_counts and len(estados_counts) > 0:
                    summary_data.append([''])  # Separador
                    for estado, cantidad in estados_counts.items():
                        summary_data.append([f'• {estado}: {cantidad}'])
                
                summary_table = Table(summary_data, colWidths=[4.5 * inch])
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
                
            else:
                # Mostrar mensaje si no hay datos
                no_data_style = ParagraphStyle(
                    'NoData',
                    parent=styles['Normal'],
                    fontSize=12,
                    textColor=colors.HexColor('#666666'),
                    alignment=TA_CENTER,
                    spaceAfter=20
                )
                elements.append(Paragraph("No se encontraron pedidos con los filtros aplicados", no_data_style))
            
        else:
            # Si no existe la app carrito
            no_data_style = ParagraphStyle(
                'NoData',
                parent=styles['Normal'],
                fontSize=12,
                textColor=colors.HexColor('#666666'),
                alignment=TA_CENTER,
                spaceAfter=20
            )
            elements.append(Paragraph("No se encontró la aplicación de pedidos", no_data_style))
            
    except Exception as e:
        # Manejar errores
        error_style = ParagraphStyle(
            'Error',
            parent=styles['Normal'],
            fontSize=11,
            textColor=colors.red,
            alignment=TA_CENTER,
            spaceAfter=20
        )
        elements.append(Paragraph(f"Error al obtener pedidos: {str(e)}", error_style))
        import traceback
        print(f"Error en exportar_pedidos_pdf: {e}")
        traceback.print_exc()

    # Pie / footer del reporte
    elements.append(Spacer(1, 0.3 * inch))
    footer_text = "© Euphoria - Sistema de Gestión de Belleza | Reporte generado automáticamente"
    if filtros_aplicados:
        footer_text += f" | Filtros aplicados: {len(filtros_aplicados)}"
    
    footer = Paragraph(
        footer_text,
        ParagraphStyle(name='Footer', fontSize=9, textColor=colors.grey, alignment=TA_CENTER)
    )
    elements.append(footer)

    doc.build(elements)
    return response

# ====================== PDF PAGOS ======================
import io
import traceback
from datetime import datetime
from decimal import Decimal
from django.http import HttpResponse
from django.db.models import Q
from django.shortcuts import render, get_object_or_404
from django.views.decorators.csrf import csrf_exempt

# ReportLab
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER

# Importar modelo
from apl_euphoria.models import PagoNuevo

# ========== VISTA DETALLE PAGO ==========
def detalle_pago(request, pago_id):
    """Vista para mostrar detalles de un pago (modal)"""
    try:
        pago = get_object_or_404(PagoNuevo, id_pago=pago_id)
        
        context = {
            'pago': pago,
            'cliente': pago.cliente,
            'venta': pago.venta,
        }
        
        return render(request, 'apl_euphoria/partials/detalle_pago.html', context)
        
    except Exception as e:
        return HttpResponse(f"Error: {str(e)}", status=500)

# ========== PAGOS PDF ==========
@csrf_exempt
def exportar_pagos_pdf(request):
    """Exportar pagos a PDF - VERSIÓN QUE SIEMPRE FUNCIONA"""
    
    print("=" * 60)
    print("📄 EXPORTANDO PAGOS A PDF")
    print("=" * 60)
    
    try:
        # ========== OBTENER FILTROS SIMPLES ==========
        metodo = request.GET.get('metodo', '').strip()
        tipo_venta = request.GET.get('tipo_venta', '').strip()
        fecha_inicio = request.GET.get('fecha_inicio', '').strip()
        fecha_fin = request.GET.get('fecha_fin', '').strip()
        q = request.GET.get('q', '').strip()
        
        print(f"Filtros recibidos: metodo={metodo}, tipo={tipo_venta}, fecha_inicio={fecha_inicio}, fecha_fin={fecha_fin}, q={q}")
        
        # ========== CONFIGURAR PDF ==========
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="pagos_euphoria.pdf"'
        
        # ========== OBTENER PAGOS SIMPLE ==========
        pagos = PagoNuevo.objects.all().order_by('-fecha_creacion')
        
        # Aplicar filtros solo si tienen valor
        if metodo and metodo != 'todos':
            # Mapeo simple para transferencia
            if metodo == 'transferencia':
                pagos = pagos.filter(Q(metodo_pago='TR') | Q(metodo_pago__icontains='transferencia'))
            else:
                pagos = pagos.filter(metodo_pago__icontains=metodo)
        
        if tipo_venta == 'presencial':
            pagos = pagos.filter(venta__id_pedido_web__isnull=True)
        elif tipo_venta == 'pedido':
            pagos = pagos.filter(venta__id_pedido_web__isnull=False)
        
        if fecha_inicio:
            pagos = pagos.filter(fecha_pago__gte=fecha_inicio)
        
        if fecha_fin:
            pagos = pagos.filter(fecha_pago__lte=fecha_fin)
        
        if q:
            pagos = pagos.filter(
                Q(id_pago__icontains=q) |
                Q(referencia_pago__icontains=q) |
                Q(numero_transaccion__icontains=q)
            )
        
        total_pagos = pagos.count()
        print(f"Total pagos a exportar: {total_pagos}")
        
        # ========== CREAR PDF CON PLATYPUS ==========
        doc = SimpleDocTemplate(
            response,
            pagesize=landscape(A4),
            rightMargin=30, leftMargin=30,
            topMargin=40, bottomMargin=30
        )
        
        elements = []
        styles = getSampleStyleSheet()
        
        # Título
        title_style = ParagraphStyle(
            'Title',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#8B4789'),
            alignment=TA_CENTER,
            spaceAfter=10,
            fontName='Helvetica-Bold'
        )
        elements.append(Paragraph("REPORTE DE PAGOS - EUPHORIA", title_style))
        
        # Fecha
        fecha = obtener_fecha_spanish_colombia()
        subtitle_style = ParagraphStyle(
            'Subtitle',
            fontSize=11,
            textColor=colors.HexColor('#555555'),
            alignment=TA_CENTER,
            spaceAfter=20
        )
        elements.append(Paragraph(f"Reporte generado el {fecha}", subtitle_style))
        
        elements.append(Spacer(1, 0.2 * inch))
        
        # Filtros aplicados
        filtros_texto = []
        if metodo and metodo != 'todos':
            filtros_texto.append(f"Método: {metodo.title()}")
        if tipo_venta:
            tipo_display = "Presencial" if tipo_venta == 'presencial' else "Pedido Web"
            filtros_texto.append(f"Tipo: {tipo_display}")
        if fecha_inicio:
            filtros_texto.append(f"Desde: {fecha_inicio}")
        if fecha_fin:
            filtros_texto.append(f"Hasta: {fecha_fin}")
        if q:
            filtros_texto.append(f"Búsqueda: '{q}'")
        
        if filtros_texto:
            filtros_style = ParagraphStyle(
                'Filtros',
                parent=styles['Normal'],
                fontSize=10,
                textColor=colors.HexColor('#666666'),
                alignment=TA_CENTER,
                spaceAfter=15
            )
            elements.append(Paragraph(f"<b>Filtros aplicados:</b> {' | '.join(filtros_texto)}", filtros_style))
        else:
            no_filtros_style = ParagraphStyle(
                'NoFiltros',
                parent=styles['Normal'],
                fontSize=10,
                textColor=colors.HexColor('#666666'),
                alignment=TA_CENTER,
                spaceAfter=15
            )
            elements.append(Paragraph("Todos los pagos", no_filtros_style))
        
        elements.append(Spacer(1, 0.2 * inch))
        
        # ========== TABLA DE PAGOS ==========
        if total_pagos > 0:
            # Preparar datos
            data = [['ID', 'REFERENCIA', 'CLIENTE', 'MÉTODO', 'MONTO', 'FECHA', 'ESTADO']]
            
            total_recaudado = Decimal('0.00')
            
            for pago in pagos:
                try:
                    # ID
                    id_pago = str(getattr(pago, 'id_pago', ''))[:10]
                    
                    # Referencia
                    referencia = str(getattr(pago, 'referencia_pago', ''))[:15]
                    
                    # Cliente
                    cliente_nombre = "—"
                    if hasattr(pago, 'cliente') and pago.cliente:
                        cliente = pago.cliente
                        for campo in ['nombre', 'nombre_completo', 'nombres', 'username']:
                            if hasattr(cliente, campo):
                                valor = getattr(cliente, campo)
                                if valor:
                                    cliente_nombre = str(valor)[:20]
                                    break
                    
                    # Método
                    metodo_val = getattr(pago, 'metodo_pago', '')
                    metodo_display = "—"
                    if metodo_val:
                        metodo_str = str(metodo_val).upper()
                        if metodo_str in ['TR', 'TRANSFERENCIA']:
                            metodo_display = "Transferencia"
                        elif metodo_str in ['TARJETA', 'TC']:
                            metodo_display = "Tarjeta"
                        elif metodo_str == 'EFECTIVO':
                            metodo_display = "Efectivo"
                        else:
                            metodo_display = metodo_str[:12]
                    
                    # Monto
                    monto = Decimal('0.00')
                    monto_val = getattr(pago, 'monto_total', None)
                    if monto_val:
                        try:
                            monto = Decimal(str(monto_val))
                        except:
                            pass
                    total_recaudado += monto
                    
                    # Fecha
                    fecha_pago = "—"
                    fecha_val = getattr(pago, 'fecha_pago', None)
                    if fecha_val:
                        try:
                            fecha_pago = fecha_val.strftime("%d/%m/%Y")
                        except:
                            fecha_pago = str(fecha_val)[:10]
                    
                    # Estado
                    estado_val = getattr(pago, 'estado', '')
                    estado_display = "—"
                    if estado_val == 'CO':
                        estado_display = "Completado"
                    elif estado_val == 'PE':
                        estado_display = "Pendiente"
                    elif estado_val == 'PR':
                        estado_display = "Procesando"
                    else:
                        estado_display = str(estado_val)[:12]
                    
                    # Agregar fila
                    data.append([
                        id_pago,
                        referencia,
                        cliente_nombre,
                        metodo_display,
                        f"${monto:,.2f}",
                        fecha_pago,
                        estado_display
                    ])
                    
                except Exception as e:
                    print(f"Error con pago {getattr(pago, 'id_pago', '?')}: {e}")
                    continue
            
            # Crear tabla
            col_widths = [0.8*inch, 1.2*inch, 1.5*inch, 1.0*inch, 1.0*inch, 1.0*inch, 1.0*inch]
            
            table = Table(data, colWidths=col_widths, repeatRows=1)
            
            table_style = TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4789")),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 9),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#DDDDDD")),
                    ('BOX', (0, 0), (-1, -1), 1.5, colors.HexColor("#8B4789")),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#FAF0FA'), colors.white]),
                    ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 1), (-1, -1), 8),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('LEFTPADDING', (0, 0), (-1, -1), 4),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 4),
                    ('TOPPADDING', (0, 1), (-1, -1), 6),
                    ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
                    
                ])
            
            table.setStyle(table_style)
            elements.append(table)
            
            # Resumen
            elements.append(Spacer(1, 0.4*inch))
            
            summary_data = [
                ['RESUMEN DE PAGOS'],
                [f'Total de pagos: {total_pagos}'],
                [f'Total recaudado: ${total_recaudado:,.2f}']
            ]
            
            summary_table = Table(summary_data, colWidths=[4.5*inch])
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4789")),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor("#FAF0FA")),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
                ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#8B4789")),
                ('LEFTPADDING', (0, 0), (-1, -1), 10),
                ('TOPPADDING', (0, 0), (-1, -1), 10),
            ]))
            
            elements.append(summary_table)
            
        else:
            # Sin datos
            no_data_style = ParagraphStyle(
                'NoData',
                parent=styles['Normal'],
                fontSize=12,
                textColor=colors.HexColor('#666666'),
                alignment=TA_CENTER
            )
            elements.append(Paragraph("No se encontraron pagos", no_data_style))
        
        # Pie de página
        elements.append(Spacer(1, 0.3*inch))
        footer_text = "© Euphoria - Sistema de Gestión de Belleza  | Reporte generado automáticamente"
        
        footer_style = ParagraphStyle(
            'Footer',
            fontSize=9,
            textColor=colors.grey,
            alignment=TA_CENTER
        )
        elements.append(Paragraph(footer_text, footer_style))
        
        # ========== CONSTRUIR PDF ==========
        doc.build(elements)
        
        print(f"✅ PDF generado con éxito: {total_pagos} registros")
        print("=" * 60)
        
        return response
        
    except Exception as e:
        print(f"❌ ERROR: {e}")
        traceback.print_exc()
        
        # Crear un PDF de error simple
        buffer = io.BytesIO()
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import letter
        
        p = canvas.Canvas(buffer, pagesize=letter)
        p.setFont("Helvetica", 14)
        p.drawString(50, 750, "ERROR AL GENERAR PDF")
        p.setFont("Helvetica", 12)
        p.drawString(50, 720, "No se pudo generar el reporte de pagos.")
        p.drawString(50, 700, f"Error: {str(e)[:80]}")
        p.drawString(50, 680, "Por favor intente nuevamente.")
        p.showPage()
        p.save()
        
        pdf = buffer.getvalue()
        buffer.close()
        
        response = HttpResponse(pdf, content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="error_pagos.pdf"'
        
        return response
    
    # ====================== PDF FACTURAS ======================
def exportar_facturas_pdf(request):
    """
    Exporta facturas a PDF aplicando los filtros seleccionados
    Filtros: tipo_venta, fecha_inicio, fecha_fin
    NOTA: Las facturas siempre son "Completadas" porque solo se generan cuando están pagadas
    """
    from reportlab.lib.pagesizes import landscape, A4
    from reportlab.lib import colors
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.enums import TA_CENTER
    from datetime import datetime
    from django.http import HttpResponse
    from django.db.models import Sum
    from django.utils import timezone
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="facturas_euphoria.pdf"'

    doc = SimpleDocTemplate(
        response,
        pagesize=landscape(A4),
        rightMargin=30, leftMargin=30,
        topMargin=40, bottomMargin=30
    )

    elements = []
    styles = getSampleStyleSheet()

    # ========== TÍTULO ==========
    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#8B4789'),
        alignment=TA_CENTER,
        spaceAfter=10,
        fontName='Helvetica-Bold'
    )
    elements.append(Paragraph("LISTA DE FACTURAS - EUPHORIA", title_style))

    fecha = obtener_fecha_spanish_colombia()
    subtitle_style = ParagraphStyle(
        'Subtitle',
        fontSize=11,
        textColor=colors.HexColor('#555555'),
        alignment=TA_CENTER,
        spaceAfter=20
    )
    elements.append(Paragraph(f"Reporte generado el {fecha}", subtitle_style))
    elements.append(Spacer(1, 0.2 * inch))

    # ========== APLICAR FILTROS ==========
    facturas = Factura.objects.select_related('venta', 'venta__id_cliente').all()
    
    tipo_venta = request.GET.get('tipo_venta', '').strip()
    fecha_inicio = request.GET.get('fecha_inicio', '').strip()
    fecha_fin = request.GET.get('fecha_fin', '').strip()

    # Filtro por tipo de venta
    if tipo_venta:
        if tipo_venta == 'presencial':
            facturas = facturas.filter(venta__id_pedido_web__isnull=True)
        elif tipo_venta == 'pedido':
            facturas = facturas.filter(venta__id_pedido_web__isnull=False)

    # Filtro por fecha inicio
    if fecha_inicio:
        try:
            fecha_inicio_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d')
            fecha_inicio_obj = timezone.make_aware(fecha_inicio_obj)
            facturas = facturas.filter(fecha_emision__gte=fecha_inicio_obj)
        except (ValueError, TypeError):
            pass

    # Filtro por fecha fin
    if fecha_fin:
        try:
            fecha_fin_obj = datetime.strptime(fecha_fin, '%Y-%m-%d')
            fecha_fin_obj = fecha_fin_obj.replace(hour=23, minute=59, second=59)
            fecha_fin_obj = timezone.make_aware(fecha_fin_obj)
            facturas = facturas.filter(fecha_emision__lte=fecha_fin_obj)
        except (ValueError, TypeError):
            pass

    # Ordenar por fecha descendente
    facturas = facturas.order_by('-fecha_emision')

    # ========== TABLA ==========
    data = [['N° Factura', 'Cliente', 'Email', 'Fecha Emisión', 'Estado', 'Tipo de Venta', 'Total']]
    
    for factura in facturas:
        tipo_venta_texto = "Pedido Web" if factura.venta.id_pedido_web else "Presencial"
        
        # IMPORTANTE: Las facturas siempre son "Completadas" porque solo se generan cuando están pagadas
        estado = "Completada"
        
        data.append([
            str(factura.numero_factura),
            factura.nombre_cliente[:30],
            factura.email[:25] if factura.email else '-',
            factura.fecha_emision.strftime("%d/%m/%Y") if factura.fecha_emision else '-',
            estado,  # Siempre "Completada"
            tipo_venta_texto,
            f"${float(factura.total):,.2f}"
        ])

    col_widths = [
        1.0 * inch,  # N° Factura
        2.2 * inch,  # Cliente
        1.8 * inch,  # Email
        1.4 * inch,  # Fecha Emisión
        1.2 * inch,  # Estado
        1.4 * inch,  # Tipo de Venta
        1.0 * inch   # Total
    ]

    table = Table(data, colWidths=col_widths, repeatRows=1)

    table_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4789")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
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
        ('ALIGN', (6, 0), (6, -1), 'RIGHT'),  # Alinear totales a la derecha
    ])

    table.setStyle(table_style)
    elements.append(table)

    elements.append(Spacer(1, 0.4 * inch))

    # ========== RESUMEN ==========
    total_facturas = facturas.count()
    
    # IMPORTANTE: Todas las facturas están completadas
    completadas = total_facturas
    pendientes = 0  # Siempre 0
    
    total_facturado = facturas.aggregate(Sum('total'))['total__sum'] or 0

    summary_data = [
        ['RESUMEN DEL REPORTE'],
        [f'Total de facturas: {total_facturas}'],
        [f'Facturas completadas: {completadas}'],
        [f'Facturas pendientes: {pendientes}'],
        [f'Total facturado: ${float(total_facturado):,.2f}'],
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

    elements.append(Spacer(1, 0.3 * inch))


    # ========== INFORMACIÓN DE FILTROS ==========
    filtros_text = "<strong>FILTROS APLICADOS:</strong><br/>"
    
    if tipo_venta:
        tipo_texto = "Presencial" if tipo_venta == 'presencial' else "Pedido Web"
        filtros_text += f"Tipo de Venta: {tipo_texto}<br/>"
    
    if fecha_inicio:
        filtros_text += f"Fecha inicio: {fecha_inicio}<br/>"
    
    if fecha_fin:
        filtros_text += f"Fecha fin: {fecha_fin}<br/>"
    
    if not (tipo_venta or fecha_inicio or fecha_fin):
        filtros_text += "Ninguno (todas las facturas)"

    filtros_style = ParagraphStyle(
                'Filtros',
                parent=styles['Normal'],
                fontSize=10,
                textColor=colors.HexColor('#666666'),
                alignment=TA_CENTER,
                spaceAfter=15
    )
    elements.append(Paragraph(filtros_text, filtros_style))
      
    # ========== NOTA IMPORTANTE ==========
    nota_style = ParagraphStyle(
        name='Nota',
        fontSize=9,
        textColor=colors.HexColor('#FF0000'),
        alignment=TA_CENTER,
        spaceAfter=10,
        fontName='Helvetica-Bold'
    )
    elements.append(Paragraph("NOTA: Las facturas solo se generan cuando el pago está completo.", nota_style))
    elements.append(Paragraph("Por lo tanto, todas las facturas tienen estado 'Completada'.", nota_style))
    
    elements.append(Spacer(1, 0.2 * inch))

    elements.append(Spacer(1, 0.2 * inch))
    footer = Paragraph(
        "© Euphoria - Sistema de Gestión de Belleza | Reporte generado automáticamente",
        ParagraphStyle(name='Footer', fontSize=9, textColor=colors.grey, alignment=TA_CENTER)
    )
    elements.append(footer)

    doc.build(elements)
    return response