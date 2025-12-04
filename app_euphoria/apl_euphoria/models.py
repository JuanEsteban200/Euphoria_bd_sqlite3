import uuid

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.utils import timezone
from decimal import Decimal

TIPO_DOCUMENTO_CHOICES = [
    ('', 'Seleccione un tipo de documento'),
    ('CC', 'Cédula de ciudadanía'),
    ('CE', 'Cédula de extranjería'),
    ('NIT', 'NIT'),
    ('PA', 'Pasaporte'),
]

class Administrador(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="administrador")
    id_administrador = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    tipo_documento = models.CharField(max_length=3, choices=TIPO_DOCUMENTO_CHOICES)
    numero_documento = models.CharField(max_length=20, unique=True)
    direccion = models.CharField(max_length=255)
    telefono = models.CharField(max_length=20)

    def delete(self, *args, **kwargs):
        # Primero eliminamos el usuario
        user = self.user
        super().delete(*args, **kwargs)
        # Luego eliminamos el User de Django
        if user:
            user.delete()

    def __str__(self):
        return self.nombre

class MetodoPago(models.TextChoices):
    EFECTIVO = 'efectivo', 'Efectivo'
    TARJETA = 'tarjeta', 'Tarjeta'
    TRANSFERENCIA = 'transferencia', 'Transferencia'
    NEQUI = 'nequi', 'Nequi'
    DAVIPLATA = 'daviplata', 'Daviplata'

class Producto(models.Model):
    ESTADO_CHOICES = [
        ('A', 'Activo'),
        ('I', 'Inactivo'),
    ]

    id_producto = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    cantidades = models.IntegerField()
    categoria = models.ForeignKey('CategoriaProducto', on_delete=models.CASCADE)
    marca = models.ForeignKey('MarcaCosmetico', on_delete=models.CASCADE)
    descripcion_breve = models.CharField(max_length=150, blank=True, null=True)
    imagen = models.ImageField(upload_to='productos/', blank=True, null=True)
    estado = models.CharField(max_length=1, choices=ESTADO_CHOICES, default='A')

    def __str__(self):
        return self.nombre

    def tiene_relaciones(self):
        """Verifica si el producto tiene relaciones con otras tablas"""
        return (
            self.detalles.exists() or  # DetalleVenta
            self.detalles_pedido.exists() or  # DetallePedido
            self.factura_set.exists() or  # Factura
            self.compra_set.exists() or  # Compra
            self.promocion_set.exists()  # Promocion
        )

class Cliente(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="cliente")
    id_cliente = models.AutoField(primary_key=True)
    nombre_completo = models.CharField(max_length=200, blank=True, null=True)  # <--- asegúrate de esto
    Tipo_documento = models.CharField(max_length=3, choices=TIPO_DOCUMENTO_CHOICES)
    numero_documento = models.CharField(max_length=50, unique=True, null=True, blank=True)
    numero_telefono = models.CharField(max_length=20)
    fecha_registro = models.DateField(auto_now_add=True)

    def delete(self, *args, **kwargs):
        # Primero eliminamos el usuario
        user = self.user
        super().delete(*args, **kwargs)
        # Luego eliminamos el User de Django
        if user:
            user.delete()

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class Vendedor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="vendedor")
    ESTADOV_CHOICES = [
        ('A', 'Activo'),
        ('I', 'Inactivo'),
        ('S', 'Suspendido'),   # opcional: útil si luego quieres bloquear sin borrar
    ]
    id_vendedor = models.AutoField(primary_key=True)
    nombre_completo = models.CharField(max_length=100)
    tipo_documento = models.CharField(
        max_length=3,
        choices=TIPO_DOCUMENTO_CHOICES,
    )
    numero_documento = models.CharField(max_length=20, unique=True)
    telefono = models.CharField(max_length=20)
    direccion = models.CharField(max_length=255)
    estado = models.CharField(max_length=1, choices=ESTADOV_CHOICES, default='A')

    def delete(self, *args, **kwargs):
        # Primero eliminamos el usuario
        user = self.user
        super().delete(*args, **kwargs)
        # Luego eliminamos el User de Django
        if user:
            user.delete()

    def __str__(self):
        return self.nombre_completo

    @property
    def estado_display(self):
        """Para acceder al nombre del estado en templates: vendedor.estado_display"""
        return dict(self.ESTADO_CHOICES).get(self.estado, 'Desconocido')

