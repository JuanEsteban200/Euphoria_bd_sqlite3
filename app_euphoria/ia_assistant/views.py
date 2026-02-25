from django.shortcuts import render
from django.http import JsonResponse


def chatbot_view(request):
    return render(request, "ia_assistant/chatbot.html")


def ayuda_inteligente(request):
    pregunta = request.GET.get("pregunta", "").strip()

    if not pregunta:
        return JsonResponse({"respuesta": "Escribe una pregunta."})

    return JsonResponse({"respuesta": respuesta})