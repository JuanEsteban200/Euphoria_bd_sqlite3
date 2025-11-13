import uuid

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.utils import timezone
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db.models import Sum, F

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
    
    def __str__(self):
        return self.nombre

class MetodoPago(models.TextChoices):
    EFECTIVO = 'efectivo', 'Efectivo'
    TARJETA = 'tarjeta', 'Tarjeta'
    TRANSFERENCIA = 'transferencia', 'Transferencia'
    NEQUI = 'nequi', 'Nequi'
    DAVIPLATA = 'daviplata', 'Daviplata'

class Producto(models.Model):
    id_producto = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.IntegerField()
    categoria = models.ForeignKey('CategoriaProducto', on_delete=models.CASCADE)
    marca = models.ForeignKey('MarcaCosmetico', on_delete=models.CASCADE)
    imagen = models.ImageField(upload_to='productos/', blank=True, null=True)


    def __str__(self):
        return self.nombre

class Cliente(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="cliente")
    id_cliente = models.AutoField(primary_key=True)
    nombre_completo = models.CharField(max_length=200, blank=True, null=True)  # <--- asegúrate de esto
    Tipo_documento = models.CharField(max_length=3, choices=TIPO_DOCUMENTO_CHOICES)
    numero_documento = models.CharField(max_length=50, unique=True, null=True, blank=True)
    numero_telefono = models.CharField(max_length=20)
    fecha_registro = models.DateField(auto_now_add=True)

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
    producto = models.ForeignKey('Producto', on_delete=models.CASCADE)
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
        ('P', 'Pendiente'),      # Cliente lo creó, esperando asignación
        ('A', 'Asignado'),       # Vendedor asignado
        ('E', 'En proceso'),     # En preparación
        ('L', 'Listo'),          # Listo para entrega
        ('N', 'En tránsito'),    # En camino
        ('C', 'Completado'),     # Entregado
        ('X', 'Cancelado'),      # Cancelado (con motivo)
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
    
    # Campos básicos
    id_pedido = models.AutoField(primary_key=True)
    id_cliente = models.ForeignKey(
        'Cliente', 
        on_delete=models.PROTECT,  # No eliminar si hay pedidos
        related_name='pedidos'
    )
    id_vendedor = models.ForeignKey(
        'Vendedor', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='pedidos_asignados',
        help_text="Vendedor responsable del pedido"
    )
    
    # Fechas
    fecha = models.DateTimeField(
        default=timezone.now,
        help_text="Fecha de creación del pedido"
    )
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    fecha_entrega_estimada = models.DateField(
        help_text="Fecha estimada de entrega"
    )
    fecha_entrega_real = models.DateField(
        null=True, 
        blank=True,
        help_text="Fecha real de entrega (se completa al entregar)"
    )
    
    # Estado y seguimiento
    estado = models.CharField(
        max_length=1, 
        choices=ESTADO_CHOICES, 
        default='P',
        db_index=True
    )
    estado_anterior = models.CharField(
        max_length=1, 
        choices=ESTADO_CHOICES, 
        null=True, 
        blank=True
    )
    motivo_cancelacion = models.TextField(
        blank=True, 
        null=True,
        help_text="Requerido si estado es Cancelado"
    )
    
    # Información de entrega
    direccion_entrega = models.CharField(
        max_length=255,
        help_text="Dirección completa de entrega"
    )
    telefono_contacto = models.CharField(
        max_length=20,
        help_text="Teléfono de contacto para entrega"
    )
    referencia_direccion = models.TextField(
        blank=True,
        null=True,
        help_text="Referencias adicionales para encontrar la dirección"
    )
    
    # Pago
    metodo_pago = models.CharField(
        max_length=2, 
        choices=METODO_PAGO_CHOICES, 
        default='CO'
    )
    total = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=0,
        help_text="Se calcula automáticamente desde los detalles"
    )
    
    # Metadata
    origen = models.CharField(
        max_length=3, 
        choices=ORIGEN_CHOICES, 
        default='WEB'
    )
    observaciones = models.TextField(
        blank=True, 
        null=True,
        help_text="Observaciones del cliente"
    )
    notas_internas = models.TextField(
        blank=True,
        null=True,
        help_text="Notas internas del vendedor/admin (no visible para cliente)"
    )
    
    # Control
    activo = models.BooleanField(
        default=True,
        help_text="False = archivado/eliminado lógicamente"
    )
    requiere_factura = models.BooleanField(
        default=False,
        help_text="Cliente solicita factura"
    )
    
    class Meta:
        ordering = ['-fecha']
        verbose_name = 'Pedido'
        verbose_name_plural = 'Pedidos'
        indexes = [
            models.Index(fields=['estado', 'fecha']),
            models.Index(fields=['id_cliente', 'fecha']),
        ]
    
    def __str__(self):
        return f"Pedido #{self.id_pedido} - {self.id_cliente.nombre_completo} - {self.get_estado_display()}"
    
    def clean(self):
        """Validaciones a nivel de modelo"""
        errors = {}
        
        # Validar fecha de entrega
        if self.fecha_entrega_estimada:
            hoy = timezone.localdate()
            if self.fecha_entrega_estimada < hoy:
                errors['fecha_entrega_estimada'] = "La fecha de entrega no puede ser anterior a hoy"
            
            fecha_pedido = self.fecha.date() if isinstance(self.fecha, timezone.datetime) else self.fecha
            if self.fecha_entrega_estimada < fecha_pedido:
                errors['fecha_entrega_estimada'] = "La fecha de entrega no puede ser anterior a la fecha del pedido"
        
        # Validar cancelación
        if self.estado == 'X' and not self.motivo_cancelacion:
            errors['motivo_cancelacion'] = "Debe especificar el motivo de cancelación"
        
        # Validar teléfono
        if self.telefono_contacto and not self.telefono_contacto.replace('+', '').replace(' ', '').isdigit():
            errors['telefono_contacto'] = "El teléfono debe contener solo números"
        
        if errors:
            raise ValidationError(errors)
    
    def save(self, *args, **kwargs):
        """Override save para auditoría y cálculos automáticos"""
        # Guardar estado anterior para auditoría
        if self.pk:
            old_instance = Pedido.objects.get(pk=self.pk)
            if old_instance.estado != self.estado:
                self.estado_anterior = old_instance.estado
        
        # Marcar fecha real de entrega al completar
        if self.estado == 'C' and not self.fecha_entrega_real:
            self.fecha_entrega_real = timezone.localdate()
        
        # Validar antes de guardar
        self.full_clean()
        
        super().save(*args, **kwargs)
        
        # Recalcular total después de guardar
        self.actualizar_total()
    
    def actualizar_total(self):
        """Calcula el total desde los detalles del pedido"""
        total_calculado = self.detalles.aggregate(
            total=Sum(F('cantidad') * F('precio_unitario'))
        )['total'] or Decimal('0.00')
        
        if self.total != total_calculado:
            Pedido.objects.filter(pk=self.pk).update(total=total_calculado)
            self.total = total_calculado
    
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
            'C': [],                   # Completado (final)
            'X': [],                   # Cancelado (final)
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
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name='detalles_pedido')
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
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    cantidad = models.IntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    fecha_compra = models.DateField()
    administrador = models.ForeignKey(Administrador, on_delete=models.CASCADE)
    
    def __str__(self):
        return self.nombre

class Factura(models.Model):
    id_factura = models.AutoField(primary_key=True)
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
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
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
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