class Venta(models.Model):
    id_venta = models.AutoField(primary_key=True)
    id_vendedor = models.ForeignKey('Vendedor', on_delete=models.CASCADE)
    id_cliente = models.ForeignKey('Cliente', on_delete=models.CASCADE, null=True, blank=True)
    metodo_pago = models.CharField(max_length=20, choices=MetodoPago.choices, null=True, blank=True)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    fecha = models.DateField()
    id_pedido = models.ForeignKey('Pedido', on_delete=models.CASCADE, null=True, blank=True)  # Permitir nulos

    def __str__(self):
        return f"Venta {self.id_venta}"

    def save(self, *args, **kwargs):
        # CORRECCIÓN: No calcular total automáticamente en save()
        # El total se calculará manualmente en las views
        super().save(*args, **kwargs)

    def calcular_total(self):
        """Método separado para calcular el total"""
        if self.pk:  # Solo si ya tiene ID
            return sum(detalle.subtotal for detalle in self.detalles.all())
        return 0


class DetalleVenta(models.Model):
    venta = models.ForeignKey('Venta', on_delete=models.CASCADE, related_name='detalles')
    producto = models.ForeignKey('Producto', on_delete=models.PROTECT, related_name='detalles')
    cantidad = models.IntegerField(default=1)
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, editable=False)

    def save(self, *args, **kwargs):
        # Calcular subtotal antes de guardar
        self.subtotal = self.cantidad * self.precio_unitario
        super().save(*args, **kwargs)

        # CORRECCIÓN: Actualizar el total de la venta DESPUÉS de guardar el detalle
        if self.venta_id:
            self.actualizar_total_venta()

    def actualizar_total_venta(self):
        """Actualiza el total de la venta asociada"""
        if self.venta and self.venta.pk:
            total = sum(detalle.subtotal for detalle in self.venta.detalles.all())
            # Usar update() para evitar llamar save() recursivo
            Venta.objects.filter(pk=self.venta.pk).update(total=total)

    def __str__(self):
        return f"{self.producto} (x{self.cantidad}) - ${self.subtotal}"


class Pedido(models.Model):
    ESTADO_CHOICES = [
        ('P', 'Pendiente'),
        ('E', 'En proceso'),
        ('C', 'Completado'),
        ('X', 'Cancelado'),
    ]
    METODO_PAGO_CHOICES = [
        ('EF', 'Efectivo'),
        ('TC', 'Tarjeta de crédito'),
        ('TR', 'Transferencia'),
    ]
    
    id_pedido = models.AutoField(primary_key=True)
    id_cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE)
    fecha = models.DateField()
    estado = models.CharField(
        max_length=1,
        choices=ESTADO_CHOICES,
        default='P'
    )
    activo = models.BooleanField(default=False)
    metodo_pago = models.CharField(max_length=2, choices=METODO_PAGO_CHOICES, default='EF')
    observaciones = models.TextField(blank=True, null=True)
    fecha_entrega = models.DateField(
        blank=True,
        null=True,
        help_text="Fecha estimada de entrega del pedido."
    )

    def __str__(self):
        return f"Pedido #{self.id_pedido} - Cliente: {self.id_cliente} - {self.fecha}"

class DetallePedido(models.Model):
    id_detalle = models.AutoField(primary_key=True)
    id_pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name='detalles')
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT, related_name='detalles_pedido')
    cantidad = models.IntegerField(validators=[MinValueValidator(1)])
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0.01)])
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, editable=False, default=0.00)
    fecha_entrega = models.DateField(blank=True, null=True)

    def save(self, *args, **kwargs):
        self.subtotal = self.cantidad * self.precio_unitario
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Detalle #{self.id_detalle} - Pedido #{self.id_pedido.id_pedido} - {self.producto.nombre}"
    
class metodoPago(models.TextChoices):
    EFECTIVO = 'efectivo', 'Efectivo'
    TARJETA = 'tarjeta', 'Tarjeta'
    TRANSFERENCIA = 'transferencia', 'Transferencia'
    NEQUI = 'nequi', 'Nequi'
    DAVIPLATA = 'daviplata', 'Daviplata'


class ConfirmacionPago(models.TextChoices):
    PAGADO = 'pagado', 'Pagado'
    PENDIENTE = 'pendiente', 'Pendiente'
    NOPAGADO = 'no pago', 'No pago'


