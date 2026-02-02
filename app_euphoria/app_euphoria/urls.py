from django.contrib import admin
from django.urls import path, include
from apl_euphoria.views import index
from django.conf import settings
from django.conf.urls.static import static
from apl_euphoria import views
from apl_euphoria.Views.productos.views import pagina_nosotros

app_name = 'apl_euphoria'

urlpatterns = [
    path('admin/', admin.site.urls),

    # Rutas generales (index y home)
    path('', index, name='index'),

    path('productos/tienda/', views.productos, name='productos'),
    path('nosotros/', pagina_nosotros, name='pagina_nosotros'),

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
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    # Django también sirve automáticamente desde STATICFILES_DIRS cuando DEBUG=True
