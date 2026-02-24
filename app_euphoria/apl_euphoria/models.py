import uuid

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.utils import timezone
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db.models import Sum, F
from .image_utils import generate_secure_filename, clean_old_image

TIPO_DOCUMENTO_CHOICES = [
    ('', 'Seleccione un tipo de documento'),
    ('CC', 'Cédula de ciudadanía'),
    ('CE', 'Cédula de extranjería'),
    ('NIT', 'NIT'),
    ('PA', 'Pasaporte'),
]


class Administrador(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="administrador", unique=True)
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
    CONTRAENTREGA = 'contraentrega', 'Contra entrega'
    TARJETA = 'tarjeta', 'Tarjeta'
    TRANSFERENCIA = 'transferencia', 'Transferencia'
    NEQUI = 'nequi', 'Nequi'
    DAVIPLATA = 'daviplata', 'Daviplata'
    PSE = 'pse', 'PSE'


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
    imagen = models.ImageField(upload_to=generate_secure_filename, blank=True, null=True)
    imagen_2 = models.ImageField(upload_to=generate_secure_filename, blank=True, null=True)
    imagen_3 = models.ImageField(upload_to=generate_secure_filename, blank=True, null=True)
    estado = models.CharField(max_length=1, choices=ESTADO_CHOICES, default='A')

    def __str__(self):
        return self.nombre

    def save(self, *args, **kwargs):
        """
        Sobrescribir save para limpiar imágenes antiguas cuando se reemplazan
        """
        if self.pk:  # Si el producto ya existe (actualización)
            try:
                old_producto = Producto.objects.get(pk=self.pk)

                # Limpiar imagen antigua si se cambió
                if old_producto.imagen and old_producto.imagen != self.imagen:
                    clean_old_image(old_producto.imagen)

                # Limpiar imagen_2 antigua si se cambió
                if old_producto.imagen_2 and old_producto.imagen_2 != self.imagen_2:
                    clean_old_image(old_producto.imagen_2)

                # Limpiar imagen_3 antigua si se cambió
                if old_producto.imagen_3 and old_producto.imagen_3 != self.imagen_3:
                    clean_old_image(old_producto.imagen_3)

            except Producto.DoesNotExist:
                pass

        super().save(*args, **kwargs)

    def tiene_relaciones(self):
        """Verifica si el producto tiene relaciones con otras tablas"""
        # Usando los nombres correctos de relaciones según los related_name definidos
        return (
            hasattr(self, 'detalles') and self.detalles.exists() or  # Relación con DetalleVenta (related_name='detalles')
            hasattr(self, 'detalles_pedido') and self.detalles_pedido.exists() or  # Relación con DetallePedido (related_name='detalles_pedido')
            hasattr(self, 'compra_set') and self.compra_set.exists() or  # Relación con Compra (usa nombre por defecto)
            hasattr(self, 'promocion_set') and self.promocion_set.exists()  # Relación con Promocion (usa nombre por defecto)
        )

    def ajustar_cantidad(self, nueva_cantidad, tipo_ajuste, motivo, usuario):
        """
        Método seguro para ajustar la cantidad del producto con registro de historial

        Args:
            nueva_cantidad: La cantidad nueva o el cambio (según tipo_ajuste)
            tipo_ajuste: 'establecer', 'incrementar' o 'decrementar'
            motivo: Razón del ajuste
            usuario: Usuario que realiza el ajuste

        Returns:
            AjusteInventario: El registro del ajuste creado

        Raises:
            ValidationError: Si el ajuste no es válido
        """
        cantidad_anterior = self.cantidades

        if tipo_ajuste == 'establecer':
            if nueva_cantidad < 0:
                raise ValidationError("La cantidad no puede ser negativa")
            cantidad_final = nueva_cantidad
        elif tipo_ajuste == 'incrementar':
            if nueva_cantidad <= 0:
                raise ValidationError("El incremento debe ser mayor a 0")
            cantidad_final = cantidad_anterior + nueva_cantidad
        elif tipo_ajuste == 'decrementar':
            if nueva_cantidad <= 0:
                raise ValidationError("El decremento debe ser mayor a 0")
            cantidad_final = cantidad_anterior - nueva_cantidad
            if cantidad_final < 0:
                raise ValidationError(f"No se puede decrementar {nueva_cantidad} unidades. Stock actual: {cantidad_anterior}")
        else:
            raise ValidationError("Tipo de ajuste no válido")

        # Actualizar la cantidad
        self.cantidades = cantidad_final
        self.save()

        # Registrar el ajuste en el historial
        ajuste = AjusteInventario.objects.create(
            producto=self,
            cantidad_anterior=cantidad_anterior,
            cantidad_nueva=cantidad_final,
            diferencia=cantidad_final - cantidad_anterior,
            tipo_ajuste=tipo_ajuste,
            motivo=motivo,
            usuario=usuario
        )

        return ajuste