class EstadoPago(models.TextChoices):
    PENDIENTE = 'PE', 'Pendiente'
    PROCESANDO = 'PR', 'Procesando'
    COMPLETADO = 'CO', 'Completado'
    FALLIDO = 'FA', 'Fallido'
    CANCELADO = 'CA', 'Cancelado'


class EstadoVentaPago(models.TextChoices):
    PENDIENTE_PAGO = 'PP', 'Pendiente de Pago'
    PAGADO = 'PA', 'Pagado'
    PAGO_PARCIAL = 'PC', 'Pago Parcial'
    CANCELADO = 'CA', 'Cancelado'

class PagoNuevo(models.Model):
    id_pago = models.AutoField(primary_key=True)
    venta = models.ForeignKey('Venta', on_delete=models.CASCADE, related_name='pagos')
    cliente = models.ForeignKey('Cliente', on_delete=models.CASCADE)
    metodo_pago = models.CharField(
        max_length=20,
        choices=metodoPago.choices,
        default=metodoPago.EFECTIVO
    )

    monto_total = models.DecimalField(max_digits=10, decimal_places=2)
    monto_pagado = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))

    estado = models.CharField(
        max_length=2,
        choices=EstadoPago.choices,
        default=EstadoPago.PENDIENTE
    )

    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_pago = models.DateField()
    fecha_completado = models.DateTimeField(null=True, blank=True)

    referencia_pago = models.CharField(max_length=100, unique=True, blank=True)
    numero_transaccion = models.CharField(max_length=50, blank=True)
    observaciones = models.TextField(blank=True)

    banco_origen = models.CharField(max_length=100, blank=True)
    numero_cuenta_origen = models.CharField(max_length=20, blank=True)

    confirmacion_pago = models.CharField(
        max_length=20,
        choices=ConfirmacionPago.choices,
        default=ConfirmacionPago.PENDIENTE
    )

    def save(self, *args, **kwargs):

        if not self.referencia_pago:
            self.referencia_pago = f"PAG-{uuid.uuid4().hex[:8].upper()}"

        if self.estado == EstadoPago.COMPLETADO and not self.fecha_completado:
            self.fecha_completado = timezone.now()
            self.monto_pagado = self.monto_total
            self.confirmacion_pago = ConfirmacionPago.PAGADO

        super().save(*args, **kwargs)

        self.actualizar_estado_venta()

    def actualizar_estado_venta(self):
        """Actualiza el estado de pago de la venta asociada"""
        if self.venta:
            pagos_completados = self.venta.pagos.filter(estado=EstadoPago.COMPLETADO)
            total_pagado = sum(pago.monto_pagado for pago in pagos_completados)
            if total_pagado >= self.venta.total:
                self.venta.estado_pago = EstadoVentaPago.PAGADO
            elif total_pagado > 0:
                self.venta.estado_pago = EstadoVentaPago.PAGO_PARCIAL
            else:
                self.venta.estado_pago = EstadoVentaPago.PENDIENTE_PAGO
            self.venta.save()

    @property
    def esta_pendiente(self):
        return self.estado == EstadoPago.PENDIENTE

    @property
    def esta_completado(self):
        return self.estado == EstadoPago.COMPLETADO

    @property
    def puede_ser_cancelado(self):
        return self.estado in [EstadoPago.PENDIENTE, EstadoPago.PROCESANDO]

    def __str__(self):
        return f"Pago #{self.id_pago} - Venta #{self.venta.id_venta} - {self.get_estado_display()}"

class Proveedor(models.Model):
    id_proveedor = models.AutoField(primary_key=True)
    nombre_Empresa = models.CharField(max_length=100)
    Nit = models.CharField(max_length=20, unique=True)
    representante = models.CharField(max_length=100)
    direccion = models.CharField(max_length=255)
    telefono = models.CharField(max_length=20)
    correo = models.CharField(max_length=100)
    ciudad = models.CharField(max_length=100)
    productos_servicios = models.ForeignKey('CategoriaProducto', on_delete=models.CASCADE)

    def __str__(self):
        return self.nombre_Empresa
    

class Compra(models.Model):
    id_compra = models.AutoField(primary_key=True)
    proveedor = models.ForeignKey(Proveedor, on_delete=models.CASCADE)
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    cantidad = models.IntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    fecha_compra = models.DateField()
    administrador = models.ForeignKey(Administrador, on_delete=models.CASCADE)
    
    def __str__(self):
        return self.nombre
