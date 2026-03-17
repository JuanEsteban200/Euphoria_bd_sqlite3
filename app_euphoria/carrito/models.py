from django.db import models
from django.contrib.auth.models import User
from apl_euphoria.models import Producto, Cliente
from django.core.validators import MinValueValidator
from decimal import Decimal


class Carrito(models.Model):
    """Modelo para el carrito de compras"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    session_key = models.CharField(max_length=40, null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Carrito'
        verbose_name_plural = 'Carritos'

    def __str__(self):
        if self.user:
            return f"Carrito de {self.user.username}"
        return f"Carrito de sesión {self.session_key}"

    def get_total(self):
        """Calcula el total del carrito"""
        total = sum(item.get_subtotal() for item in self.items.all())
        return total

    def get_cantidad_items(self):
        """Obtiene la cantidad total de items en el carrito"""
        return sum(item.cantidad for item in self.items.all())


class ItemCarrito(models.Model):
    """Modelo para los items del carrito"""
    carrito = models.ForeignKey(Carrito, on_delete=models.CASCADE, related_name='items')
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    cantidad = models.IntegerField(default=1, validators=[MinValueValidator(1)])
    fecha_agregado = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Item de Carrito'
        verbose_name_plural = 'Items de Carrito'
        unique_together = ('carrito', 'producto')

    def __str__(self):
        return f"{self.cantidad} x {self.producto.nombre}"

    def get_subtotal(self):
        """Calcula el subtotal del item"""
        return self.producto.precio * self.cantidad


class PedidoCarrito(models.Model):
    """Modelo para los pedidos/órdenes de compra desde el carrito"""

    # Estado general del pedido
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('procesando', 'Procesando'),
        ('enviado', 'Enviado'),
        ('entregado', 'Entregado'),
        ('cancelado', 'Cancelado'),
    ]

    # Estado del envío
    ESTADO_ENVIO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('en_transito', 'En tránsito'),
        ('entregado', 'Entregado'),
        ('devuelto', 'Devuelto'),
        ('cancelado', 'Cancelado'),
    ]

    # 🔹 ESTADO DE PAGO MEJORADO
    ESTADO_PAGO_CHOICES = [
        ('no_pagado', 'No Pagado'),
        ('pendiente_aprobacion', 'Pendiente Aprobación'),
        ('pagado', 'Pagado'),
        ('reembolsado', 'Reembolsado'),
    ]

    # 🔹 MÉTODO DE PAGO (NUEVO)
    METODO_PAGO_CHOICES = [
        ('EF', 'Efectivo'),
        ('CO', 'Contra entrega'),
        ('TC', 'Tarjeta de crédito'),
        ('TD', 'Tarjeta de débito'),
        ('TR', 'Transferencia bancaria'),
        ('NE', 'Nequi'),
        ('DA', 'Daviplata'),
        ('PSE', 'PSE'),
    ]

    # 🔹 NUEVOS CAMPOS
    comprobante = models.FileField(
        upload_to='comprobantes/',
        null=True,
        blank=True,
        help_text="Comprobante de pago (transferencia, Nequi, Daviplata)"
    )

    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name='pedidos_carrito')
    numero_pedido = models.CharField(max_length=20, unique=True, editable=False)

    # === AGREGA ESTOS 2 CAMPOS AL MODELO PedidoCarrito ===
    requiere_factura_fisica = models.BooleanField(
        default=False,
        verbose_name="Requiere factura física",
        help_text="El cliente quiere factura en papel al recibir el pedido"
    )

    activo = models.BooleanField(default=True, verbose_name='activo',
                                 help_text="Si está desactivado, no aparece en el listado principal")

    guia_enviada = models.BooleanField(default=False, verbose_name="Correo de envío enviado")
    venta_generada = models.BooleanField(default=False, help_text="Indica si ya se creó la venta/factura")
    numero_factura = models.CharField(max_length=20, blank=True, null=True, help_text="Ej: F-000123")
    fecha_facturacion = models.DateField(null=True, blank=True, help_text="Fecha en que se generó la factura")

    correo_factura_enviado = models.BooleanField(
        default=False,
        help_text="Indica si ya se envió el correo con factura al cliente"
    )

    # Datos de envío
    nombre_completo = models.CharField(max_length=200)
    telefono = models.CharField(max_length=20)
    email = models.EmailField()
    direccion = models.CharField(max_length=255)
    direccion_secundaria = models.CharField(max_length=255, blank=True, null=True,
                                            help_text="Dirección secundaria (opcional)")

    # 🔹 CAMBIO: Departamento y Municipio separados
    departamento = models.CharField(max_length=100, verbose_name="Departamento")
    municipio = models.CharField(
        max_length=100,
        verbose_name="Municipio/Ciudad",
        default="Sin especificar",  # 🔹 VALOR POR DEFECTO
        blank=True,  # 🔹 Permite vacío temporalmente
        null=True  # 🔹 Permite nulo temporalmente
    )

    codigo_postal = models.CharField(max_length=10, blank=True, null=True)
    notas = models.TextField(blank=True, null=True)

    # Información del pedido
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='pendiente')

    # 🔹 Nuevos campos de envío y pago
    empresa_envio = models.CharField(max_length=100, blank=True, null=True)
    numero_guia = models.CharField(max_length=50, blank=True, null=True)
    estado_envio = models.CharField(max_length=20, choices=ESTADO_ENVIO_CHOICES, default='pendiente')
    estado_pago = models.CharField(max_length=20, choices=ESTADO_PAGO_CHOICES, default='no_pagado')

    # 🔹 Nuevo campo método de pago
    metodo_pago = models.CharField(
        max_length=5,
        choices=METODO_PAGO_CHOICES,
        default='CO',
        help_text="Método de pago elegido por el cliente"
    )

    # Motivo de cancelación
    motivo_cancelacion = models.TextField(blank=True, null=True,
                                          help_text="Motivo de cancelación (visible solo si el envío fue cancelado)")

    # Fechas
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Pedido de Carrito'
        verbose_name_plural = 'Pedidos de Carrito'
        ordering = ['-fecha_creacion']

    def __str__(self):
        return f"Pedido {self.numero_pedido} - {self.cliente.nombre_completo}"

    def save(self, *args, **kwargs):
        if not self.numero_pedido:
            import uuid
            self.numero_pedido = f"PED-{uuid.uuid4().hex[:8].upper()}"

        # 🔹 Para compatibilidad con datos existentes que usan 'ciudad'
        if not self.municipio and hasattr(self, 'ciudad'):
            self.municipio = self.ciudad

        super().save(*args, **kwargs)


class DetallePedidoCarrito(models.Model):
    """Modelo para los detalles de cada pedido"""
    pedido = models.ForeignKey(PedidoCarrito, on_delete=models.CASCADE, related_name='detalles')
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    cantidad = models.IntegerField(validators=[MinValueValidator(1)])
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = 'Detalle de Pedido de Carrito'
        verbose_name_plural = 'Detalles de Pedidos de Carrito'

    def __str__(self):
        return f"{self.cantidad} x {self.producto.nombre} - Pedido {self.pedido.numero_pedido}"

    def save(self, *args, **kwargs):
        # Calcular subtotal automáticamente
        self.subtotal = self.cantidad * self.precio_unitario
        super().save(*args, **kwargs)