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
from apl_euphoria.Views.pqr.views import (
    EnviarPqrView,
)
from apl_euphoria.Views.productos.views import ubicacion

app_name = 'apl_euphoria'

urlpatterns = [
    path('admin/', admin.site.urls),
    path("__reload__/", include("django_browser_reload.urls")),

    # Rutas generales (index y home)
    path('', index, name='index'),

    path('productos/tienda/', views.productos, name='productos'),
    path('productos/ventas/', pagina_ventas, name='pagina_ventas'),
    path('productos/detalle/<int:id_producto>/', producto_detalle_json, name='producto_detalle_json'),
    path('productos/ver/<int:id_producto>/', producto_detalle_page, name='producto_detalle_page'),
    path('imagen-segura/<str:token>/', secure_image_view, name='secure_image'),
    path('nosotros/', pagina_nosotros, name='pagina_nosotros'),
    path('comentarios_pag/', views.comentario_view, name='comentarios'),
    path('enviar-pqr/', EnviarPqrView.as_view(), name='enviar_pqr'),
    path('ubicacion/', ubicacion, name='ubicacion'),

    # Autenticación (allauth)
    path('accounts/', include('allauth.urls')),

    # Autenticación personalizada (customlogin)
    path('auth/', include('customlogin.urls')),

    # Rutas de la aplicación principal
    path('gestion/', include('apl_euphoria.urls')),
    #path('registro/', views.registro, name='registro'),

    # Rutas del carrito
    path('carrito/', include('carrito.urls')),


]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    # Django también sirve automáticamente desde STATICFILES_DIRS cuando DEBUG=True

# Servir archivos MEDIA siempre (incluso con DEBUG=False)
# Esto es necesario para las imágenes de productos en la página pública
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)







