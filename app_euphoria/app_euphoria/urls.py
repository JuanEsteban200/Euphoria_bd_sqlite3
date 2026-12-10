from django.contrib import admin
from django.urls import path, include
from apl_euphoria.views import index
from django.conf import settings
from django.conf.urls.static import static
from apl_euphoria import views
from apl_euphoria.Views.productos.views import pagina_nosotros
from apl_euphoria.Views.productos.views import pagina_ventas
from apl_euphoria.Views.productos.views import secure_image_view
from apl_euphoria.Views.productos.views import producto_detalle_json
from apl_euphoria.Views.productos.views import producto_detalle_page

app_name = 'apl_euphoria'

urlpatterns = [
    path('admin/', admin.site.urls),

    # Rutas generales (index y home)
    path('', index, name='index'),

    # Productos - views importado desde apl_euphoria.views (el que tiene productos y buscar_productos_autocomplete)
    path('productos/', views.productos, name='productos'),
    path('productos/autocomplete/', views.buscar_productos_autocomplete, name='productos_autocomplete'),
    path('productos/tienda/', views.productos, name='productos_tienda'),
    path('productos/detalle/<int:id_producto>/', producto_detalle_json, name='producto_detalle_json'),
    path('productos/ver/<int:id_producto>/', producto_detalle_page, name='producto_detalle_page'),
    path('imagen-segura/<str:token>/', secure_image_view, name='secure_image'),
    path('nosotros/', pagina_nosotros, name='pagina_nosotros'),
    path('contacto/',views.contacto_view, name='pagina_contacto'),
    

    # Autenticación (allauth)
    path('accounts/', include('allauth.urls')),

    # Autenticación personalizada (customlogin)
    path('auth/', include('customlogin.urls')),

    # Rutas de la aplicación principal
    path('gestion/', include('apl_euphoria.urls')),

    # Rutas del carrito
    path('carrito/', include('carrito.urls')),

    path("ia/", include("ia_assistant.urls")),
]

if not settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)