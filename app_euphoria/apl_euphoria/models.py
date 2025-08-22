from django.db import models
from django.core.validators import MinValueValidator
# Create your models here.
# =========================
# Choices universales
# =========================

TIPO_DOCUMENTO_CHOICES = [
    ('', 'Seleccione un tipo de documento'), 
    ('CC', 'Cédula de ciudadanía'),
    ('CE', 'Cédula de extranjería'),
    ('NIT', 'NIT'),
    ('PA', 'Pasaporte'),
]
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
    nombre_completo = models.CharField(max_length=200, unique=True)
    Tipo_documento = models.CharField( max_length=3, choices= TIPO_DOCUMENTO_CHOICES)
    numero_documento = models.CharField(max_length=20, unique=True)
    correo = models.CharField(max_length=100)
    numero_telefono = models.CharField(max_length=20)
    fecha_registro = models.DateField(auto_now_add=True)

    def __str__(self):
        return self.nombre_completo

class Vendedor(models.Model):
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
    correo = models.CharField(max_length=100)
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
    id_factura = models.ForeignKey(
        'Factura',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    
        related_name='ventas'
    )
    metodo_pago = models.CharField(
        max_length=20,
        choices=MetodoPago.choices,
        null=True,
        blank=True
    )
    total = models.DecimalField(max_digits=10, decimal_places=2)
    fecha = models.DateField()
    cantidad = models.IntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    id_administrador = models.ForeignKey('Administrador', on_delete=models.CASCADE)
    id_pedido = models.ForeignKey('Pedido', on_delete=models.CASCADE)
    id_producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    detalles = models.TextField()

    def __str__(self):
        return f"Venta {self.id_venta}"

    def save(self, *args, **kwargs):
        if self.cantidad and self.precio_unitario:
            self.total = self.cantidad * self.precio_unitario
        super().save(*args, **kwargs)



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

    def __str__(self):
        return f"Pedido #{self.id_pedido} - Cliente: {self.id_cliente} - {self.fecha}"

class DetallePedido(models.Model):
    id_detalle = models.AutoField(primary_key=True)
    id_pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE)
    id_producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    cantidad = models.IntegerField(validators=[MinValueValidator(1)])
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0.01)])
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, editable=False, default=0.00)
    fecha_entrega = models.DateField(blank=True, null=True)

    def save(self, *args, **kwargs):
        self.subtotal = self.cantidad * self.precio_unitario
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Detalle #{self.id_detalle} - Pedido #{self.id_pedido.id_pedido} - {self.id_producto.nombre}"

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
    
    
class Pago(models.Model):
    id_pago = models.AutoField(primary_key=True)
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE)
    metodo_pago = models.CharField(
    max_length=20,
    choices=metodoPago.choices,
    default=metodoPago.EFECTIVO
    )
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    fecha_pago = models.DateField()
    confirmacion_pago = models.CharField(
        max_length=20,
        choices=ConfirmacionPago.choices,
        default=ConfirmacionPago.PAGADO
    )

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
    
