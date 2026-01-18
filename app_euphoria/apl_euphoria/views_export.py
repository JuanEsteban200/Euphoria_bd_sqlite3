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
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT  # FALTANTE
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak  # FALTANTE

# Django imports
from django.utils import timezone
from django.db.models import Q, Sum, Count, F, DecimalField  # FALTANTE
from django.db.models.functions import TruncDate  # FALTANTE

# Modelos
from apl_euphoria.models import (
    Producto, CategoriaProducto, MarcaCosmetico, Promocion, Compra, 
    Proveedor, Cliente, Administrador, Vendedor, Venta, Pedido, PagoNuevo,
    MetodoPago, ConfirmacionPago, EstadoPago, EstadoVentaPago  # FALTANTE
)

# Otros imports
from datetime import datetime
import locale
from decimal import Decimal
import uuid
import json
from io import BytesIO  # FALTANTE
# User viene de Django, no de apl_euphoria.models



# ====================== EXCEL PRODUCTOS ======================
def exportar_productos_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Productos"

    # Encabezados
    ws.append(["ID", "Nombre", "Precio", "Cantidad", "Categoría", "Marca", "Descripción", "Estado"])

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
    ws.append(["ID", "Marca", "Detalles"])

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
    
    # Aplicar filtros desde request.GET (replicando la lógica de PromocionListView)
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
            p.estado_promocion  # Esto es una propiedad, así que se calcula en Python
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
    ws.append(["ID", "Proveedor", "Cantidades", "Precio Unitario", "Producto", "Fecha Compra", "Administrador"])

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
    ws.append(
        ["ID vendedor", "Nombre completo", "Tipo documento", "Numero documento", "Direccion", "Telefono", "Estado"])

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
    headers = ["ID Usuario", "Username", "Email", "Nombre Completo", "Rol Asignado", "Estado", "Fecha Registro",
               "Último Login"]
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