class Cliente(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="cliente", unique=True)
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
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="vendedor", unique=True)
    ESTADOV_CHOICES = [
        ('A', 'Activo'),
        ('I', 'Inactivo'),
        ('S', 'Suspendido'),  # opcional: útil si luego quieres bloquear sin borrar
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
        return dict(self.ESTADOV_CHOICES).get(self.estado, 'Desconocido')


class Venta(models.Model):
    # Choices para estado de pago (quitado 'PC' - Pago parcial)
    ESTADO_PAGO_CHOICES = [
        ('PE', 'Pendiente'),
        ('PA', 'Pagado'),
        ('CA', 'Cancelado'),
    ]

    id_venta = models.AutoField(primary_key=True)

    id_vendedor = models.ForeignKey(
        'Vendedor',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    id_cliente = models.ForeignKey('Cliente', on_delete=models.CASCADE, null=True, blank=True)
    metodo_pago = models.CharField(max_length=20, choices=MetodoPago.choices, null=True, blank=True)

    # NUEVO CAMPO
    estado_pago = models.CharField(
        max_length=2,
        choices=ESTADO_PAGO_CHOICES,
        default='PE',
        verbose_name='Estado de Pago'
    )

    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    fecha = models.DateField()

    id_pedido = models.ForeignKey('Pedido', on_delete=models.CASCADE, null=True, blank=True)
    id_pedido_web = models.ForeignKey(
        'carrito.PedidoCarrito',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Pedido web origen"
    )

    def __str__(self):
        return f"Venta {self.id_venta}"

    def save(self, *args, **kwargs):
        # Si es pedido web, automáticamente está pagado
        if self.id_pedido_web and not self.estado_pago:
            self.estado_pago = 'PA'
        super().save(*args, **kwargs)

    def calcular_total(self):
        if self.pk:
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

        # Actualizar el total de la venta DESPUÉS de guardar el detalle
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
    ESTADO_ENVIO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('en_transito', 'En tránsito'),
        ('entregado', 'Entregado'),
        ('devuelto', 'Devuelto'),
        ('cancelado', 'Cancelado'),
    ]

    METODO_PAGO_CHOICES = [
        ('EF', 'Efectivo'),
        ('TC', 'Tarjeta de crédito'),
        ('TR', 'Transferencia'),
        ('CO', 'Contra entrega'),
    ]

    ORIGEN_CHOICES = [
        ('WEB', 'Página Web'),
        ('ADM', 'Administración'),
        ('TEL', 'Teléfono'),
        ('WSP', 'WhatsApp'),
    ]
    ESTADO_PAGO_CHOICES = [
    ('pagado', 'Pagado'),
    ('pendiente', 'No Pagado'),
    ('reembolsado', 'Reembolsado'),
]

    estado_pago = models.CharField(
    max_length=20,
    choices=ESTADO_PAGO_CHOICES,
    default='pendiente',
    db_index=True
)

    # Campos básicos
    id_pedido = models.AutoField(primary_key=True)
    id_cliente = models.ForeignKey(
        'Cliente',
        on_delete=models.PROTECT,
        related_name='pedidos'
    )
    id_vendedor = models.ForeignKey(
        'Vendedor',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pedidos_asignados'
    )

    # Fechas
    fecha = models.DateTimeField(default=timezone.now)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    fecha_entrega_estimada = models.DateField()
    fecha_entrega_real = models.DateField(null=True, blank=True)

    # Estado nuevo
    estado_envio = models.CharField(
        max_length=20,
        choices=ESTADO_ENVIO_CHOICES,
        default='pendiente',
        db_index=True
    )
    estado_envio_anterior = models.CharField(
        max_length=20,
        choices=ESTADO_ENVIO_CHOICES,
        null=True,
        blank=True
    )
    motivo_cancelacion = models.TextField(null=True, blank=True)

    # Datos entrega
    direccion_entrega = models.CharField(max_length=255)
    telefono_contacto = models.CharField(max_length=20)
    referencia_direccion = models.TextField(null=True, blank=True)

    # Pago
    metodo_pago = models.CharField(max_length=2, choices=METODO_PAGO_CHOICES, default='CO')
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    # Meta
    origen = models.CharField(max_length=3, choices=ORIGEN_CHOICES, default='WEB')
    observaciones = models.TextField(null=True, blank=True)
    notas_internas = models.TextField(null=True, blank=True)

    # Control
    activo = models.BooleanField(default=True)
    requiere_factura = models.BooleanField(default=False)





    class Meta:
        ordering = ['-fecha']
        verbose_name = 'Pedido'
        verbose_name_plural = 'Pedidos'
        indexes = [
            models.Index(fields=['estado_envio', 'fecha']),
            models.Index(fields=['id_cliente', 'fecha']),
        ]

    def __str__(self):
        return f"Pedido #{self.id_pedido} - {self.id_cliente.nombre_completo} - {self.get_estado_envio_display()}"

    # VALIDACIONES
    def clean(self):
        errors = {}

        if self.estado_envio == 'cancelado' and not self.motivo_cancelacion:
            errors['motivo_cancelacion'] = "Debe especificar el motivo de cancelación"

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if self.pk:
            old = Pedido.objects.get(pk=self.pk)
            if old.estado_envio != self.estado_envio:
                self.estado_envio_anterior = old.estado_envio

        if self.estado_envio == 'entregado' and not self.fecha_entrega_real:
            self.fecha_entrega_real = timezone.localdate()

        self.full_clean()
        super().save(*args, **kwargs)
        self.actualizar_total()

    def actualizar_total(self):
        total_calc = self.detalles.aggregate(
            total=Sum(F('cantidad') * F('precio_unitario'))
        )['total'] or Decimal('0.00')

        if self.total != total_calc:
            Pedido.objects.filter(pk=self.pk).update(total=total_calc)
            self.total = total_calc

    def puede_editarse(self):
        """Determina si el pedido puede editarse"""
        return self.estado in ['P', 'A']

    def puede_cancelarse(self):
        """Determina si el pedido puede cancelarse"""
        return self.estado not in ['C', 'X']

    def asignar_vendedor(self, vendedor):
        """Asigna un vendedor y cambia estado a Asignado"""
        if self.estado == 'P':
            self.id_vendedor = vendedor
            self.estado = 'A'
            self.save()
            return True
        return False

    def cambiar_estado(self, nuevo_estado, usuario=None, motivo=None):
        """
        Cambia el estado del pedido con validaciones

        Args:
            nuevo_estado: Nuevo estado del pedido
            usuario: Usuario que realiza el cambio (para auditoría)
            motivo: Motivo del cambio (requerido para cancelación)
        """
        transiciones_validas = {
            'P': ['A', 'X'],           # Pendiente -> Asignado o Cancelado
            'A': ['E', 'X'],           # Asignado -> En proceso o Cancelado
            'E': ['L', 'X'],           # En proceso -> Listo o Cancelado
            'L': ['N', 'X'],           # Listo -> En tránsito o Cancelado
            'N': ['C', 'X'],           # En tránsito -> Completado o Cancelado
            'C': [],                   # Completado
            'X': [],                   # Cancelado
        }

        if nuevo_estado not in transiciones_validas.get(self.estado, []):
            raise ValidationError(
                f"No se puede cambiar de {self.get_estado_display()} a {dict(self.ESTADO_CHOICES)[nuevo_estado]}"
            )

        if nuevo_estado == 'X' and not motivo:
            raise ValidationError("Debe proporcionar un motivo de cancelación")

        self.estado_anterior = self.estado
        self.estado = nuevo_estado

        if nuevo_estado == 'X':
            self.motivo_cancelacion = motivo

        self.save()

        # Aquí podrías agregar lógica de notificación al cliente
        # self.notificar_cambio_estado()

    def validar_stock_disponible(self):
        """Valida que haya stock suficiente para todos los productos"""
        for detalle in self.detalles.all():
            if detalle.cantidad > detalle.producto.stock:
                raise ValidationError(
                    f"Stock insuficiente para {detalle.producto.nombre}. "
                    f"Disponible: {detalle.producto.stock}, Solicitado: {detalle.cantidad}"
                )

    def reservar_stock(self):
        """Reserva el stock de los productos (al cambiar a 'En proceso')"""
        for detalle in self.detalles.all():
            producto = detalle.producto
            if producto.stock < detalle.cantidad:
                raise ValidationError(f"Stock insuficiente para {producto.nombre}")

            producto.stock -= detalle.cantidad
            producto.save()

    def liberar_stock(self):
        """Libera el stock reservado (si se cancela el pedido)"""
        for detalle in self.detalles.all():
            producto = detalle.producto
            producto.stock += detalle.cantidad
            producto.save()

    @property
    def esta_vencido(self):
        """Verifica si el pedido está vencido (no completado después de fecha estimada)"""
        if self.estado in ['C', 'X']:
            return False
        return timezone.localdate() > self.fecha_entrega_estimada

    @property
    def dias_desde_creacion(self):
        """Días transcurridos desde la creación"""
        return (timezone.now() - self.fecha).days

    @property
    def tiene_vendedor_asignado(self):
        """Verifica si tiene vendedor asignado"""
        return self.id_vendedor is not None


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
        """Actualiza el estado de pago de la venta asociada (sin estado parcial)"""
        if self.venta:
            pagos_completados = self.venta.pagos.filter(estado=EstadoPago.COMPLETADO)
            total_pagado = sum(pago.monto_pagado for pago in pagos_completados)
            try:
                monto_total_venta = self.venta.total or 0
            except Exception:
                monto_total_venta = 0

            # Si total_pagado >= total de la venta => PAGADO, si no => PENDIENTE
            if monto_total_venta and total_pagado >= monto_total_venta:
                self.venta.estado_pago = EstadoVentaPago.PAGADO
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
    proveedor = models.ForeignKey('Proveedor', on_delete=models.CASCADE)
    producto = models.ForeignKey('Producto', on_delete=models.PROTECT)
    cantidad = models.IntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    fecha_compra = models.DateField()
    administrador = models.ForeignKey('Administrador', on_delete=models.CASCADE)

    # ===== CAMPOS ADICIONALES =====
    estado = models.CharField(
        max_length=20,
        choices=ESTADO_CHOICES,
        default='recibida',
        verbose_name="Estado de la Compra"
    )

    metodo_pago = models.CharField(
        max_length=20,
        choices=METODO_PAGO_CHOICES,
        default='efectivo',
        verbose_name="Método de Pago"
    )

    numero_factura = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name="Número de Factura"
    )

    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name="Observaciones"
    )

    @property
    def total(self):
        """Calcula el total de la compra (cantidad × precio unitario)"""
        return self.cantidad * self.precio_unitario

    def __str__(self):
        return f"Compra #{self.id_compra} - {self.producto.nombre} ({self.fecha_compra})"

    class Meta:
        verbose_name = "Compra"
        verbose_name_plural = "Compras"
        ordering = ['-fecha_compra']

    def save(self, *args, **kwargs):
        """
        Al guardar una compra con estado 'recibida',
        actualizar automáticamente el stock del producto
        """
        # Verificar si es una compra nueva o actualización
        is_new = self.pk is None

        if is_new:
            # Nueva compra - guardar primero
            super().save(*args, **kwargs)

            # Si el estado es 'recibida', actualizar stock
            if self.estado == 'recibida':
                self.producto.cantidades += self.cantidad
                self.producto.save()
        else:
            # Compra existente - verificar cambio de estado
            old_compra = Compra.objects.get(pk=self.pk)

            # Si cambió de NO recibida a recibida, sumar al stock
            if old_compra.estado != 'recibida' and self.estado == 'recibida':
                self.producto.cantidades += self.cantidad
                self.producto.save()

            # Si cambió de recibida a NO recibida, restar del stock
            elif old_compra.estado == 'recibida' and self.estado != 'recibida':
                self.producto.cantidades -= old_compra.cantidad
                self.producto.save()

            # Si sigue recibida pero cambió la cantidad
            elif old_compra.estado == 'recibida' and self.estado == 'recibida':
                diferencia = self.cantidad - old_compra.cantidad
                self.producto.cantidades += diferencia
                self.producto.save()

            super().save(*args, **kwargs)