class Factura(models.Model):
    id_factura = models.AutoField(primary_key=True)
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    fecha = models.DateField()
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE)
    correo = models.CharField(max_length=100)
    descripcion = models.TextField()
    metodo_pago = models.CharField(
        max_length=20,
        choices=MetodoPago.choices,
        default=MetodoPago.EFECTIVO
    )
    cantidad = models.IntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    total = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"Factura {self.id_factura}"

class Promocion(models.Model):
    id_promocion = models.AutoField(primary_key=True)
    descripcion = models.TextField()
    fecha_inicio = models.DateTimeField(null=True, blank=True)
    fecha_fin = models.DateTimeField(null=True, blank=True)
    descuento = models.DecimalField(max_digits=10, decimal_places=2)
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    requisitos = models.CharField(max_length=100, blank=True, null=True)

    @property
    def activa(self):
        """Devuelve True si la promo está dentro del rango de fechas/horas."""
        if not self.fecha_inicio or not self.fecha_fin:
            return False
        ahora = timezone.now()
        return self.fecha_inicio <= ahora <= self.fecha_fin

    @property
    def estado_promocion(self):
        """Devuelve el estado actual de la promoción: 'inactiva', 'activa' o 'expirada'"""
        if not self.fecha_inicio or not self.fecha_fin:
            return 'sin-fecha'

        ahora = timezone.now()

        if ahora < self.fecha_inicio:
            return 'inactiva'  # Aún no ha iniciado
        elif self.fecha_inicio <= ahora <= self.fecha_fin:
            return 'activa'    # Está activa
        else:
            return 'expirada'  # Ya terminó

    def __str__(self):
        estado = self.estado_promocion
        estado_texto = {
            'inactiva': 'Inactiva',
            'activa': 'Activa',
            'expirada': 'Expirada',
            'sin-fecha': 'Sin fecha'
        }.get(estado, 'Sin fecha')
        return f"{self.descripcion[:50]} ({estado_texto})"

class CategoriaProducto(models.Model):
    id_categoria = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField()
    
    def __str__(self):
        return self.nombre
    
class MarcaCosmetico(models.Model):
    id_marca = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    detalles = models.TextField()

    
    def __str__(self):
        return self.nombre


class Pqr(models.Model):
    id_pqr = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    correo_cliente = models.EmailField()
    calificacion = models.IntegerField(
        choices=[(5, "Excelente"), (4, "Muy bueno"), (3, "Bueno"), (2, "Regular"), (1, "Malo")]
    )
    comentario = models.TextField()

    def __str__(self):
        return f"{self.nombre} - {self.calificacion}"


class Backup(models.Model):
    ESTADO_CHOICES = [
        ('P', 'Pendiente'),
        ('C', 'Completado'),
        ('F', 'Fallido'),
    ]

    TIPO_CHOICES = [
        ('M', 'Manual'),
        ('A', 'Automático'),
    ]

    ORIGEN_CHOICES = [
        ('C', 'Creado'),
        ('S', 'Subido'),
    ]

    id_backup = models.AutoField(primary_key=True)
    nombre_archivo = models.CharField(max_length=255)
    ruta_archivo = models.CharField(max_length=500)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    tamanio = models.BigIntegerField(help_text="Tamaño en bytes")
    estado = models.CharField(max_length=1, choices=ESTADO_CHOICES, default='P')
    tipo = models.CharField(max_length=1, choices=TIPO_CHOICES, default='M')
    origen = models.CharField(max_length=1, choices=ORIGEN_CHOICES, default='C', help_text="Origen del backup: Creado o Subido")
    usuario = models.ForeignKey(Administrador, on_delete=models.SET_NULL, null=True, blank=True)
    descripcion = models.TextField(blank=True, null=True)
    mensaje_error = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Backup'
        verbose_name_plural = 'Backups'

    def __str__(self):
        return f"Backup {self.id_backup} - {self.nombre_archivo} ({self.get_estado_display()})"

    @property
    def tamanio_mb(self):
        """Retorna el tamaño en MB"""
        return round(self.tamanio / (1024 * 1024), 2)

    @property
    def es_antiguo(self):
        """Verifica si el backup tiene más de 30 días"""
        from datetime import timedelta
        return timezone.now() - self.fecha_creacion > timedelta(days=30)


