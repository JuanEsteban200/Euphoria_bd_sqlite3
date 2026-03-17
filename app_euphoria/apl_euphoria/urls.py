from django.urls import path
from django.contrib.auth.decorators import login_required
from apl_euphoria.Views.cliente.views import ClienteListView, ClienteCreateView, ClienteUpdateView, ClienteDeleteView
from apl_euphoria.Views.productos.views import ProductoListView, ProductoCreateView, ProductoUpdateView, \
    ProductoDeleteView, pagina_ventas, pagina_nosotros, producto_detalle_json, producto_cambiar_estado, ubicacion, \
    ajustar_inventario, historial_ajustes_inventario, ajustar_inventario_rapido, producto_detalle_page, \
    secure_image_view
from apl_euphoria.Views.pedidos.views import (PedidoListView, PedidoCarritoUpdateView, PedidoCarritoDeleteView,
                                              PedidoDetailView, PedidoJSONView, PedidoToggleActivoView)
from apl_euphoria.Views.detalles_pedidos.views import Detalle_PedidoListView, Detalle_PedidoCreateView, \
    Detalle_PedidoUpdateView, Detalle_PedidoDeleteView
from apl_euphoria.Views.pagos.views import PagoListView, PagoCreateView, PagoUpdateView, PagoDeleteView, \
    confirmar_pago_ajax, detalle_pago, lista_pagos, ClienteAutocomplete
from apl_euphoria.Views.proveedores.views import ProveedorListView, ProveedorCreateView, ProveedorUpdateView, \
    ProveedorDeleteView
from apl_euphoria.Views.compras.views import CompraListView, CompraCreateView, CompraUpdateView, CompraDeleteView, \
    ProveedorAutocomplete, AdministradorAutocomplete, ProductoAutocomplete, productos_por_proveedor
from apl_euphoria.Views.facturas.views import FacturaListView, descargar_factura_pdf, reenviar_factura_email
from apl_euphoria.Views.promociones.views import PromocionListView, PromocionCreateView, PromocionUpdateView, \
    PromocionDeleteView
from apl_euphoria.Views.categoria_producto.views import CategoriaProductoListView, CategoriaProductoCreateView, \
    CategoriaProductoUpdateView, CategoriaProductoDeleteView, toggle_categoria_estado
from apl_euphoria.Views.productos.views import MarcaAutocomplete, CategoriaAutocomplete
from apl_euphoria.Views.marca_producto.views import MarcaCosmeticoListView, MarcaCosmeticoCreateView, \
    MarcaCosmeticoUpdateView, MarcaCosmeticoDeleteView, toggle_marca_estado
from apl_euphoria.Views.pqr.views import PqrListView, PqrCreateView, PqrUpdateView, PqrDeleteView, EnviarPqrView
from apl_euphoria.Views.administrador.views import AdministradorListView, AdministradorCreateView, \
    AdministradorUpdateView, AdministradorDeleteView
from apl_euphoria.Views.vendedor.views import VendedorListView, VendedorCreateView, VendedorUpdateView, \
    VendedorDeleteView
from apl_euphoria.Views.ventas.views import VentaListView, VentaCreateView, VentaUpdateView, VentaDeleteView, \
    pedido_json
from apl_euphoria.Views.pedidos.views import VendedorAutocomplete
from apl_euphoria.Views.pedidos.views import EstadoAutocomplete, MetodoPagoAutocomplete
from apl_euphoria.Views.usuarios.views import (
    UserListView, UserUpdateView, toggle_user_active, reset_user_password, user_delete
)

from apl_euphoria import views, views_export
from apl_euphoria.views import (
    dashboard,
    generar_factura_pdf,
    generar_factura_pedido_pdf,
    generar_factura_pedido_web_pdf,
)
from apl_euphoria.Views.facturas import views as facturas_views
from apl_euphoria.Views.facturas.views import (
    FacturaListView,
    descargar_factura_pdf,
    reenviar_factura_email,
)

