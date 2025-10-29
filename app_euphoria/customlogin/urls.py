from django.urls import path
from customlogin import views

app_name = 'customlogin'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('registro/', views.registro_view, name='registro'),
    path('completar-datos/', views.completar_datos_cliente, name='completar_datos'),
    path('perfil/', views.perfil_cliente, name='perfil_cliente'),
    path('mis-compras/', views.mis_compras, name='mis_compras'),
]

