from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect

from .services.agente_ia import obtener_respuesta_ia, obtener_respuesta_ia_vendedor

# ── Mensaje bloqueado ─────────────────────────────────────────────────────────
_MSG_BLOQUEADO_VENDEDOR = (
    "🔒 Esta opción solo está disponible para Administrador o Superusuario.\n\n"
    "Las siguientes consultas están restringidas al rol de Administrador / Superusuario:\n"
    "• Vendedores (listado, total y ranking)\n"
    "• Resumen general del sistema\n\n"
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
    # Resumen general del sistema
    "resumen general del sistema", "resumen del sistema", "dame un resumen",
    "estado del sistema", "panorama general", "informe general",
    "reporte general", "como va el negocio", "como esta el negocio",
)


def chatbot_view(request):
    return render(request, "ia_assistant/chatbot.html")


def ayuda_inteligente(request):
    """Endpoint de IA para superusuario y administrador.
    El rol vendedor es redirigido a su endpoint restringido.
    """
    # Protección: si un vendedor llama directamente a este endpoint, usar el restringido
    if request.user.is_authenticated:
        user = request.user
        if (not user.is_superuser and
                hasattr(user, 'userrole') and user.userrole.role == 'VENDEDOR'):
            return ayuda_inteligente_vendedor(request)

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
    """Vista del panel completo de chatbot para superusuario y administrador."""
    user = request.user
    # Solo superusuario o rol ADMIN
    is_admin = user.is_superuser or (
        hasattr(user, 'userrole') and user.userrole.role == 'ADMIN'
    )
    if not is_admin:
        return redirect('/')
    return render(request, "ia_assistant/chatbot_admin.html")


@login_required
def chatbot_vendedor_view(request):
    """Vista del panel completo de chatbot para el rol vendedor."""
    user = request.user
    is_vendedor = (
        hasattr(user, 'userrole') and user.userrole.role == 'VENDEDOR'
    )
    if not is_vendedor:
        return redirect('/')
    return render(request, "ia_assistant/chatbot_vendedor.html")