# Views por módulo
from apl_euphoria.Views.cliente.views import (
    ClienteListView,
    ClienteCreateView,
    ClienteUpdateView,
    ClienteDeleteView,
)
from apl_euphoria.Views.productos.views import (
    ProductoListView,
    ProductoCreateView,
    ProductoUpdateView,
    ProductoDeleteView,
    pagina_ventas,
    pagina_nosotros,
    producto_detalle_json,
    producto_cambiar_estado,
    ubicacion,
    ajustar_inventario,
    historial_ajustes_inventario,
    ajustar_inventario_rapido,
    producto_detalle_page,
    secure_image_view,
    MarcaAutocomplete,
    CategoriaAutocomplete,
)
from apl_euphoria.Views.pedidos.views import (
    PedidoListView,
    PedidoCarritoUpdateView,
    PedidoCarritoDeleteView,
    PedidoDetailView,
    PedidoJSONView,
    PedidoToggleActivoView,
    VendedorAutocomplete,
    EstadoAutocomplete,
    MetodoPagoAutocomplete,
    verificar_stock_pedido,
    eliminar_productos_sin_stock
)
from apl_euphoria.Views.detalles_pedidos.views import (
    Detalle_PedidoListView,
    Detalle_PedidoCreateView,
    Detalle_PedidoUpdateView,
    Detalle_PedidoDeleteView,
)
from apl_euphoria.Views.pagos.views import (
    PagoListView,
    PagoCreateView,
    PagoUpdateView,
    PagoDeleteView,
    confirmar_pago_ajax,
    detalle_pago,
    lista_pagos,
    ClienteAutocomplete,
)
from apl_euphoria.Views.proveedores.views import (
    ProveedorListView,
    ProveedorCreateView,
    ProveedorUpdateView,
    ProveedorDeleteView,
)
from apl_euphoria.Views.compras.views import (
    CompraListView,
    CompraCreateView,
    CompraUpdateView,
    CompraDeleteView,
    ProveedorAutocomplete,
    AdministradorAutocomplete,
    ProductoAutocomplete,
    productos_por_proveedor,
)
from apl_euphoria.Views.promociones.views import (
    PromocionListView,
    PromocionCreateView,
    PromocionUpdateView,
    PromocionDeleteView,
)
from apl_euphoria.Views.categoria_producto.views import (
    CategoriaProductoListView,
    CategoriaProductoCreateView,
    CategoriaProductoUpdateView,
    CategoriaProductoDeleteView,
)
from apl_euphoria.Views.marca_producto.views import (
    MarcaCosmeticoListView,
    MarcaCosmeticoCreateView,
    MarcaCosmeticoUpdateView,
    MarcaCosmeticoDeleteView,
)
from apl_euphoria.Views.pqr.views import (
    PqrListView,
    PqrCreateView,
    PqrUpdateView,
    PqrDeleteView,
    EnviarPqrView,
)
from apl_euphoria.Views.administrador.views import (
    AdministradorListView,
    AdministradorCreateView,
    AdministradorUpdateView,
    AdministradorDeleteView,
)
from apl_euphoria.Views.vendedor.views import (
    VendedorListView,
    VendedorCreateView,
    VendedorUpdateView,
    VendedorDeleteView,
)
from apl_euphoria.Views.ventas.views import (
    VentaListView,
    VentaCreateView,
    VentaUpdateView,
    VentaDeleteView,
    pedido_json,
)
from apl_euphoria.Views.marca_producto.views import \
    MarcaCosmeticoListView as _MarcaCosmeticoListView  # placeholder to avoid unused import lint

from apl_euphoria.Views.respaldos.views import (
    RespaldoListView,
    crear_respaldo,
    descargar_respaldo,
    eliminar_respaldo,
    eliminar_respaldos_masivo,
    restaurar_respaldo,
    limpiar_respaldos_manual,
    subir_respaldo,
    historial_restauraciones,
    eliminar_respaldos_masivo,
)
from apl_euphoria.Views.usuarios.views import (
    UserListView,
    UserUpdateView,
    toggle_user_active,
    reset_user_password,
    user_delete,
    usuarios_datatable_json,
)
from apl_euphoria.Views.reportes.views import (respaldo_index, respaldo_ventas, respaldo_pedidos, respaldo_pagos,
                                               respaldo_productos, respaldo_compras, respaldo_facturas, )

app_name = 'apl_euphoria'

