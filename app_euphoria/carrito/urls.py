from django.urls import path
from . import views

app_name = 'carrito'

urlpatterns = [
    # Carrito
    path('', views.ver_carrito, name='ver_carrito'),
    path('agregar/<int:producto_id>/', views.agregar_al_carrito, name='agregar'),
    path('actualizar/<int:item_id>/', views.actualizar_cantidad, name='actualizar'),
    path('eliminar/<int:item_id>/', views.eliminar_del_carrito, name='eliminar'),
    path('vaciar/', views.vaciar_carrito, name='vaciar'),
    path('json/', views.obtener_carrito_json, name='json'),

    # Checkout
    path('checkout/', views.checkout, name='checkout'),
    path('confirmacion/<int:pedido_id>/', views.confirmacion_pedido, name='confirmacion_pedido'),

    # Comprobante
    path('subir-comprobante/', views.subir_comprobante, name='subir_comprobante'),
    path('eliminar-comprobante/<int:pedido_id>/', views.eliminar_comprobante, name='eliminar_comprobante'),

    # Mis pedidos
    path('mis-pedidos/', views.mis_pedidos, name='mis_pedidos'),

    # Cancelar pedido pendiente abandonado
    path('cancelar-pedido-pendiente/', views.cancelar_pedido_pendiente, name='cancelar_pedido_pendiente'),
]