class Factura(models.Model):
    # CAMBIAR LOS ESTADOS PARA QUE COINCIDAN CON LA NUEVA TERMINOLOGÍA
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),  # Antes: 'no_enviada'
        ('completada', 'Completada'),  # Antes: 'enviada'
    ]

    # Relación con venta
    venta = models.OneToOneField(Venta, on_delete=models.CASCADE, related_name='factura')

    # Datos de la factura
    numero_factura = models.CharField(max_length=20, unique=True)
    fecha_emision = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='pendiente')

    # Totales
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    impuesto = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=10, decimal_places=2)

    # Campos del cliente (copiados de la venta)
    nombre_cliente = models.CharField(max_length=200)
    identificacion = models.CharField(max_length=20, blank=True, null=True)
    direccion = models.TextField(blank=True, null=True)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)

    # Campos de la empresa
    nombre_empresa = models.CharField(max_length=200, default='Euphoria')
    nit_empresa = models.CharField(max_length=20, default='123456789-0')
    direccion_empresa = models.TextField(default='Cl. 11 #13-01, Sogamoso-Boyacá')
    telefono_empresa = models.CharField(max_length=20, default='+57 320 4890878')

    # PDF
    archivo_pdf = models.FileField(upload_to='facturas_pdf/', blank=True, null=True)

    class Meta:
        ordering = ['-fecha_emision']
        verbose_name = 'Factura'
        verbose_name_plural = 'Facturas'

    def __str__(self):
        return f"Factura {self.numero_factura} - {self.nombre_cliente}"

    def save(self, *args, **kwargs):
        # Generar número de factura automático
        if not self.numero_factura:
            ultima_factura = Factura.objects.order_by('-id').first()
            if ultima_factura:
                try:
                    ultimo_numero = int(ultima_factura.numero_factura.split('-')[1])
                    nuevo_numero = f"FACT-{str(ultimo_numero + 1).zfill(3)}"
                except:
                    nuevo_numero = "FACT-001"
            else:
                nuevo_numero = "FACT-001"
            self.numero_factura = nuevo_numero

        super().save(*args, **kwargs)