# ====================== EXCEL PEDIDOS ======================
def exportar_pedidos_excel(request):
    wb = Workbook()
    ws = wb.active
    ws.title = "Pedidos"

    # Encabezados
    headers = [
        "ID PEDIDO",
        "FECHA PEDIDO",
        "CLIENTE",
        "TELÉFONO",
        "EMAIL",
        "VENDEDOR",
        "ORIGEN",
        "MÉTODO DE PAGO",
        "ESTADO DE PAGO",
        "ESTADO DE ENVÍO",
        "TOTAL",
        "ITEMS",
        "EMPRESA DE ENVÍO",
        "NÚMERO DE GUÍA",
        "DIRECCIÓN ENTREGA",
    ]
    ws.append(headers)

    contador_total = 0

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
            # Mapear nombres de filtro a valores de base de datos si es necesario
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
        # Si es 'todos', no filtrar por activo
        
        # Aplicar filtro de fecha inicio
        if fecha_inicio:
            try:
                from datetime import datetime
                fecha_ini = datetime.strptime(fecha_inicio, '%Y-%m-%d')
                pedidos_locales = pedidos_locales.filter(fecha__gte=fecha_ini)
            except ValueError:
                pass  # Ignorar si el formato no es correcto
        
        # Aplicar filtro de fecha fin
        if fecha_fin:
            try:
                from datetime import datetime
                fecha_f = datetime.strptime(fecha_fin, '%Y-%m-%d')
                # Agregar 23:59:59 al final del día
                from datetime import timedelta
                fecha_f = fecha_f + timedelta(days=1) - timedelta(seconds=1)
                pedidos_locales = pedidos_locales.filter(fecha__lte=fecha_f)
            except ValueError:
                pass  # Ignorar si el formato no es correcto

        print(f"=== PEDIDOS LOCALES CON FILTROS ===")
        print(f"Filtros aplicados: {filtros_aplicados}")
        print(f"Encontrados: {pedidos_locales.count()}")
        contador_local = 0

        for i, pedido in enumerate(pedidos_locales, 1):
            contador_local += 1
            contador_total += 1

            # ... [resto del código para procesar pedidos locales permanece igual]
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

            # ========== DATOS DE ENVÍO PARA PEDIDOS LOCALES ==========

            # DIRECCIÓN DE ENTREGA (campo existente en el modelo Pedido)
            direccion = pedido.direccion_entrega or "Sin dirección"

            # Empresa de envío y número de guía (buscar en múltiples lugares)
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

        print(f"Total pedidos locales procesados: {contador_local}")

    except Exception as e:
        print(f"Error al procesar pedidos locales: {e}")
        import traceback
        traceback.print_exc()
        ws.append([f"Error en pedidos locales: {str(e)}"])

    # ========== PEDIDOS WEB (Modelo PedidoCarrito) ==========
    try:
        from django.apps import apps
        if apps.is_installed('carrito') and apps.get_model('carrito', 'PedidoCarrito'):
            PedidoCarrito = apps.get_model('carrito', 'PedidoCarrito')
            
            # Aplicar filtros a pedidos web (similar a pedidos locales)
            pedidos_web = PedidoCarrito.objects.all()
            
            # Aplicar filtro de estado de envío a pedidos web
            if estado_envio:
                pedidos_web = pedidos_web.filter(estado_envio=estado_envio)
            
            # Aplicar filtro de estado de pago a pedidos web
            if estado_pago:
                pedidos_web = pedidos_web.filter(estado_pago=estado_pago)
            
            # Aplicar filtro de visibilidad a pedidos web (si tienen campo 'activo')
            if hasattr(PedidoCarrito, 'activo'):
                if visibilidad == 'activos':
                    pedidos_web = pedidos_web.filter(activo=True)
                elif visibilidad == 'inactivos':
                    pedidos_web = pedidos_web.filter(activo=False)
            
            # Aplicar filtro de fecha a pedidos web
            if fecha_inicio:
                try:
                    from datetime import datetime
                    fecha_ini = datetime.strptime(fecha_inicio, '%Y-%m-%d')
                    pedidos_web = pedidos_web.filter(fecha_creacion__gte=fecha_ini)
                except ValueError:
                    pass
            
            if fecha_fin:
                try:
                    from datetime import datetime
                    fecha_f = datetime.strptime(fecha_fin, '%Y-%m-%d')
                    from datetime import timedelta
                    fecha_f = fecha_f + timedelta(days=1) - timedelta(seconds=1)
                    pedidos_web = pedidos_web.filter(fecha_creacion__lte=fecha_f)
                except ValueError:
                    pass

            print(f"\n=== PEDIDOS WEB CON FILTROS ===")
            print(f"Filtros aplicados: {filtros_aplicados}")
            print(f"Encontrados: {pedidos_web.count()}")
            contador_web = 0

            for i, pedido in enumerate(pedidos_web, 1):
                contador_web += 1
                contador_total += 1

                # ... [resto del código para procesar pedidos web permanece igual]
                # ========== CLIENTE ==========
                cliente_nombre = pedido.nombre_completo
                cliente_telefono = pedido.telefono
                cliente_email = pedido.email

                # Si hay cliente relacionado, usar esos datos como respaldo
                if pedido.cliente:
                    if not cliente_nombre or cliente_nombre == "Cliente web":
                        cliente_nombre = pedido.cliente.nombre_completo
                    if not cliente_telefono or cliente_telefono == "Sin teléfono":
                        cliente_telefono = getattr(pedido.cliente, 'numero_telefono', cliente_telefono)
                    if not cliente_email or cliente_email == "Sin email":
                        if hasattr(pedido.cliente, 'user') and pedido.cliente.user:
                            cliente_email = pedido.cliente.user.email

                # ========== MÉTODO DE PAGO ==========
                metodo_pago = pedido.get_metodo_pago_display() if hasattr(pedido,
                                                                          'get_metodo_pago_display') else "Transferencia bancaria"

                # ========== ESTADO DE PAGO Y ENVÍO ==========
                estado_pago_web = "Sin estado"
                estado_envio_web = "Sin estado"

                if hasattr(pedido, 'estado_pago'):
                    estado_pago_web = pedido.estado_pago
                    # Convertir a texto si es choice field
                    if hasattr(pedido, 'get_estado_pago_display'):
                        estado_pago_web = pedido.get_estado_pago_display()

                if hasattr(pedido, 'estado_envio'):
                    estado_envio_web = pedido.estado_envio
                    # Convertir a texto si es choice field
                    if hasattr(pedido, 'get_estado_envio_display'):
                        estado_envio_web = pedido.get_estado_envio_display()
                elif hasattr(pedido, 'estado'):
                    estado_envio_web = pedido.estado
                    if hasattr(pedido, 'get_estado_display'):
                        estado_envio_web = pedido.get_estado_display()

                # ========== TOTAL ==========
                total = 0.0
                if hasattr(pedido, 'total'):
                    total = float(pedido.total)

                # ========== ITEMS ==========
                items_count = 0
                if hasattr(pedido, 'detalles'):
                    try:
                        items_count = sum(detalle.cantidad for detalle in pedido.detalles.all())
                    except:
                        pass

                # ========== DATOS DE ENVÍO PARA PEDIDOS WEB ==========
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
                    total,
                    items_count,
                    empresa_envio_web,
                    numero_guia_web,
                    direccion_completa,
                ])

        print(f"Total pedidos web procesados: {contador_web}")

    except Exception as e:
        print(f"Error al procesar pedidos web: {e}")
        import traceback
        traceback.print_exc()

    print(f"\n=== RESUMEN FINAL ===")
    print(f"Filtros aplicados: {filtros_aplicados}")
    print(f"TOTAL DE PEDIDOS PROCESADOS: {contador_total}")
    print(f"Filas en Excel (incluyendo encabezado): {ws.max_row}")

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
# ====================== EXCEL PAGOS (SIN ESTILOS) ======================
def exportar_pagos_excel(request):
    """
    Exporta todos los pagos a un archivo Excel simple (sin estilos)
    """
    try:
        # Crear respuesta HTTP
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = 'attachment; filename="pagos_euphoria.xlsx"'
        
        # Crear libro de Excel
        wb = Workbook()
        ws = wb.active
        ws.title = "Pagos"

        # Encabezados
        headers = [
            'ID Pago', 'ID Venta', 'Cliente', 'Método Pago', 
            'Monto Total', 'Monto Pagado', 'Saldo Pendiente',
            'Estado Pago', 'Confirmación', 'Referencia',
            'N° Transacción', 'Fecha Creación', 'Fecha Pago',
            'Fecha Completado', 'Observaciones'
        ]
        ws.append(headers)

        # Obtener datos de pagos
        pagos = PagoNuevo.objects.select_related('venta', 'cliente').all().order_by('-fecha_creacion')
        
        # Llenar datos
        for pago in pagos:
            # Obtener nombre del cliente
            cliente_nombre = "N/A"
            if pago.cliente:
                if hasattr(pago.cliente, 'nombre_completo') and pago.cliente.nombre_completo:
                    cliente_nombre = pago.cliente.nombre_completo
                elif hasattr(pago.cliente, 'user'):
                    cliente_nombre = pago.cliente.user.get_full_name() or pago.cliente.user.username
                elif hasattr(pago.cliente, 'nombre'):
                    cliente_nombre = pago.cliente.nombre
            
            # Calcular saldo pendiente
            saldo_pendiente = pago.monto_total - pago.monto_pagado
            
            # Obtener valores display
            metodo_display = pago.get_metodo_pago_display() if hasattr(pago, 'get_metodo_pago_display') else str(pago.metodo_pago)
            estado_display = pago.get_estado_display() if hasattr(pago, 'get_estado_display') else str(pago.estado)
            confirmacion_display = pago.get_confirmacion_pago_display() if hasattr(pago, 'get_confirmacion_pago_display') else str(pago.confirmacion_pago)
            
            # Formatear fechas (sin zona horaria para Excel)
            fecha_creacion = pago.fecha_creacion.replace(tzinfo=None) if pago.fecha_creacion else None
            fecha_completado = pago.fecha_completado.replace(tzinfo=None) if pago.fecha_completado else None
            
            # Agregar fila
            ws.append([
                pago.id_pago,
                pago.venta.id_venta if pago.venta else 'N/A',
                cliente_nombre,
                metodo_display,
                float(pago.monto_total),
                float(pago.monto_pagado),
                float(saldo_pendiente),
                estado_display,
                confirmacion_display,
                pago.referencia_pago or '',
                pago.numero_transaccion or '',
                fecha_creacion.strftime("%Y-%m-%d %H:%M") if fecha_creacion else '',
                pago.fecha_pago.strftime("%Y-%m-%d") if pago.fecha_pago else '',
                fecha_completado.strftime("%Y-%m-%d %H:%M") if fecha_completado else '',
                pago.observaciones or ''
            ])
        
        # Ajustar anchos de columnas automáticamente
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        # Guardar libro
        wb.save(response)
        return response
        
    except Exception as e:
        logging.error(f"Error al exportar pagos a Excel: {str(e)}")
        return HttpResponse(f"Error al generar el archivo Excel: {str(e)}", status=500)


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

    data = [['ID vendedor', 'Nombre completo', 'Tipo documento', 'Numero documento', 'Direccion', 'Telefono', 'Estado']]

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
        1.4 * inch,
        1.0 * inch,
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

    data = [['ID', 'Usuario', 'Nombre Completo', 'Tipo Documento', 'Número Documento', 'Teléfono', 'Email', 'Fecha Registro']]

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
        0.6 * inch,
        1.2 * inch,
        1.8 * inch,
        1.2 * inch,
        1.2 * inch,
        1.0 * inch,
        1.5 * inch,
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
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="usuarios_euphoria.pdf"'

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
    elements.append(Paragraph("LISTA DE USUARIOS - EUPHORIA", title_style))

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

    data = [['ID', 'Username', 'Email', 'Nombre Completo', 'Rol', 'Estado', 'Fecha Registro', 'Último Login']]

    usuarios = User.objects.prefetch_related('cliente', 'vendedor', 'administrador').all()

    for user in usuarios:
        rol_real = "DESCONOCIDO"
        if hasattr(user, 'vendedor') and user.vendedor:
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
        0.6 * inch,
        1.2 * inch,
        1.5 * inch,
        1.8 * inch,
        1.2 * inch,
        1.0 * inch,
        1.2 * inch,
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

    elements.append(Spacer(1, 0.4 * inch))
    total = usuarios.count()
    activos = usuarios.filter(is_active=True).count()
    inactivos = total - activos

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
def exportar_ventas_pdf(request):
    # Crear respuesta HTTP
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="ventas_euphoria.pdf"'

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
    elements.append(Paragraph("LISTA DE VENTAS - EUPHORIA", title_style))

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
    data = [['ID', 'Vendedor', 'Cliente', 'Método Pago', 'Estado Pago', 'Total', 'Fecha']]
    ventas = Venta.objects.all().select_related('id_vendedor', 'id_cliente')

    for venta in ventas:
        vendedor = venta.id_vendedor.nombre_completo if venta.id_vendedor else '-'
        cliente = venta.id_cliente.nombre_completo or venta.id_cliente.user.get_full_name() or venta.id_cliente.user.username if venta.id_cliente else '-'
        metodo_pago = dict(MetodoPago.choices).get(venta.metodo_pago, venta.metodo_pago) if venta.metodo_pago else '-'
        estado_pago = dict(Venta.ESTADO_PAGO_CHOICES).get(venta.estado_pago, venta.estado_pago)
        
        data.append([
            str(venta.id_venta),
            vendedor[:18],
            cliente[:18],
            metodo_pago[:18],
            estado_pago,
            f"${float(venta.total):,.2f}",
            venta.fecha.strftime('%d/%m/%Y'),
        ])

    # Anchos de columnas optimizados
    col_widths = [
        0.6*inch,  # ID
        1.5*inch,  # Vendedor
        1.5*inch,  # Cliente
        1.2*inch,  # Método Pago
        1.0*inch,  # Estado Pago
        1.0*inch,  # Total
        1.0*inch,  # Fecha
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

    # Resaltar ventas canceladas
    for i, venta in enumerate(ventas, start=1):
        if venta.estado_pago == 'CA':
            table_style.add('TEXTCOLOR', (4, i), (4, i), colors.HexColor("#C62828"))  # Rojo
            table_style.add('FONTNAME', (4, i), (4, i), 'Helvetica-Bold')
            table_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor("#FFF5F5"))  # Fondo rojo claro

    table.setStyle(table_style)
    elements.append(table)

    # === RESUMEN FINAL ===
    elements.append(Spacer(1, 0.4 * inch))
    total_ventas = ventas.count()
    total_monto = sum(v.total for v in ventas)
    ventas_pagadas = ventas.filter(estado_pago='PA').count()
    ventas_pendientes = ventas.filter(estado_pago='PE').count()

    summary_data = [
        ['RESUMEN DE VENTAS'],
        [f'Total de ventas: {total_ventas}'],
        [f'Ventas pagadas: {ventas_pagadas}'],
        [f'Ventas pendientes: {ventas_pendientes}'],
        [f'Monto total: ${total_monto:,.2f}'],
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
        0.6 * inch,
        1.5 * inch,
        1.0 * inch,
        1.2 * inch,
        1.0 * inch,
        1.2 * inch,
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
            
            # === ANOTACIONES + ORDEN (igual que en la vista) ===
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
                    f"${float(total):,.2f} COP",  # CON 2 DECIMALES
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
                    # Alinear columna de Total a la derecha
                    ('ALIGN', (10, 1), (10, -1), 'LEFT'),
                ])

                table.setStyle(table_style)
                elements.append(table)
                
                # ========== RECUADRO DE RESUMEN DEBAJO DE LA TABLA (COMO ANTES) ==========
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
# ====================== PDF PAGOS (MISMO ESTILO QUE USUARIOS) ======================
def exportar_pagos_pdf(request):
    """
    Exporta todos los pagos a un archivo PDF con el mismo estilo que usuarios
    """
    try:
        # Crear respuesta HTTP
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="pagos_euphoria.pdf"'

        # Documento en horizontal
        doc = SimpleDocTemplate(
            response,
            pagesize=landscape(A4),
            rightMargin=30,
            leftMargin=30,
            topMargin=40,
            bottomMargin=30
        )

        # Contenedor de elementos
        elements = []
        styles = getSampleStyleSheet()

        # Título principal (mismo estilo que usuarios)
        title_style = ParagraphStyle(
            'Title',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#8B4789'),
            alignment=TA_CENTER,
            spaceAfter=10,
            fontName='Helvetica-Bold'
        )
        elements.append(Paragraph("LISTA DE PAGOS - EUPHORIA", title_style))

        # Subtítulo con fecha (mismo estilo que usuarios)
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

        # Preparar tabla de datos
        data = [['ID', 'Venta', 'Cliente', 'Método', 'Total', 'Pagado', 'Saldo', 
                'Estado', 'Referencia', 'Fecha Pago']]

        # Obtener datos
        pagos = PagoNuevo.objects.select_related('venta', 'cliente').all().order_by('-fecha_creacion')

        for pago in pagos:
            # Nombre del cliente
            cliente_nombre = "N/A"
            if pago.cliente:
                if hasattr(pago.cliente, 'nombre_completo') and pago.cliente.nombre_completo:
                    cliente_nombre = pago.cliente.nombre_completo
                elif hasattr(pago.cliente, 'user'):
                    cliente_nombre = pago.cliente.user.get_full_name() or pago.cliente.user.username
                elif hasattr(pago.cliente, 'nombre'):
                    cliente_nombre = pago.cliente.nombre
            
            # Calcular saldo
            saldo = pago.monto_total - pago.monto_pagado
            
            # Obtener valores display
            metodo_display = pago.get_metodo_pago_display() if hasattr(pago, 'get_metodo_pago_display') else str(pago.metodo_pago)
            estado_display = pago.get_estado_display() if hasattr(pago, 'get_estado_display') else str(pago.estado)
            
            # Fecha formateada
            fecha_pago = pago.fecha_pago.strftime('%d/%m/%Y') if pago.fecha_pago else 'N/A'
            
            data.append([
                str(pago.id_pago),
                str(pago.venta.id_venta) if pago.venta else 'N/A',
                cliente_nombre,
                metodo_display,
                f"${float(pago.monto_total):,.2f}",
                f"${float(pago.monto_pagado):,.2f}",
                f"${float(saldo):,.2f}",
                estado_display,
                pago.referencia_pago or 'N/A',
                fecha_pago
            ])

        # Anchos de columnas (ajustados para pagos)
        col_widths = [
            0.6 * inch,   # ID
            0.7 * inch,   # Venta
            1.5 * inch,   # Cliente
            1.0 * inch,   # Método
            0.8 * inch,   # Total
            0.8 * inch,   # Pagado
            0.8 * inch,   # Saldo
            1.0 * inch,   # Estado
            1.5 * inch,   # Referencia
            1.0 * inch,   # Fecha Pago
        ]

        # Crear tabla
        table = Table(data, colWidths=col_widths, repeatRows=1)

        # Estilo EXACTAMENTE igual que usuarios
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
            # Montos alineados a la derecha
            ('ALIGN', (4, 1), (6, -1), 'RIGHT'),
        ])

        table.setStyle(table_style)
        elements.append(table)

        # RESUMEN (mismo estilo que usuarios)
        elements.append(Spacer(1, 0.4 * inch))
        
        # Calcular estadísticas
        total_pagos = pagos.count()
        
        # Contar por estado
        from django.db.models import Q
        pagos_completados = pagos.filter(Q(estado='completado') | Q(estado='CO')).count()
        pagos_pendientes = pagos.filter(Q(estado='pendiente') | Q(estado='PE')).count()
        pagos_procesando = pagos.filter(Q(estado='procesando') | Q(estado='PR')).count()
        pagos_fallidos = pagos.filter(Q(estado='fallido') | Q(estado='FA')).count()
        pagos_cancelados = pagos.filter(Q(estado='cancelado') | Q(estado='CA')).count()
        
        total_monto = sum(pago.monto_total for pago in pagos)
        total_pagado = sum(pago.monto_pagado for pago in pagos)
        saldo_total = total_monto - total_pagado

        summary_data = [
            ['RESUMEN DE PAGOS'],
            [f'Total de pagos: {total_pagos}'],
            [f'Pagos completados: {pagos_completados}'],
            [f'Pagos pendientes: {pagos_pendientes}'],
            [f'Pagos procesando: {pagos_procesando}'],
            [f'Pagos fallidos: {pagos_fallidos}'],
            [f'Pagos cancelados: {pagos_cancelados}'],
            [f'Monto total: ${total_monto:,.2f}'],
            [f'Total pagado: ${total_pagado:,.2f}'],
            [f'Saldo pendiente: ${saldo_total:,.2f}'],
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

        # Pie de página (mismo que usuarios)
        elements.append(Spacer(1, 0.3 * inch))
        footer = Paragraph(
            "© Euphoria - Sistema de Gestión de Belleza | Reporte generado automáticamente",
            ParagraphStyle(name='Footer', fontSize=9, textColor=colors.grey, alignment=TA_CENTER)
        )
        elements.append(footer)

        # Generar PDF
        doc.build(elements)
        return response

    except Exception as e:
        logging.error(f"Error al exportar pagos a PDF: {str(e)}")
        return HttpResponse(f"Error al generar el archivo PDF: {str(e)}", status=500)