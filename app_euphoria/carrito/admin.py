# carrito/admin.py
from django.contrib import admin
from .models import Carrito, ItemCarrito, PedidoCarrito, DetallePedidoCarrito
from django.core.mail import send_mail
from django.conf import settings
from django.contrib import messages


@admin.action(description="Aprobar pago con comprobante")
def aprobar_pago(modeladmin, request, queryset):
    actualizados = 0
    for pedido in queryset.filter(estado_pago='pendiente_aprobacion'):
        pedido.estado_pago = 'pagado'
        pedido.save(update_fields=['estado_pago'])
        send_mail(
            '¡Pago aprobado! - EUPHORIA',
            f'Hola {pedido.nombre_completo},\n\nTu pago ha sido aprobado correctamente.\n\n'
            f"Pedido: {pedido.numero_pedido}\nTotal: ${pedido.total:,.0f} COP\n\n"
            f"¡Pronto te enviaremos tu pedido!\n\nGracias por tu compra.",
            settings.DEFAULT_FROM_EMAIL,
            [pedido.email],
            fail_silently=False,
        )
        actualizados += 1
    messages.success(request, f"{actualizados} pagos aprobados y clientes notificados.")


# -----------------------------
# Inline de Items dentro del Carrito
# -----------------------------
class ItemCarritoInline(admin.TabularInline):
    model = ItemCarrito
    extra = 0
    readonly_fields = ('fecha_agregado',)


# -----------------------------
# Admin del Carrito
# -----------------------------
@admin.register(Carrito)
class CarritoAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'session_key', 'get_cantidad_items', 'get_total', 'fecha_creacion')
    list_filter = ('fecha_creacion', 'fecha_actualizacion')
    search_fields = ('user__username', 'session_key')
    inlines = [ItemCarritoInline]
    readonly_fields = ('fecha_creacion', 'fecha_actualizacion')


# -----------------------------
# Inline de Detalles dentro del Pedido
# -----------------------------
class DetallePedidoCarritoInline(admin.TabularInline):
    model = DetallePedidoCarrito
    extra = 0
    readonly_fields = ('subtotal',)


# -----------------------------
# Admin de los Pedidos - VERSIÓN FINAL Y COMPLETA
# -----------------------------
@admin.register(PedidoCarrito)
class PedidoCarritoAdmin(admin.ModelAdmin):
    list_display = (
        'numero_pedido',
        'cliente',
        'nombre_completo',
        'telefono',
        'estado_pago',           # APARECE AHORA
        'estado_envio',          # YA APARECÍA
        'empresa_envio',
        'numero_guia',
        'total',
        'fecha_creacion',
        'guia_enviada'            # Para ver si ya se envió el correo
    )
    list_filter = (
        'estado_pago',           # FILTRO POR ESTADO DE PAGO
        'estado_envio',
        'empresa_envio',
        'departamento',          # 🔹 CAMBIO: 'ciudad' por 'departamento' (o 'municipio')
        'fecha_creacion',
        'metodo_pago'
    )
    search_fields = (
        'numero_pedido',
        'nombre_completo',
        'email',
        'telefono',
        'cliente__nombre_completo',
        'numero_guia',
        'departamento',          # 🔹 AGREGAR departamento a búsqueda
        'municipio'              # 🔹 AGREGAR municipio a búsqueda
    )
    readonly_fields = (
        'numero_pedido',
        'fecha_creacion',
        'fecha_actualizacion',
        'guia_enviada',
        'correo_factura_enviado'
    )
    inlines = [DetallePedidoCarritoInline]
    actions = [aprobar_pago]

    fieldsets = (
        ('Información Principal', {
            'fields': ('numero_pedido', 'cliente', 'nombre_completo', 'telefono', 'email')
        }),
        ('Estado del Pedido', {
            'fields': ('estado_pago', 'estado_envio', 'metodo_pago')
        }),
        ('Datos de Envío', {
            'fields': ('empresa_envio', 'numero_guia', 'direccion', 'direccion_secundaria',
                       'departamento', 'municipio', 'codigo_postal')  # 🔹 CAMBIO: 'ciudad' por 'municipio'
        }),
        ('Detalles del Pedido', {
            'fields': ('total', 'requiere_factura_fisica', 'notas', 'comprobante')
        }),
        ('Control Interno', {
            'fields': ('guia_enviada', 'correo_factura_enviado', 'motivo_cancelacion'),
            'classes': ('collapse',)
        }),
        ('Fechas', {
            'fields': ('fecha_creacion', 'fecha_actualizacion'),
            'classes': ('collapse',)
        }),
    )

    # Para que se vea bonito el total con puntos
    def total(self, obj):
        return f"${obj.total:,.0f} COP"
    total.short_description = "Total"

    # Opcional: colorear estado de pago
    def estado_pago(self, obj):
        colores = {
            'pagado': 'green',
            'pendiente_aprobacion': 'orange',
            'no_pagado': 'red',
            'reembolsado': 'purple'
        }
        color = colores.get(obj.estado_pago, 'black')
        return f'<span style="color:{color}; font-weight:bold;">{obj.get_estado_pago_display()}</span>'
    estado_pago.allow_tags = True
    estado_pago.short_description = "Estado Pago"


# -----------------------------
# Admin de los Detalles del Pedido
# -----------------------------
@admin.register(DetallePedidoCarrito)
class DetallePedidoCarritoAdmin(admin.ModelAdmin):
    list_display = ('id', 'pedido', 'producto', 'cantidad', 'precio_unitario', 'subtotal')
    list_filter = ('pedido__estado_pago', 'pedido__estado_envio')
    search_fields = ('pedido__numero_pedido', 'producto__nombre')
    readonly_fields = ('subtotal',)