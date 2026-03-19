"""
URLs centralizadas de autenticación para customlogin.
Maneja todas las rutas relacionadas con login, registro y perfil.
"""
from django.urls import path
from . import views

app_name = 'customlogin'

urlpatterns = [
    # Autenticación básica
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('registro/', views.registro_view, name='registro'),

    # Perfil de cliente
    path('perfil/', views.perfil_cliente, name='perfil_cliente'),
    path('completar-datos/', views.completar_datos_cliente, name='completar_datos'),
    path('editar-perfil/', views.editar_perfil_cliente, name='editar_perfil_cliente'),
    path('mis-compras/', views.mis_compras, name='mis_compras'),
]