3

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
            return 'activa'  # Está activa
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
    ESTADO_CHOICES = [
        ('A', 'Activo'),
        ('I', 'Inactivo'),
    ]

    id_categoria = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField()
    estado = models.CharField(max_length=1, choices=ESTADO_CHOICES, default='A')

    def __str__(self):
        return self.nombre

    def tiene_productos(self):
        """Verifica si la categoría tiene productos relacionados"""
        return self.producto_set.exists()

    def puede_eliminar(self):
        """Verifica si la categoría puede ser eliminada físicamente"""
        return not self.tiene_productos()

    def activar(self):
        """Activa la categoría"""
        self.estado = 'A'
        self.save()

    def desactivar(self):
        """Desactiva la categoría"""
        self.estado = 'I'
        self.save()

    def toggle_estado(self):
        """Alterna el estado de la categoría"""
        if self.estado == 'A':
            self.desactivar()
        else:
            self.activar()


class MarcaCosmetico(models.Model):
    ESTADO_CHOICES = [
        ('A', 'Activo'),
        ('I', 'Inactivo'),
    ]

    id_marca = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    detalles = models.TextField()
    estado = models.CharField(max_length=1, choices=ESTADO_CHOICES, default='A')

    def __str__(self):
        return self.nombre

    def tiene_productos(self):
        """Verifica si la marca tiene productos relacionados"""
        return self.producto_set.exists()

    def puede_eliminar(self):
        """Verifica si la marca puede ser eliminada físicamente"""
        return not self.tiene_productos()

    def activar(self):
        """Activa la marca"""
        self.estado = 'A'
        self.save()

    def desactivar(self):
        """Desactiva la marca"""
        self.estado = 'I'
        self.save()

    def toggle_estado(self):
        """Alterna el estado de la marca"""
        if self.estado == 'A':
            self.desactivar()
        else:
            self.activar()


