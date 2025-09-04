from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from decimal import Decimal
import uuid

class Administrador(models.Model):
    id_administrador = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    correo = models.CharField(max_length=100)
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
    
    def __str__(self):
        return self.nombre

class Cliente(models.Model):
    id_cliente = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    correo = models.CharField(max_length=100)
    numero_telefono = models.CharField(max_length=20)

    def __str__(self):
        
        return self.nombre

class Vendedor(models.Model):
    id_vendedor = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    telefono = models.CharField(max_length=20)
    correo = models.CharField(max_length=20)
    direccion = models.CharField(max_length=255)

    def __str__(self):
        return self.nombre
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

    def get_total_pedido(self):
        
        return sum(detalle.subtotal for detalle in self.detalles.all())

    def __str__(self):
        return f"Pedido #{self.id_pedido} - Cliente: {self.id_cliente} - {self.fecha}"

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



class Proveedor(models.Model):
    id_proveedor = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    direccion = models.CharField(max_length=255)
    telefono = models.CharField(max_length=20)
    correo = models.CharField(max_length=100)
    
    def __str__(self):
        return self.nombre
    

class Compra(models.Model):
    id_compra = models.AutoField(primary_key=True)
    id_proveedor = models.ForeignKey(Proveedor, on_delete=models.CASCADE)
    id_producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    cantidad = models.IntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    fecha_compra = models.DateField()
    id_administrador = models.ForeignKey(Administrador, on_delete=models.CASCADE)
    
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
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    descuento = models.DecimalField(max_digits=10, decimal_places=2)
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    requisitos = models.CharField(max_length=100)
    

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
    cantidades = models.IntegerField()
    
    def __str__(self):
        return self.nombre


class Pqr(models.Model):
    id_pqr = models.AutoField(primary_key=True)
    id_cliente = models.ForeignKey('Cliente', on_delete=models.CASCADE)
    direccion_cliente = models.CharField(max_length=255)
    telefono_cliente = models.CharField(max_length=20)
    descripcion = models.TextField()
    id_administrador = models.ForeignKey('Administrador', on_delete=models.CASCADE)
    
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
    
