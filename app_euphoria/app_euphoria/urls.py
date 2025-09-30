from django.contrib import admin
from django.urls import path, include
#from login.views import login_view
from apl_euphoria import views
from apl_euphoria.views import index, gestion
from django.conf import settings
from django.conf.urls.static import static

app_name = 'apl_euphoria'

urlpatterns = [
    
    path('admin/', admin.site.urls),
    #ruta del login
    path('login/', include('login.urls'), name='login'),  # Ruta para el login
    # Rutas generales (index y home)
    path('', index, name='index'),

    path('gestion/', include(('apl_euphoria.urls', 'apl_euphoria'), namespace='gestion')),
   
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