class Pqr(models.Model):

    TIPO_SOLICITUD = [
        ('PETICION', 'Petición'),
        ('QUEJA', 'Queja'),
        ('RECLAMO', 'Reclamo'),
        ('SUGERENCIA', 'Sugerencia'),
    ]

    ESTADO = [
        ('PENDIENTE', 'Pendiente'),
        ('EN_PROCESO', 'En proceso'),
        ('RESPONDIDO', 'Respondido'),
    ]
    id_pqr = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    correo_cliente = models.EmailField()

    # 👇 Le ponemos default para que no pida nada en migración
    tipo_solicitud = models.CharField(
        max_length=20,
        choices=TIPO_SOLICITUD,
        default='PETICION'
    )

    comentario = models.TextField()

    estado = models.CharField(
        max_length=20,
        choices=ESTADO,
        default='PENDIENTE'
    )

    fecha_creacion = models.DateTimeField(default=timezone.now)


    def __str__(self):
        return f"{self.nombre} - {self.tipo_solicitud}"


class Respaldo(models.Model):
    ESTADO_CHOICES = [
        ('P', 'Pendiente'),
        ('C', 'Completado'),
        ('F', 'Fallido'),
        ('R', 'Restaurado'),
    ]

    TIPO_CHOICES = [
        ('M', 'Manual'),
        ('A', 'Automático'),
    ]

    ORIGEN_CHOICES = [
        ('C', 'Creado'),
        ('S', 'Subido'),
        ('W', 'Web'),
    ]

    id_respaldo = models.AutoField(primary_key=True)
    nombre_archivo = models.CharField(max_length=255)
    ruta_archivo = models.CharField(max_length=500)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    tamanio = models.BigIntegerField(help_text="Tamaño en bytes")
    estado = models.CharField(max_length=1, choices=ESTADO_CHOICES, default='P')
    tipo = models.CharField(max_length=1, choices=TIPO_CHOICES, default='M')
    origen = models.CharField(max_length=1, choices=ORIGEN_CHOICES, default='C', help_text="Origen del respaldo: Creado o Subido")
    usuario = models.ForeignKey(Administrador, on_delete=models.SET_NULL, null=True, blank=True)
    descripcion = models.TextField(blank=True, null=True)
    mensaje_error = models.TextField(blank=True, null=True)

    # Campos de versionado y validación agregados por migraciones
    version = models.IntegerField(default=1, help_text="Número de versión del respaldo")
    checksum = models.CharField(max_length=64, blank=True, null=True, help_text="SHA256 checksum del archivo")
    checksum_sha256 = models.CharField(max_length=64, blank=True, null=True, help_text="SHA256 checksum completo")
    django_version = models.CharField(max_length=20, blank=True, null=True, help_text="Versión de Django")
    git_commit = models.CharField(max_length=40, blank=True, null=True, help_text="Hash del commit de Git")
    encriptado = models.BooleanField(default=False, help_text="Indica si el respaldo está encriptado")

    # Nuevos campos para encriptación automática
    descargado_encriptado = models.BooleanField(default=True, help_text="Si la descarga está encriptada con hash")
    hash_descarga = models.CharField(max_length=128, blank=True, null=True, help_text="Hash usado para encriptar descargas")
    comprimido = models.BooleanField(default=False, help_text="Indica si el respaldo está comprimido")

    # Campos para validación de subida
    validado = models.BooleanField(default=False, help_text="Indica si el respaldo fue validado")
    fecha_validacion = models.DateTimeField(null=True, blank=True, help_text="Fecha de validación")

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Respaldo'
        verbose_name_plural = 'Respaldos'

    def __str__(self):
        return f"Respaldo {self.id_respaldo} - {self.nombre_archivo} ({self.get_estado_display()})"

    @property
    def tamanio_mb(self):
        """Retorna el tamaño en MB"""
        return round(self.tamanio / (1024 * 1024), 2)

    @property
    def es_antiguo(self):
        """Verifica si el respaldo tiene más de 30 días"""
        from datetime import timedelta
        return timezone.now() - self.fecha_creacion > timedelta(days=30)


