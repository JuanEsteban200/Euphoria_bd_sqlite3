from django.contrib import admin
from django.urls import path, include
#from login.views import login_view
from apl_euphoria import views
from apl_euphoria.views import index, gestion
from django.conf import settings
from django.conf.urls.static import static
from apl_euphoria import views

app_name = 'apl_euphoria'

urlpatterns = [

    path('admin/', admin.site.urls),
        # Rutas generales (index y home)
    path('', index, name='index'),
    path('accounts/', include('allauth.urls')),  # <--- ESTA LÍNEA ES OBLIGATORIA
    path('', include('apl_euphoria.urls')),
    path('gestion/', include('apl_euphoria.urls')),  # Ruta base para todo lo de apl_euphoria
    path('registro/', views.registro, name='registro'),


]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
