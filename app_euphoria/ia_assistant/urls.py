from django.urls import path
from django.views.generic import RedirectView
from .views import ayuda_inteligente, chatbot_view, chatbot_admin_view

urlpatterns = [
    path("ayuda/", ayuda_inteligente, name="ia_ayuda"),
    path("chat/", chatbot_view, name="chatbot"),
    path("admin-chat/", chatbot_admin_view, name="chatbot_admin"),
    # Redirige la URL antigua al módulo de proveedores donde está el chat flotante
    path("vendedor-chat/", RedirectView.as_view(url="/gestion/proveedores/", permanent=False), name="chatbot_vendedor"),
]
