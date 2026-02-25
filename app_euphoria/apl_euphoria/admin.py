from django.contrib import admin
from .models import *

# Register your models here.

(admin.site.register(Producto))
(admin.site.register(MarcaCosmetico))
(admin.site.register(CategoriaProducto))
(admin.site.register(Cliente))
(admin.site.register(Venta))
(admin.site.register(DetalleVenta))
(admin.site.register(Pedido))
(admin.site.register(DetallePedido))
(admin.site.register(Proveedor))
(admin.site.register(Compra))
(admin.site.register(Factura))
(admin.site.register(Vendedor))
(admin.site.register(Administrador))
(admin.site.register(Promocion))
(admin.site.register(Pqr))
(admin.site.register(Respaldo))
(admin.site.register(AjusteInventario))