class RestauracionPendiente(models.Model):
    """Modelo para gestionar restauraciones que esperan confirmación"""
    ESTADO_CHOICES = [
        ('P', 'Pendiente'),
        ('A', 'Aceptada'),
        ('R', 'Rechazada'),
        ('E', 'Ejecutada'),
        ('F', 'Fallida'),
    ]

    id_restauracion = models.AutoField(primary_key=True)
    respaldo = models.ForeignKey(Respaldo, on_delete=models.CASCADE, related_name='restauraciones')
    respaldo_seguridad = models.ForeignKey(Respaldo, on_delete=models.SET_NULL, null=True, blank=True,
                                        related_name='restauraciones_seguridad',
                                        help_text="Respaldo de seguridad creado antes de restaurar")
    usuario = models.ForeignKey(Administrador, on_delete=models.SET_NULL, null=True, blank=True)
    fecha_solicitud = models.DateTimeField(auto_now_add=True)
    fecha_respuesta = models.DateTimeField(null=True, blank=True)
    estado = models.CharField(max_length=1, choices=ESTADO_CHOICES, default='P')

    # Información de validación
    validacion_integridad = models.BooleanField(default=False)
    validacion_compatibilidad = models.BooleanField(default=False)
    advertencias = models.TextField(blank=True, null=True, help_text="JSON con advertencias")

    # Datos de la restauración
    archivo_temporal = models.CharField(max_length=500, blank=True, null=True,
                                       help_text="Ruta del archivo desencriptado temporal")
    password_usado = models.CharField(max_length=255, blank=True, null=True,
                                     help_text="Hash del password usado (no el password real)")
    forzar = models.BooleanField(default=False, help_text="Forzar restauración ignorando advertencias")

    # Resultado
    mensaje_resultado = models.TextField(blank=True, null=True)
    fecha_ejecucion = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-fecha_solicitud']
        verbose_name = 'Restauración Pendiente'
        verbose_name_plural = 'Restauraciones Pendientes'

    def __str__(self):
        return f"Restauración {self.id_restauracion} - Respaldo {self.respaldo.id_respaldo} ({self.get_estado_display()})"

    @property
    def tiempo_pendiente(self):
        """Retorna el tiempo que lleva pendiente"""
        if self.estado == 'P':
            return timezone.now() - self.fecha_solicitud
        return None

    @property
    def puede_ejecutarse(self):
        """Verifica si la restauración puede ejecutarse"""
        return self.estado == 'A' and self.validacion_integridad




