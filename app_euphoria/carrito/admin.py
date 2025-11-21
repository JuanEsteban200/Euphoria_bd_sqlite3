from django.contrib import admin
from .models import Carrito, ItemCarrito, PedidoCarrito, DetallePedidoCarrito
from django.core.mail import send_mail
from django.conf import settings
from django.contrib import messages


@admin.action(description="Aprobar pago con comprobante")
def aprobar_pago(modeladmin, request, queryset):
    for pedido in queryset.filter(estado_pago='pendiente_aprobacion'):
        pedido.estado_pago = 'pagado'
        pedido.save()
        send_mail(
            '¡Pago aprobado!',
            f'Tu pedido #{pedido.numero_pedido} ha sido aprobado.',
            settings.DEFAULT_FROM_EMAIL,
            [pedido.email],
        )
    messages.success(request, f"{queryset.count()} pagos aprobados")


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
# Admin de los Items del Carrito
# -----------------------------
@admin.register(ItemCarrito)
class ItemCarritoAdmin(admin.ModelAdmin):
    list_display = ('id', 'carrito', 'producto', 'cantidad', 'get_subtotal', 'fecha_agregado')
    list_filter = ('fecha_agregado',)
    search_fields = ('producto__nombre', 'carrito__user__username')
    readonly_fields = ('fecha_agregado',)


# -----------------------------
# Inline de Detalles dentro del Pedido
# -----------------------------
class DetallePedidoCarritoInline(admin.TabularInline):
    model = DetallePedidoCarrito
    extra = 0
    readonly_fields = ('subtotal',)


# -----------------------------
# Admin de los Pedidos
# -----------------------------
@admin.register(PedidoCarrito)
class PedidoCarritoAdmin(admin.ModelAdmin):
    list_display = (
        'numero_pedido', 'cliente', 'nombre_completo', 'telefono', 'email',
        'direccion', 'ciudad', 'empresa_envio', 'numero_guia', 'estado_envio',
        'estado', 'total', 'fecha_creacion'
    )
    list_filter = ('estado', 'estado_envio', 'ciudad', 'fecha_creacion')
    search_fields = (
        'numero_pedido', 'nombre_completo', 'email',
        'telefono', 'cliente__nombre_completo', 'direccion'
    )
    readonly_fields = ('numero_pedido', 'fecha_creacion', 'fecha_actualizacion')
    inlines = [DetallePedidoCarritoInline]

    fieldsets = (
        ('Información del Pedido', {
            'fields': ('numero_pedido', 'cliente', 'estado', 'estado_envio', 'total')
        }),
        ('Datos de Envío', {
            'fields': (
                'nombre_completo', 'telefono', 'email',
                'direccion', 'ciudad', 'departamento', 'codigo_postal',
                'empresa_envio', 'numero_guia'
            )
        }),
        ('Notas y Fechas', {
            'fields': ('notas', 'fecha_creacion', 'fecha_actualizacion')
        }),
        
    )
    actions = [aprobar_pago]


# -----------------------------
# Admin de los Detalles del Pedido
# -----------------------------
@admin.register(DetallePedidoCarrito)
class DetallePedidoCarritoAdmin(admin.ModelAdmin):
    list_display = ('id', 'pedido', 'producto', 'cantidad', 'precio_unitario', 'subtotal')
    list_filter = ('pedido__estado',)
    search_fields = ('pedido__numero_pedido', 'producto__nombre')
    readonly_fields = ('subtotal',)
