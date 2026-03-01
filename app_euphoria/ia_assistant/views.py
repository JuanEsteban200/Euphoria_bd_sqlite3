from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render

from .services.agente_ia import obtener_respuesta_ia


def chatbot_view(request):
    return render(request, "ia_assistant/chatbot.html")


def ayuda_inteligente(request):
    pregunta = request.GET.get("pregunta", "").strip()

    if not pregunta:
        return JsonResponse({"respuesta": "Escribe una pregunta."})

    respuesta = obtener_respuesta_ia(pregunta)
    return JsonResponse({"respuesta": respuesta})


@login_required
def chatbot_admin_view(request):
    """Vista del panel completo de chatbot para el dashboard del administrador."""
    return render(request, "ia_assistant/chatbot_admin.html")



