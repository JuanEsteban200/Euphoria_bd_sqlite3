"""
forms.py - Archivo de compatibilidad / re-exportacion.
Los formularios han sido separados en sus modulos correspondientes dentro de Views/.
Este archivo re-exporta todo para mantener compatibilidad con importaciones existentes.
"""
# Vendedores
from apl_euphoria.Views.vendedor.forms import VendedorForm
# Administrador
from apl_euphoria.Views.administrador.forms import AdministradorForm
# Cliente
from apl_euphoria.Views.cliente.forms import ClienteForm, ClienteExtraForm
# Categoria Producto
from apl_euphoria.Views.categoria_producto.forms import CategoriaProductoForm
# Marca Producto
from apl_euphoria.Views.marca_producto.forms import MarcaCosmeticoForm
# Productos
from apl_euphoria.Views.productos.forms import (
    ProductoForm,
    ProductoVendedorForm,
    AjusteInventarioForm,
)
# Promociones
from apl_euphoria.Views.promociones.forms import PromocionForm
# Pedidos
from apl_euphoria.Views.pedidos.forms import (
    PedidoForm,
    PedidoAdminForm,
)
# Detalles Pedidos
from apl_euphoria.Views.detalles_pedidos.forms import DetallePedidoForm, DetallePedidoFormSet
# Ventas
from apl_euphoria.Views.ventas.forms import (
    VentaForm,
    DetalleVentaForm,
    DetalleVentaFormSet,
)
# Facturas
from apl_euphoria.Views.facturas.forms import FacturaForm
# Pagos
from apl_euphoria.Views.pagos.forms import (
    PagoForm,
    PagoRapidoForm,
    ActualizarEstadoPagoForm,
)
# Proveedores
from apl_euphoria.Views.proveedores.forms import ProveedorForm
# PQR
from apl_euphoria.Views.pqr.forms import PqrForm
# Compras
from apl_euphoria.Views.compras.forms import CompraForm
# Usuarios
from apl_euphoria.Views.usuarios.forms import UserAdminForm
# Respaldos
from apl_euphoria.Views.respaldos.forms import SubirRespaldoForm, RestaurarRespaldoForm
__all__ = [
    'VendedorForm', 'AdministradorForm', 'ClienteForm', 'ClienteExtraForm',
    'CategoriaProductoForm', 'MarcaCosmeticoForm',
    'ProductoForm', 'ProductoVendedorForm', 'AjusteInventarioForm',
    'PromocionForm', 'PedidoForm', 'PedidoAdminForm',
    'DetallePedidoForm', 'DetallePedidoFormSet',
    'VentaForm', 'DetalleVentaForm', 'DetalleVentaFormSet',
    'FacturaForm', 'PagoForm', 'PagoRapidoForm', 'ActualizarEstadoPagoForm',
    'ProveedorForm', 'PqrForm', 'CompraForm',
    'UserAdminForm', 'SubirRespaldoForm', 'RestaurarRespaldoForm',
]