from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render

from .services.agente_ia import obtener_respuesta_ia, obtener_respuesta_ia_vendedor

# ── Mensaje bloqueado ─────────────────────────────────────────────────────────
_MSG_BLOQUEADO_VENDEDOR = (
    "🔒 Esta opción solo está disponible para el Administrador.\n\n"
    "La consulta de información sobre vendedores (listado, total, "
    "ranking y detalles) está restringida exclusivamente al rol de Administrador.\n\n"
    "Si necesitas esta información, contacta a tu administrador del sistema."
)

# ── Palabras clave extra para capturar lo que el router mapea como "manual" ───
_PALABRAS_BLOQUEADAS_VENDEDOR = (
    "ranking vendedor", "ranking de vendedor",
    "lista vendedor", "listar vendedor", "lista de vendedor",
    "ver vendedor", "mostrar vendedor",
    "cuantos vendedores", "total vendedores", "total de vendedores",
    "numero de vendedores", "cuantos hay vendedores",
    "los vendedores", "mis vendedores", "vendedores registrados",
    "vendedores del sistema", "vendedores activos",
    "contar vendedores",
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
    Bloquea cualquier consulta sobre vendedores en dos capas:
    1. Palabras clave en texto libre (capa de texto)
    2. obtener_respuesta_ia_vendedor (capa de intent en agente_ia)
    """
    import unicodedata

    pregunta = request.GET.get("pregunta", "").strip()
    if not pregunta:
        return JsonResponse({"respuesta": "Escribe una pregunta."})

    # Capa 1: palabras clave de texto libre (sin tildes, sin mayúsculas)
    qn = " ".join(pregunta.strip().split()).lower()
    qn = unicodedata.normalize("NFKD", qn)
    qn = "".join(ch for ch in qn if not unicodedata.combining(ch))
    if any(t in qn for t in _PALABRAS_BLOQUEADAS_VENDEDOR):
        return JsonResponse({"respuesta": _MSG_BLOQUEADO_VENDEDOR})

    # Capa 2: agente con bloqueo de intent (contar/listar/ranking_vendedores)
    respuesta = obtener_respuesta_ia_vendedor(pregunta)
    return JsonResponse({"respuesta": respuesta})


@login_required
def chatbot_admin_view(request):
    """Vista del panel completo de chatbot para el dashboard del administrador."""
    return render(request, "ia_assistant/chatbot_admin.html")


@login_required
def chatbot_vendedor_view(request):
    """Vista del panel completo de chatbot para el rol vendedor."""
    return render(request, "ia_assistant/chatbot_vendedor.html")

