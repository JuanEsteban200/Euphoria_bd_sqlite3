from django.urls import path
from .views import (
    ayuda_inteligente,
    ayuda_inteligente_vendedor,
    chatbot_view,
    chatbot_admin_view,
    chatbot_vendedor_view,
)

urlpatterns = [
    path("ayuda/", ayuda_inteligente, name="ia_ayuda"),
    path("ayuda-vendedor/", ayuda_inteligente_vendedor, name="ia_ayuda_vendedor"),
    path("chat/", chatbot_view, name="chatbot"),
    path("admin-chat/", chatbot_admin_view, name="chatbot_admin"),
    path("vendedor-chat/", chatbot_vendedor_view, name="chatbot_vendedor"),
]
