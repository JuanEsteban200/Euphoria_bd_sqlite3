from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render

from .services.agente_ia import obtener_respuesta_ia
from .services.router import decide_route

# Intenciones bloqueadas para el rol vendedor
_INTENCIONES_BLOQUEADAS_VENDEDOR = {
    "contar_vendedores",
    "listar_vendedores",
    "ranking_vendedores",
}

_MSG_BLOQUEADO_VENDEDOR = (
    "🚫 No tienes acceso a esa consulta.\n\n"
    "Como vendedor no puedes consultar información sobre el listado, "
    "total o ranking de vendedores."
)


def chatbot_view(request):
    return render(request, "ia_assistant/chatbot.html")


def ayuda_inteligente(request):
    pregunta = request.GET.get("pregunta", "").strip()

    if not pregunta:
        return JsonResponse({"respuesta": "Escribe una pregunta."})

    respuesta = obtener_respuesta_ia(pregunta)
    return JsonResponse({"respuesta": respuesta})


@login_required
def ayuda_inteligente_vendedor(request):
    """Endpoint restringido de IA para el rol vendedor.
    Bloquea consultas sobre listado, total y ranking de vendedores.
    """
    pregunta = request.GET.get("pregunta", "").strip()

    if not pregunta:
        return JsonResponse({"respuesta": "Escribe una pregunta."})

    # Verificar si la intención está bloqueada para vendedores
    decision = decide_route(pregunta)
    if decision.intent in _INTENCIONES_BLOQUEADAS_VENDEDOR:
        return JsonResponse({"respuesta": _MSG_BLOQUEADO_VENDEDOR})

    # Si la pregunta contiene palabras clave de vendedores bloquear también
    # para cubrir casos que el router mapea a "manual"
    import unicodedata
    qn = " ".join(pregunta.strip().split()).lower()
    qn = unicodedata.normalize("NFKD", qn)
    qn = "".join(ch for ch in qn if not unicodedata.combining(ch))

    if any(t in qn for t in (
        "ranking vendedor", "ranking de vendedor",
        "lista vendedor", "listar vendedor", "lista de vendedor",
        "ver vendedor", "mostrar vendedor",
        "cuantos vendedores", "total vendedores", "total de vendedores",
        "numero de vendedores",
    )):
        return JsonResponse({"respuesta": _MSG_BLOQUEADO_VENDEDOR})

    respuesta = obtener_respuesta_ia(pregunta)
    return JsonResponse({"respuesta": respuesta})


@login_required
def chatbot_admin_view(request):
    """Vista del panel completo de chatbot para el dashboard del administrador."""
    return render(request, "ia_assistant/chatbot_admin.html")