urlpatterns = [
    # Dashboard
    path('dashboard/', dashboard, name='dashboard'),

    # Generar Factura PDF
    path('ventas/<int:venta_id>/factura-pdf/', generar_factura_pdf, name='generar_factura_pdf'),

    # Exportaciones
    path('exportar/productos/excel/', views_export.exportar_productos_excel, name='exportar_productos_excel'),
    path('exportar/productos/pdf/', views_export.exportar_productos_pdf, name='exportar_productos_pdf'),
    path('exportar/CategoriaProducto/excel/', views_export.exportar_CategoriaProducto_excel,
         name='exportar_CategoriaProducto_excel'),
    path('exportar/MarcaCosmetico/excel/', views_export.exportar_MarcaCosmetico_excel,
         name='exportar_MarcaCosmetico_excel'),
    path('exportar/promocion/excel/', views_export.exportar_promocion_excel, name='exportar_promocion_excel'),
    path('exportar/compra/excel/', views_export.exportar_compra_excel, name='exportar_compra_excel'),
    path('exportar/proveedor/excel/', views_export.exportar_proveedor_excel, name='exportar_proveedor_excel'),
    path('exportar/cliente/excel/', views_export.exportar_cliente_excel, name='exportar_cliente_excel'),
    path('exportar/administrador/excel/', views_export.exportar_administrador_excel,
         name='exportar_administrador_excel'),
    path('exportar/vendedor/excel/', views_export.exportar_vendedor_excel, name='exportar_vendedor_excel'),
    path('exportar/usuarios/excel/', views_export.exportar_usuarios_excel, name='exportar_usuarios_excel'),
    path('exportar/ventas/excel/', login_required(views_export.exportar_ventas_excel), name='exportar_ventas_excel'),
    path('exportar/pedidos/excel/', views_export.exportar_pedidos_excel, name='exportar_pedidos_excel'),
    path('exportar/pagos/excel/', views_export.exportar_pagos_excel, name='exportar_pagos_excel'),
    path('exportar/facturas/excel/', views_export.exportar_facturas_excel, name='exportar_facturas_excel'),

    path('exportar/CategoriaProducto/pdf/', views_export.exportar_categorias_pdf, name='exportar_categorias_pdf'),
    path('exportar/MarcaCosmetico/pdf/', views_export.exportar_marcas_pdf, name='exportar_marcas_pdf'),
    path('exportar/promocion/pdf/', views_export.exportar_promociones_pdf, name='exportar_promociones_pdf'),
    path('exportar/compra/pdf/', views_export.exportar_compras_pdf, name='exportar_compras_pdf'),
    path('exportar/proveedor/pdf/', views_export.exportar_proveedores_pdf, name='exportar_proveedores_pdf'),
    path('exportar/cliente/pdf/', views_export.exportar_clientes_pdf, name='exportar_clientes_pdf'),
    path('exportar/administrador/pdf/', views_export.exportar_administradores_pdf, name='exportar_administradores_pdf'),
    path('exportar/vendedor/pdf/', views_export.exportar_vendedores_pdf, name='exportar_vendedores_pdf'),
    path('exportar/usuarios/pdf/', views_export.exportar_usuarios_pdf, name='exportar_usuarios_pdf'),
    path('exportar/ventas/pdf/', login_required(views_export.exportar_ventas_pdf), name='exportar_ventas_pdf'),
    path('exportar/pedidos/pdf/', views_export.exportar_pedidos_pdf, name='exportar_pedidos_pdf'),
    path('exportar/pagos/pdf/', views_export.exportar_pagos_pdf, name='exportar_pagos_pdf'),
    path('exportar/facturas/pdf/', views_export.exportar_facturas_pdf, name='exportar_facturas_pdf'),

    # Administradores
    path('administradores/', AdministradorListView.as_view(), name='lista_administrador'),
    path('administradores/crear/', AdministradorCreateView.as_view(), name='administrador_crear'),
    path('administradores/<int:pk>/editar/', AdministradorUpdateView.as_view(), name='administrador_editar'),
    path('administradores/<int:pk>/eliminar/', AdministradorDeleteView.as_view(), name='administrador_eliminar'),

    # Vendedores
    path('vendedores/', VendedorListView.as_view(), name='vendedor_lista'),
    path('vendedores/crear/', VendedorCreateView.as_view(), name='vendedor_crear'),
    path('vendedores/<int:pk>/editar/', VendedorUpdateView.as_view(), name='vendedor_editar'),
    path('vendedores/<int:pk>/eliminar/', VendedorDeleteView.as_view(), name='vendedor_eliminar'),

    # Ventas
    path('ventas/', VentaListView.as_view(), name='venta_lista'),
    path('ventas/crear/', VentaCreateView.as_view(), name='venta_crear'),
    path('ventas/<int:id_venta>/editar/', VentaUpdateView.as_view(), name='venta_editar'),
    path('ventas/<int:id_venta>/eliminar/', VentaDeleteView.as_view(), name='venta_eliminar'),

    # Clientes
    path('clientes/', ClienteListView.as_view(), name='cliente_lista'),
    path('clientes/crear/', ClienteCreateView.as_view(), name='cliente_crear'),
    path('clientes/<int:pk>/editar/', ClienteUpdateView.as_view(), name='cliente_actualizar'),
    path('clientes/<int:pk>/eliminar/', ClienteDeleteView.as_view(), name='cliente_eliminar'),

    # Productos
    path('productos/', ProductoListView.as_view(), name='producto_lista'),
    path('productos/crear/', ProductoCreateView.as_view(), name='producto_crear'),
    path('productos/<int:pk>/editar/', ProductoUpdateView.as_view(), name='producto_editar'),
    path('productos/<int:pk>/eliminar/', ProductoDeleteView.as_view(), name='producto_eliminar'),
    path('productos/<int:pk>/cambiar-estado/', producto_cambiar_estado, name='producto_cambiar_estado'),
    path('productos/<int:pk>/ajustar-inventario/', ajustar_inventario, name='producto_ajustar_inventario'),
    path('productos/<int:pk>/historial-inventario/', historial_ajustes_inventario,
         name='producto_historial_inventario'),
    path('productos/<int:pk>/ajustar-rapido/', ajustar_inventario_rapido, name='producto_ajustar_rapido'),
    path('categoria-autocomplete/', CategoriaAutocomplete.as_view(), name='categoria-autocomplete'),
    path('marca-autocomplete/', MarcaAutocomplete.as_view(), name='marca-autocomplete'),

    # Pedidos
    path('pedidos/', PedidoListView.as_view(), name='pedido_lista'),
    path('pedidos/<int:pk>/detalle/', PedidoDetailView.as_view(), name='pedido_detalle'),
    path('pedidos/<int:pk>/editar/', PedidoCarritoUpdateView.as_view(), name='pedido_editar'),
    path('pedidos/<int:pk>/eliminar/', PedidoCarritoDeleteView.as_view(), name='pedido_eliminar'),
    path('autocomplete/cliente/', ClienteAutocomplete.as_view(), name='cliente-autocomplete'),
    path('autocomplete/estado/', EstadoAutocomplete.as_view(), name='estado-autocomplete'),
    path('autocomplete/metodo-pago/', MetodoPagoAutocomplete.as_view(), name='metodo-pago-autocomplete'),
    path('autocomplete/vendedor/', VendedorAutocomplete.as_view(), name='vendedor-autocomplete'),
    path('pedido/<int:pk>/toggle-activo/', PedidoToggleActivoView.as_view(), name='pedido_toggle_activo'),
    path('factura-pedido/<int:pedido_id>/', generar_factura_pedido_pdf, name='factura_pedido_pdf'),
    path('factura-pedido-web/<int:venta_id>/', generar_factura_pedido_web_pdf, name='generar_factura_pedido_web_pdf'),
    path('pedido/<int:pedido_id>/json/', pedido_json, name='pedido_json'),
    path('pedidos/<int:pk>/verificar-stock/', verificar_stock_pedido, name='verificar_stock_pedido'),
    path('pedidos/<int:pk>/eliminar-sin-stock/', eliminar_productos_sin_stock, name='eliminar_productos_sin_stock'),

    # Detalle Pedido
    path('detalles-pedido/', Detalle_PedidoListView.as_view(), name='detalle_pedido_lista'),
    path('detalles-pedido/crear/', Detalle_PedidoCreateView.as_view(), name='detalle_pedido_crear'),
    path('detalles-pedido/<int:pk>/editar/', Detalle_PedidoUpdateView.as_view(), name='detalle_pedido_editar'),
    path('detalles-pedido/<int:pk>/eliminar/', Detalle_PedidoDeleteView.as_view(), name='detalle_pedido_eliminar'),

    # Pagos
    path('pagos/', PagoListView.as_view(), name='pago_lista'),
    path('pagos/crear/', PagoCreateView.as_view(), name='pago_crear'),
    path('pagos/crear/<int:venta_id>/', PagoCreateView.as_view(), name='pago_procesar'),
    path('pagos/<int:pk>/editar/', PagoUpdateView.as_view(), name='pago_editar'),
    path('pagos/<int:pk>/eliminar/', PagoDeleteView.as_view(), name='pago_eliminar'),
    path('pagos/confirmar-ajax/', confirmar_pago_ajax, name='confirmar_pago_ajax'),
    path('pagos/<int:pago_id>/detalle/', detalle_pago, name='pago_detalle'),
    path('pagos/historial/<int:venta_id>/', lista_pagos, name='pago_historial'),

    # Proveedores
    path('proveedores/', ProveedorListView.as_view(), name='proveedor_lista'),
    path('proveedores/crear/', ProveedorCreateView.as_view(), name='proveedor_crear'),
    path('proveedores/<int:pk>/editar/', ProveedorUpdateView.as_view(), name='proveedor_editar'),
    path('proveedores/<int:pk>/eliminar/', ProveedorDeleteView.as_view(), name='proveedor_eliminar'),

    # Compras
    path('compras/', CompraListView.as_view(), name='compra_lista'),
    path('compras/crear/', CompraCreateView.as_view(), name='compra_crear'),
    path('compras/editar/<int:pk>/', CompraUpdateView.as_view(), name='compra_editar'),
    path('compras/eliminar/<int:pk>/', CompraDeleteView.as_view(), name='compra_eliminar'),
    path('compras/productos-por-proveedor/', productos_por_proveedor, name='compras_productos_por_proveedor'),
    # ✅ NUEVO
    path('producto-autocomplete/', ProductoAutocomplete.as_view(), name='producto-autocomplete'),
    path('proveedor-autocomplete/', ProveedorAutocomplete.as_view(), name='proveedor-autocomplete'),
    path('administrador-autocomplete/', AdministradorAutocomplete.as_view(), name='administrador-autocomplete'),

    # Facturas
    path('facturas/', FacturaListView.as_view(), name='factura_lista'),
    path('facturas/<int:id_factura>/descargar/', descargar_factura_pdf, name='descargar_factura_pdf'),
    path('facturas/<int:id_factura>/reenviar/', reenviar_factura_email, name='reenviar_factura_email'),

    # Autocomplete extra
    path('producto-autocomplete/', ProductoAutocomplete.as_view(), name='producto-autocomplete'),

    # Promociones
    path('promociones/', PromocionListView.as_view(), name='promocion_lista'),
    path('promociones/crear/', PromocionCreateView.as_view(), name='promocion_crear'),
    path('promociones/<int:pk>/editar/', PromocionUpdateView.as_view(), name='promocion_editar'),
    path('promociones/<int:pk>/eliminar/', PromocionDeleteView.as_view(), name='promocion_eliminar'),

    # Categorias
    path('categorias/', CategoriaProductoListView.as_view(), name='categoria_lista'),
    path('categorias/crear/', CategoriaProductoCreateView.as_view(), name='categoria_crear'),
    path('categorias/<int:pk>/editar/', CategoriaProductoUpdateView.as_view(), name='categoria_editar'),
    path('categorias/<int:pk>/eliminar/', CategoriaProductoDeleteView.as_view(), name='categoria_eliminar'),
    path('categorias/<int:pk>/toggle-estado/', toggle_categoria_estado, name='categoria_toggle_estado'),

    # Marcas
    path('marcas/', MarcaCosmeticoListView.as_view(), name='marca_lista'),
    path('marcas/crear/', MarcaCosmeticoCreateView.as_view(), name='marca_crear'),
    path('marcas/<int:pk>/editar/', MarcaCosmeticoUpdateView.as_view(), name='marca_editar'),
    path('marcas/<int:pk>/eliminar/', MarcaCosmeticoDeleteView.as_view(), name='marca_eliminar'),
    path('marcas/<int:pk>/toggle-estado/', toggle_marca_estado, name='marca_toggle_estado'),

    # PQR
    path('pqrs/', PqrListView.as_view(), name='pqr_lista'),
    path('pqrs/crear/', PqrCreateView.as_view(), name='pqr_crear'),
    path('pqrs/<int:pk>/editar/', PqrUpdateView.as_view(), name='pqr_editar'),
    path('pqrs/<int:pk>/eliminar/', PqrDeleteView.as_view(), name='pqr_eliminar'),

    # Autocomplete
    path('cliente-autocomplete/', ClienteAutocomplete.as_view(), name='cliente-autocomplete'),
    path('administrador-autocomplete/', AdministradorAutocomplete.as_view(), name='administrador-autocomplete'),

    # Endpoints para password reset helper
    path('accounts/save-reset-email/', views.save_password_reset_email, name='save_reset_email'),
    path('accounts/check-reset-email/', views.check_reset_email, name='check_reset_email'),
    path('accounts/clear-reset-email/', views.clear_password_reset_email, name='clear_reset_email'),

    # Public pages
    path('productos_pag/', views.productos, name='productos-pagina'),
    path('producto/<int:producto_id>/', views.obtener_producto_detalle, name='producto-detalle'),
    #path('comentarios_pag/', views.comentario_view, name='comentarios'),
    path('enviar-pqr/', EnviarPqrView.as_view(), name='enviar_pqr'),
    path('ubicacion/', ubicacion, name='ubicacion'),

    # User Management
    path('usuarios/', UserListView.as_view(), name='usuarios_lista'),
    path('usuarios/datatable-json/', usuarios_datatable_json, name='usuarios_datatable_json'),
    path('usuarios/<int:pk>/editar/', UserUpdateView.as_view(), name='usuario_editar'),
    path('usuarios/<int:pk>/toggle-active/', toggle_user_active, name='usuario_toggle_active'),
    path('usuarios/<int:pk>/reset-password/', reset_user_password, name='usuario_reset_password'),
    path('usuarios/<int:pk>/eliminar/', user_delete, name='usuario_eliminar'),

    # Notifications (used by header)
    path('notifications/list/', views.notifications_list, name='notifications_list'),
    path('notifications/mark-read/', views.notifications_mark_read, name='notifications_mark_read'),
    path('notifications/mark-one/<int:pk>/', views.notifications_mark_one_read, name='notifications_mark_one_read'),
    path('notifications/delete/<int:pk>/', views.notifications_delete, name='notifications_delete'),
    path('notifications/delete-read/', views.notifications_delete_read, name='notifications_delete_read'),
    path('notifications/modal/', views.notifications_modal, name='notifications_modal'),
    # Respaldos
    path('respaldos/', RespaldoListView.as_view(), name='respaldo_lista'),
    path('respaldos/crear/', crear_respaldo, name='respaldo_crear'),
    path('respaldos/subir/', subir_respaldo, name='respaldo_subir'),
    path('respaldos/<int:respaldo_id>/descargar/', descargar_respaldo, name='respaldo_descargar'),
    path('respaldos/<int:respaldo_id>/eliminar/', eliminar_respaldo, name='respaldo_eliminar'),
    path('respaldos/eliminar-masivo/', eliminar_respaldos_masivo, name='respaldo_eliminar_masivo'),
    path('respaldos/<int:respaldo_id>/restaurar/', restaurar_respaldo, name='respaldo_restaurar'),
    path('respaldos/limpiar/', limpiar_respaldos_manual, name='respaldo_limpiar'),
    path('respaldos/eliminar-masivo/', eliminar_respaldos_masivo, name='respaldo_eliminar_masivo'),

    # Historial de Restauraciones (JSON)
    path('respaldos/historial-restauraciones/', historial_restauraciones, name='historial_restauraciones'),

    # RESPALDO Y REPORTES
    path('respaldo/', respaldo_index, name='respaldo_index'),
    path('respaldo/ventas/', respaldo_ventas, name='respaldo_ventas'),
    path('respaldo/pedidos/', respaldo_pedidos, name='respaldo_pedidos'),
    path('respaldo/pagos/', respaldo_pagos, name='respaldo_pagos'),
    path('respaldo/productos/', respaldo_productos, name='respaldo_productos'),
    path('respaldo/compras/', respaldo_compras, name='respaldo_compras'),
    path('respaldo/facturas/', respaldo_facturas, name='respaldo_facturas'),

]

# Extra small endpoints
urlpatterns += [
    path('pedidos/json/<int:pk>/', PedidoJSONView.as_view(), name='pedido_json'),
    path('facturas/preview/<int:id_factura>/', facturas_views.factura_preview, name='factura_preview'),
]
