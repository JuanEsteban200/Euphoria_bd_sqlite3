from django.urls import path
from .views import ayuda_inteligente, chatbot_view, chatbot_admin_view

urlpatterns = [
    path("ayuda/", ayuda_inteligente, name="ia_ayuda"),
    path("chat/", chatbot_view, name="chatbot"),
    path("admin-chat/", chatbot_admin_view, name="chatbot_admin"),
]