class Estado(models.Model):
    ESTADOS_ENVIO = [
        ('pendiente', 'Pendiente'),
        ('en_transito', 'En tránsito'),
        ('entregado', 'Entregado'),
        ('devuelto', 'Devuelto'),
        ('cancelado', 'Cancelado'),
    ]

    nombre = models.CharField(
        max_length=20,
        choices=ESTADOS_ENVIO,
        unique=True
    )

    descripcion = models.TextField(
        blank=True,
        null=True,
        help_text="Opcional: descripción del estado."
    )

    class Meta:
        verbose_name = "Estado de Envío"
        verbose_name_plural = "Estados de Envío"
        ordering = ["nombre"]

    def __str__(self):
        return self.get_nombre_display()

class Notification(models.Model):
    """Notificación simple para in-app notifications.
    - user = destinatario (null = global)
    - title, message, url: información básica
    - level: info/success/warning/danger
    - read: estado leído
    """
    LEVELS = (
        ('info', 'Info'),
        ('success', 'Success'),
        ('warning', 'Warning'),
        ('danger', 'Danger'),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications', null=True, blank=True)
    title = models.CharField(max_length=200)
    message = models.TextField(blank=True)
    url = models.CharField(max_length=255, blank=True)
    # Aceptar NULL para compatibilidad con DB existentes y permitir longitudes mayores
    icon = models.CharField(max_length=255, blank=True, null=True)
    level = models.CharField(max_length=20, choices=LEVELS, default='info')
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} ({'global' if self.user is None else self.user})"
# ============================================================================
# SEÑAL PARA CREAR FACTURA AUTOMÁTICA
# ============================================================================


class AjusteInventario(models.Model):
        """
        Modelo para registrar todos los ajustes manuales de inventario
        """
        TIPO_AJUSTE_CHOICES = [
            ('establecer', 'Establecer cantidad'),
            ('incrementar', 'Incrementar stock'),
            ('decrementar', 'Decrementar stock'),
        ]

        id_ajuste = models.AutoField(primary_key=True)
        producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name='ajustes_inventario')
        cantidad_anterior = models.IntegerField(help_text="Cantidad antes del ajuste")
        cantidad_nueva = models.IntegerField(help_text="Cantidad después del ajuste")
        diferencia = models.IntegerField(help_text="Diferencia entre cantidad nueva y anterior")
        tipo_ajuste = models.CharField(max_length=20, choices=TIPO_AJUSTE_CHOICES)
        motivo = models.TextField(help_text="Razón del ajuste de inventario")
        usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
        fecha_ajuste = models.DateTimeField(auto_now_add=True)

        class Meta:
            ordering = ['-fecha_ajuste']
            verbose_name = 'Ajuste de Inventario'
            verbose_name_plural = 'Ajustes de Inventario'

        def __str__(self):
            signo = '+' if self.diferencia > 0 else ''
            return f"{self.producto.nombre}: {self.cantidad_anterior} → {self.cantidad_nueva} ({signo}{self.diferencia})"




from django.db.models.signals import post_save
from django.dispatch import receiver
from datetime import datetime

@receiver(post_save, sender=Venta)
def crear_factura_automatica(sender, instance, created, **kwargs):
    """
    Crea automáticamente una factura cuando una venta se marca como Pagada (PA).
    Maneja ausencia de cliente/atributos de forma segura.
    """
    try:
        total = getattr(instance, 'total', None) or Decimal('0.00')
        # Solo crear si la venta está marcada como pagada y no existe factura previa
        if instance.estado_pago == 'PA' and not Factura.objects.filter(venta=instance).exists():
            try:
                subtotal = (Decimal(total) / Decimal('1.19')) if Decimal(total) else Decimal('0.00')
            except Exception:
                subtotal = Decimal('0.00')
            impuesto = (Decimal(total) - subtotal) if Decimal(total) else Decimal('0.00')

            cliente = getattr(instance, 'id_cliente', None)
            nombre_cliente = getattr(cliente, 'nombre_completo', 'Consumidor Final') if cliente else 'Consumidor Final'
            identificacion = getattr(cliente, 'numero_documento', '') or getattr(cliente, 'identificacion', '') if cliente else ''
            direccion = getattr(cliente, 'direccion', '') if cliente else ''
            telefono = getattr(cliente, 'numero_telefono', '') if cliente else ''

            # Obtener email de forma segura (cliente.user.email o cliente.email)
            email = ''
            if cliente:
                user = getattr(cliente, 'user', None)
                if user and getattr(user, 'email', None):
                    email = user.email
                elif getattr(cliente, 'email', None):
                    email = cliente.email

            Factura.objects.create(
                venta=instance,
                estado='completada',  # ← CORRECCIÓN AQUÍ
                subtotal=subtotal,
                impuesto=impuesto,
                total=Decimal(total),
                nombre_cliente=nombre_cliente,
                identificacion=identificacion,
                direccion=direccion,
                telefono=telefono,
                email=email,
                fecha_emision=timezone.now()
            )
    except Exception as e:
        # No detener arranque por errores aquí; loguear para depuración
        print(f"Error al crear factura automática: {e}")

