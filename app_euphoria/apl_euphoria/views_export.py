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
from apl_euphoria.models import Producto,CategoriaProducto,MarcaCosmetico,Promocion,Compra,Proveedor,Cliente,Administrador,Vendedor,User,Venta,Pedido
from datetime import datetime
import locale
from django.apps import apps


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

# ======================EXEL PEDIDOS======================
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
    
    # Lista de empresas de envío comunes (DEFINIR AQUÍ PARA AMBOS BLOQUES)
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

    # ========== PEDIDOS LOCALES (Modelo Pedido) ==========
    try:
        pedidos_locales = Pedido.objects.all().select_related(
            'id_cliente', 'id_vendedor'
        ).prefetch_related('detalles')
        
        print(f"=== PEDIDOS LOCALES ===")
        print(f"Encontrados: {pedidos_locales.count()}")
        contador_local = 0

        for i, pedido in enumerate(pedidos_locales, 1):
            contador_local += 1
            contador_total += 1
            print(f"Procesando pedido local {i}/{pedidos_locales.count()}: ID: {pedido.id_pedido}")

            # Cliente
            cliente_nombre = "Sin cliente"
            cliente_telefono = "Sin teléfono"
            cliente_email = "Sin email"

            if pedido.id_cliente:
                cliente = pedido.id_cliente
                cliente_nombre = cliente.nombre_completo or (cliente.user.get_full_name() if hasattr(cliente, 'user') else "Cliente") or "Cliente"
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
            pedidos_web = PedidoCarrito.objects.all()
            print(f"\n=== PEDIDOS WEB ===")
            print(f"Encontrados: {pedidos_web.count()}")
            contador_web = 0

            for i, pedido in enumerate(pedidos_web, 1):
                contador_web += 1
                contador_total += 1
                print(f"Procesando pedido web {i}/{pedidos_web.count()}: ID: {pedido.id} - {pedido.numero_pedido}")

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
                metodo_pago = pedido.get_metodo_pago_display() if hasattr(pedido, 'get_metodo_pago_display') else "Transferencia bancaria"
                
                # ========== ESTADO DE PAGO Y ENVÍO ==========
                estado_pago = "Sin estado"
                estado_envio = "Sin estado"
                
                if hasattr(pedido, 'estado_pago'):
                    estado_pago = pedido.estado_pago
                    # Convertir a texto si es choice field
                    if hasattr(pedido, 'get_estado_pago_display'):
                        estado_pago = pedido.get_estado_pago_display()
                
                if hasattr(pedido, 'estado_envio'):
                    estado_envio = pedido.estado_envio
                    # Convertir a texto si es choice field
                    if hasattr(pedido, 'get_estado_envio_display'):
                        estado_envio = pedido.get_estado_envio_display()
                elif hasattr(pedido, 'estado'):
                    estado_envio = pedido.estado
                    if hasattr(pedido, 'get_estado_display'):
                        estado_envio = pedido.get_estado_display()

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
                # ¡IMPORTANTE! En PedidoCarrito el campo se llama "direccion", no "direccion_entrega"
                direccion_web = pedido.direccion if hasattr(pedido, 'direccion') and pedido.direccion else "Sin dirección"
                
                # Si hay dirección secundaria, concatenarla
                if hasattr(pedido, 'direccion_secundaria') and pedido.direccion_secundaria:
                    direccion_web = f"{direccion_web} - {pedido.direccion_secundaria}"
                
                # Empresa de envío y número de guía (ya existen en PedidoCarrito)
                empresa_envio_web = pedido.empresa_envio if hasattr(pedido, 'empresa_envio') and pedido.empresa_envio else "No especificada"
                numero_guia_web = pedido.numero_guia if hasattr(pedido, 'numero_guia') and pedido.numero_guia else "No especificado"
                
                # Si no hay en campos directos, buscar en notas
                if empresa_envio_web == "No especificada" or numero_guia_web == "No especificado":
                    texto_busqueda_web = ""
                    if hasattr(pedido, 'notas') and pedido.notas:
                        texto_busqueda_web = pedido.notas
                    
                    if empresa_envio_web == "No especificada":
                        for empresa in empresas_envio:  # ¡AHORA ESTÁ DEFINIDA!
                            if empresa.lower() in texto_busqueda_web.lower():
                                empresa_envio_web = empresa
                                break
                    
                    if numero_guia_web == "No especificado":
                        for patron in patrones_guia:  # ¡AHORA ESTÁ DEFINIDA!
                            coincidencias = re.findall(patron, texto_busqueda_web, re.IGNORECASE)
                            if coincidencias:
                                numero_guia_web = coincidencias[0]
                                if isinstance(numero_guia_web, tuple):
                                    numero_guia_web = numero_guia_web[0]
                                break

                # ========== DIRECCIÓN COMPLETA (incluir ciudad y departamento) ==========
                direccion_completa = direccion_web
                if hasattr(pedido, 'ciudad') and pedido.ciudad:
                    direccion_completa = f"{direccion_completa}, {pedido.ciudad}"
                if hasattr(pedido, 'departamento') and pedido.departamento:
                    direccion_completa = f"{direccion_completa}, {pedido.departamento}"

                ws.append([
                    f"WEB-{pedido.numero_pedido}",
                    pedido.fecha_creacion.strftime("%d/%m/%Y %H:%M") if hasattr(pedido, 'fecha_creacion') and pedido.fecha_creacion else "",
                    cliente_nombre,
                    cliente_telefono,
                    cliente_email,
                    "Sistema Web",
                    "Página Web",
                    metodo_pago,
                    estado_pago,
                    estado_envio,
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
        # No agregar fila de error si ya hay datos
        if ws.max_row == 1:
            ws.append([f"Error en pedidos web: {str(e)}"])

    print(f"\n=== RESUMEN FINAL ===")
    print(f"TOTAL DE PEDIDOS PROCESADOS: {contador_total}")
    print(f"Filas en Excel (incluyendo encabezado): {ws.max_row}")

    

    # ========== FORMATEAR EXCEL ==========
    # Ajustar anchos
    column_widths = {
        'A': 20,  # ID PEDIDO
        'B': 18,  # FECHA PEDIDO
        'C': 25,  # CLIENTE
        'D': 15,  # TELÉFONO
        'E': 25,  # EMAIL
        'F': 20,  # VENDEDOR
        'G': 15,  # ORIGEN
        'H': 20,  # MÉTODO DE PAGO
        'I': 18,  # ESTADO DE PAGO
        'J': 18,  # ESTADO DE ENVÍO
        'K': 15,  # TOTAL
        'L': 10,  # ITEMS
        'M': 20,  # EMPRESA DE ENVÍO
        'N': 20,  # NÚMERO DE GUÍA
        'O': 40,  # DIRECCIÓN ENTREGA
    }

    for col, width in column_widths.items():
        ws.column_dimensions[col].width = width

    # Formato moneda para Total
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

# ====================== PDF PRODUCTOS======================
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
        descripcion = (cat.descripcion[:80] + '...') if cat.descripcion and len(cat.descripcion) > 80 else (cat.descripcion or '-')
        data.append([
            str(cat.id_categoria),
            cat.nombre[:30],
            descripcion,
        ])

    # Anchos de columnas optimizados
    col_widths = [
        0.8*inch,  # ID
        2.5*inch,  # Nombre
        4.5*inch,  # Descripción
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
        detalles = (marca.detalles[:80] + '...') if marca.detalles and len(marca.detalles) > 80 else (marca.detalles or '-')
        data.append([
            str(marca.id_marca),
            marca.nombre[:30],
            detalles,
        ])

    # Anchos de columnas optimizados
    col_widths = [
        0.8*inch,  # ID
        2.5*inch,  # Nombre
        4.9*inch,  # Detalles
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
    promociones = Promocion.objects.all().select_related('producto')

    for promo in promociones:
        descripcion = (promo.descripcion[:50] + '...') if promo.descripcion and len(promo.descripcion) > 50 else (promo.descripcion or '-')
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
        0.6*inch,  # ID
        1.8*inch,  # Producto
        3.6*inch,  # Descripción
        1.0*inch,  # Descuento
        1.2*inch,  # Fecha Inicio
        1.2*inch,  # Fecha Fin
        0.8*inch,  # Estado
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
    compras = Compra.objects.all().select_related('proveedor', 'producto', 'administrador')

    for compra in compras:
        total = compra.cantidad * compra.precio_unitario
        data.append([
            str(compra.id_compra),
            compra.proveedor.nombre_Empresa[:20],
            compra.producto.nombre[:20],
            str(compra.cantidad),
            f"${float(compra.precio_unitario):,.2f}",
            f"${float(total):,.2f}",
            compra.fecha_compra.strftime('%d/%m/%Y'),
            compra.administrador.nombre[:15],
        ])

    # Anchos de columnas optimizados
    col_widths = [
        0.6*inch,  # ID
        1.5*inch,  # Proveedor
        1.5*inch,  # Producto
        0.8*inch,  # Cantidad
        1.0*inch,  # Precio Unit.
        1.0*inch,  # Total
        1.0*inch,  # Fecha
        1.2*inch,  # Admin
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


# ====================== PDF PROVEEDORES ======================
def exportar_proveedores_pdf(request):
    # Crear respuesta HTTP
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="proveedores_euphoria.pdf"'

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
    elements.append(Paragraph("LISTA DE PROVEEDORES - EUPHORIA", title_style))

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
    data = [['ID', 'Empresa', 'NIT', 'Representante', 'Teléfono', 'Correo', 'Ciudad', 'Categoría']]
    proveedores = Proveedor.objects.all().select_related('productos_servicios')

    for prov in proveedores:
        data.append([
            str(prov.id_proveedor),
            prov.nombre_Empresa[:20],
            prov.Nit[:15],
            prov.representante[:20],
            prov.telefono[:12],
            prov.correo[:20],
            prov.ciudad[:15],
            prov.productos_servicios.nombre[:15] if prov.productos_servicios else '-',
        ])

    # Anchos de columnas optimizados
    col_widths = [
        0.6*inch,  # ID
        1.5*inch,  # Empresa
        1.0*inch,  # NIT
        1.5*inch,  # Representante
        1.0*inch,  # Teléfono
        1.5*inch,  # Correo
        1.0*inch,  # Ciudad
        1.2*inch,  # Categoría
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


# ====================== PDF CLIENTES ======================
def exportar_clientes_pdf(request):
    # Crear respuesta HTTP
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="clientes_euphoria.pdf"'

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
    elements.append(Paragraph("LISTA DE CLIENTES - EUPHORIA", title_style))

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
    data = [['ID', 'Nombre Completo', 'Tipo Doc.', 'N° Documento', 'Teléfono', 'Fecha Registro']]
    clientes = Cliente.objects.all().select_related('user')

    for cliente in clientes:
        nombre_completo = cliente.nombre_completo or cliente.user.get_full_name() or cliente.user.username
        data.append([
            str(cliente.id_cliente),
            nombre_completo[:25],
            cliente.Tipo_documento,
            cliente.numero_documento or '-',
            cliente.numero_telefono,
            cliente.fecha_registro.strftime('%d/%m/%Y'),
        ])

    # Anchos de columnas optimizados
    col_widths = [
        0.6*inch,  # ID
        2.0*inch,  # Nombre Completo
        1.0*inch,  # Tipo Doc.
        1.2*inch,  # N° Documento
        1.0*inch,  # Teléfono
        1.2*inch,  # Fecha Registro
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
    # Crear respuesta HTTP
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="administradores_euphoria.pdf"'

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
    elements.append(Paragraph("LISTA DE ADMINISTRADORES - EUPHORIA", title_style))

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
    data = [['ID', 'Nombre', 'Tipo Doc.', 'N° Documento', 'Dirección', 'Teléfono']]
    administradores = Administrador.objects.all().select_related('user')

    for admin in administradores:
        data.append([
            str(admin.id_administrador),
            admin.nombre[:20],
            admin.tipo_documento,
            admin.numero_documento[:15],
            admin.direccion[:25],
            admin.telefono[:12],
        ])

    # Anchos de columnas optimizados
    col_widths = [
        0.6*inch,  # ID
        1.5*inch,  # Nombre
        1.0*inch,  # Tipo Doc.
        1.2*inch,  # N° Documento
        2.0*inch,  # Dirección
        1.0*inch,  # Teléfono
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
    total = administradores.count()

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


# ====================== PDF VENDEDORES ======================
def exportar_vendedores_pdf(request):
    # Crear respuesta HTTP
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="vendedores_euphoria.pdf"'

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
    elements.append(Paragraph("LISTA DE VENDEDORES - EUPHORIA", title_style))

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
    data = [['ID', 'Nombre Completo', 'Tipo Doc.', 'N° Documento', 'Teléfono', 'Dirección', 'Estado']]
    vendedores = Vendedor.objects.all().select_related('user')

    for vend in vendedores:
        data.append([
            str(vend.id_vendedor),
            vend.nombre_completo[:20],
            vend.tipo_documento,
            vend.numero_documento[:15],
            vend.telefono[:12],
            vend.direccion[:25],
            vend.estado_display
        ])

    # Anchos de columnas optimizados
    col_widths = [
        0.6*inch,  # ID
        1.5*inch,  # Nombre Completo
        1.0*inch,  # Tipo Doc.
        1.2*inch,  # N° Documento
        1.0*inch,  # Teléfono
        2.0*inch,  # Dirección
        0.9*inch,  # Estado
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

    # Resaltar vendedores inactivos
    for i, vend in enumerate(vendedores, start=1):
        if vend.estado_display != 'Activo':
            table_style.add('TEXTCOLOR', (6, i), (6, i), colors.HexColor("#C62828"))  # Rojo
            table_style.add('FONTNAME', (6, i), (6, i), 'Helvetica-Bold')
            table_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor("#FFF5F5"))  # Fondo rojo claro

    table.setStyle(table_style)
    elements.append(table)

    # === RESUMEN FINAL ===
    elements.append(Spacer(1, 0.4 * inch))
    total = vendedores.count()
    activos = vendedores.filter(estado='A').count()
    inactivos = total - activos

    summary_data = [
        ['RESUMEN DE VENDEDORES'],
        [f'Total de vendedores: {total}'],
        [f'Vendedores activos: {activos}'],
        [f'Vendedores inactivos: {inactivos}'],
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


# ====================== PDF USUARIOS ======================
def exportar_usuarios_pdf(request):
    # Crear respuesta HTTP
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="usuarios_euphoria.pdf"'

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
    elements.append(Paragraph("LISTA DE USUARIOS - EUPHORIA", title_style))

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
    data = [['ID', 'Username', 'Email', 'Nombre Completo', 'Fecha Registro', 'Último Login', 'Activo']]
    usuarios = User.objects.all()

    for user in usuarios:
        nombre_completo = user.get_full_name() or '-'
        ultimo_login = user.last_login.strftime('%d/%m/%Y %H:%M') if user.last_login else '-'
        data.append([
            str(user.id),
            user.username[:15],
            user.email[:25] if user.email else '-',
            nombre_completo[:20],
            user.date_joined.strftime('%d/%m/%Y'),
            ultimo_login,
            'Sí' if user.is_active else 'No',
        ])

    # Anchos de columnas optimizados
    col_widths = [
        0.6*inch,  # ID
        1.2*inch,  # Username
        2.0*inch,  # Email
        1.5*inch,  # Nombre Completo
        1.2*inch,  # Fecha Registro
        1.2*inch,  # Último Login
        0.8*inch,  # Activo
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

    # Resaltar usuarios inactivos
    for i, user in enumerate(usuarios, start=1):
        if not user.is_active:
            table_style.add('TEXTCOLOR', (6, i), (6, i), colors.HexColor("#C62828"))  # Rojo
            table_style.add('FONTNAME', (6, i), (6, i), 'Helvetica-Bold')
            table_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor("#FFF5F5"))  # Fondo rojo claro

    table.setStyle(table_style)
    elements.append(table)

    # === RESUMEN FINAL ===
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


# ====================== PDF PEDIDOS ======================
def exportar_pedidos_pdf(request):
    # Crear respuesta HTTP
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="pedidos_euphoria.pdf"'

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
    elements.append(Paragraph("LISTA DE PEDIDOS - EUPHORIA", title_style))

    # Subtítulo con fecha
    try:
        locale.setlocale(locale.LC_TIME, 'es_ES.UTF-8')
    except locale.Error:
        try:
            locale.setlocale(locale.LC_TIME, 'Spanish_Spain')
        except locale.Error:
            pass  # Fallback to default
    fecha = datetime.now().strftime("%d de %B de %Y - %I:%M %p")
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
    data = [['ID', 'Fecha', 'Cliente','Origen', 'Método Pago', 'Estado Pago', 'Estado Envío', 'Elementos', 'Total', 'Dirección Entrega']]
    
    # Pedidos locales
    pedidos = Pedido.objects.select_related('id_cliente').filter(activo=True).all()
    
    for ped in pedidos:
        cliente_nombre = ped.id_cliente.nombre_completo if ped.id_cliente.nombre_completo else ped.id_cliente.user.get_full_name() or ped.id_cliente.user.username
        origen_display = ped.get_origen_display()
        metodo_display = ped.get_metodo_pago_display()
        estado_pago_display = ped.get_estado_pago_display()
        estado_envio_display = ped.get_estado_envio_display()
        elementos = ped.detalles.count()
        total_str = f"${ped.total:,.2f}"
        direccion_trunc = (ped.direccion_entrega[:30] + "...") if len(ped.direccion_entrega) > 30 else ped.direccion_entrega

        data.append([
            str(ped.id_pedido),
            ped.fecha.strftime("%d/%m/%Y %H:%M"),
            cliente_nombre,
            origen_display,
            metodo_display,
            estado_pago_display,
            estado_envio_display,
            str(elementos),
            total_str,
            direccion_trunc
        ])
    
    # Pedidos web (PedidoCarrito)
    try:
        if apps.is_installed('carrito') and apps.get_model('carrito', 'PedidoCarrito'):
            PedidoCarrito = apps.get_model('carrito', 'PedidoCarrito')
            pedidos_carrito = PedidoCarrito.objects.filter(activo=True).all()
            
            for ped in pedidos_carrito:
                cliente_nombre = ped.cliente.nombre_completo if ped.cliente.nombre_completo else ped.cliente.user.get_full_name() or ped.cliente.user.username
                origen_display = "Página Web"
                metodo_display = ped.get_metodo_pago_display()
                estado_pago_display = ped.get_estado_pago_display()
                estado_envio_display = ped.get_estado_envio_display()
                elementos = ped.detalles.count()
                total_str = f"${ped.total:,.2f}"
                direccion_trunc = (ped.direccion[:30] + "...") if len(ped.direccion) > 30 else ped.direccion

                data.append([
                    str(ped.id),
                    ped.fecha_creacion.strftime("%d/%m/%Y %H:%M"),
                    cliente_nombre,
                    origen_display,
                    metodo_display,
                    estado_pago_display,
                    estado_envio_display,
                    str(elementos),
                    total_str,
                    direccion_trunc
                ])
    except Exception as e:
        pass  # Ignore if PedidoCarrito doesn't exist or has issues

    # Anchos de columnas optimizados
    col_widths = [
        0.4*inch,  # ID
        1.2*inch,  # Fecha
        1.0*inch,  # Cliente
        0.9*inch,  # Origen
        1.5*inch,  # Método Pago
        1.5*inch,  # Estado Pago
        1.1*inch,  # Estado Envío
        1.0*inch,  # Items
        0.7*inch,  # Total
        1.5*inch   # Dirección
    ]

    # Crear tabla
    table = Table(data, colWidths=col_widths, repeatRows=1)

    # Estilo profesional y elegante
    table_style = TableStyle([
        # Encabezado
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4789")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-2, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-2, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),

        # Celdas de datos
        ('GRID', (0, 0), (-2, -2), 0.7, colors.HexColor("#DDDDDD")),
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

    # Resaltar pedidos cancelados
    for i, row in enumerate(data[1:], start=1):  # Skip header
        if len(row) > 6 and row[6] == 'cancelado':  # Estado Envío is column 6 (0-indexed)
            table_style.add('TEXTCOLOR', (6, i), (6, i), colors.HexColor("#C62828"))  # Rojo para estado envío
            table_style.add('FONTNAME', (6, i), (6, i), 'Helvetica-Bold')
            table_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor("#FFF5F5"))  # Fondo rojo claro

    table.setStyle(table_style)
    elements.append(table)

    # === RESUMEN FINAL ===
    elements.append(Spacer(1, 0.4 * inch))
    total_pedidos = len(data) - 1  # Subtract header
    total_monto = 0
    pedidos_entregados = 0
    pedidos_pendientes = 0
    
    # CORRECCIÓN IMPORTANTE: Las columnas ahora son:
    # 0: ID, 1: Fecha, 2: Cliente, 3: Origen, 4: Método Pago, 5: Estado Pago, 
    # 6: Estado Envío, 7: Elementos, 8: Total, 9: Dirección
    
    for row in data[1:]:
        if len(row) > 8:  # Verificar que tenga la columna Total
            try:
                # Extraer el valor numérico del total (eliminar $ y comas)
                total_str = row[8].replace('$', '').replace(',', '')
                total_monto += float(total_str)
            except (ValueError, AttributeError, IndexError):
                pass  # Si hay error, simplemente pasar
        
        # VERIFICAR ESTADO DE ENVÍO (columna 6 - índice 6)
        if len(row) > 6 and row[6]:  # Verificar que tenga la columna Estado Envío
            estado_envio = row[6].lower().strip()
            
            # Verificar si contiene "entregado" (puede ser "Entregado" o similar)
            if 'entregado' in estado_envio:
                pedidos_entregados += 1
            # Verificar si contiene "pendiente" (puede ser "Pendiente" o similar)
            elif 'pendiente' in estado_envio:
                pedidos_pendientes += 1
            # También contar otros estados como "en camino", "cancelado", etc.
            elif estado_envio in ['en camino', 'procesando', 'preparando', 'enviado']:
                pedidos_pendientes += 1  # Estos también se consideran pendientes

    summary_data = [
        ['RESUMEN DE PEDIDOS'],
        [f'Total de pedidos: {total_pedidos}'],
        [f'Pedidos entregados: {pedidos_entregados}'],
        [f'Pedidos pendientes: {pedidos_pendientes}'],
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