class ReportePersonalizado(models.Model):
    """
    Modelo para guardar configuraciones de reportes personalizados
    que pueden ser reutilizados por los usuarios
    """

    TIPO_MODULO_CHOICES = [
        ('ventas', 'Ventas'),
        ('pedidos', 'Pedidos'),
        ('pagos', 'Pagos'),
        ('productos', 'Productos'),
        ('compras', 'Compras'),
        ('facturas', 'Facturas'),
    ]

    # Información básica
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reportes')
    nombre = models.CharField(max_length=150, verbose_name="Nombre del Reporte")
    modulo = models.CharField(
        max_length=20,
        choices=TIPO_MODULO_CHOICES,
        verbose_name="Módulo"
    )

    # Filtros guardados como JSON
    filtros = models.JSONField(
        default=dict,
        verbose_name="Filtros Aplicados",
        help_text="Filtros personalizados en formato JSON"
    )
    # Ejemplo: {"tipo_venta": "presencial", "estado": "PA", "fecha_inicio": "2024-12-01"}

    # Columnas seleccionadas como JSON
    columnas = models.JSONField(
        default=dict,
        verbose_name="Columnas Incluidas",
        help_text="Columnas y datos relacionados a incluir"
    )
    # Ejemplo: {"principales": ["id", "fecha", "total"], "productos": true, "cliente": ["nombre", "email"]}

    # Metadatos
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    ultima_ejecucion = models.DateTimeField(null=True, blank=True)

    # Estado
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Reporte Personalizado"
        verbose_name_plural = "Reportes Personalizados"
        ordering = ['-fecha_creacion']
        unique_together = ['usuario', 'nombre', 'modulo']

    def __str__(self):
        return f"{self.nombre} ({self.get_modulo_display()})"

    def marcar_ejecutado(self):
        """Actualiza la fecha de última ejecución"""
        self.ultima_ejecucion = timezone.now()
        self.save(update_fields=['ultima_ejecucion'])

class ReportePersonalizado(models.Model):
    """
    Modelo para guardar configuraciones de reportes personalizados
    que pueden ser reutilizados por los usuarios
    """

    TIPO_MODULO_CHOICES = [
        ('ventas', 'Ventas'),
        ('pedidos', 'Pedidos'),
        ('pagos', 'Pagos'),
        ('productos', 'Productos'),
        ('compras', 'Compras'),
        ('facturas', 'Facturas'),
    ]

    # Información básica
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reportes')
    nombre = models.CharField(max_length=150, verbose_name="Nombre del Reporte")
    modulo = models.CharField(
        max_length=20,
        choices=TIPO_MODULO_CHOICES,
        verbose_name="Módulo"
    )

    # Filtros guardados como JSON
    filtros = models.JSONField(
        default=dict,
        verbose_name="Filtros Aplicados",
        help_text="Filtros personalizados en formato JSON"
    )
    # Ejemplo: {"tipo_venta": "presencial", "estado": "PA", "fecha_inicio": "2024-12-01"}

    # Columnas seleccionadas como JSON
    columnas = models.JSONField(
        default=dict,
        verbose_name="Columnas Incluidas",
        help_text="Columnas y datos relacionados a incluir"
    )
    # Ejemplo: {"principales": ["id", "fecha", "total"], "productos": true, "cliente": ["nombre", "email"]}

    # Metadatos
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    ultima_ejecucion = models.DateTimeField(null=True, blank=True)

    # Estado
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Reporte Personalizado"
        verbose_name_plural = "reportes Personalizados"
        ordering = ['-fecha_creacion']
        unique_together = ['usuario', 'nombre', 'modulo']

    def __str__(self):
        return f"{self.nombre} ({self.get_modulo_display()})"

    def marcar_ejecutado(self):
        """Actualiza la fecha de última ejecución"""
        self.ultima_ejecucion = timezone.now()
        self.save(update_fields=['ultima_ejecucion'])