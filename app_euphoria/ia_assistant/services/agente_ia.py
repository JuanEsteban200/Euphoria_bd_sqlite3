import os

from .agent_prompt import CUSTOM_PROMPT
from .router import decide_route
from .tools_db import contar_clientes, contar_productos, contar_ventas, consultar_stock_producto


POLITICA_FUERA_DE_ALCANCE = (
    "Solo puedo ayudarte con el uso del sistema y consultas internas (clientes, productos, ventas, inventario)."
)


def _build_llm():
    """Crea el cliente LLM si LangChain está disponible."""

    try:
        from langchain_openai import ChatOpenAI
    except Exception:  # pragma: no cover
        return None

    api_key = os.getenv("DEEPSEEK_API_KEY")
    base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
    model_name = os.getenv("LLM_MODEL", "deepseek-chat")

    return ChatOpenAI(
        model=model_name,
        openai_api_key=api_key,
        openai_api_base=base_url,
        temperature=0.2,
    )


def obtener_respuesta_ia(pregunta: str) -> str:
    decision = decide_route(pregunta)

    if decision.route == "blocked":
        return POLITICA_FUERA_DE_ALCANCE

    if decision.route == "db":
        try:
            if decision.intent == "contar_clientes":
                return contar_clientes.run({})
            if decision.intent == "contar_productos":
                return contar_productos.run({"solo_activos": True})
            if decision.intent == "contar_ventas":
                return contar_ventas.run({})
            if decision.intent == "consultar_stock_producto":
                return consultar_stock_producto.run({"nombre_producto": decision.arg or ""})

            return "No puedo realizar esa consulta interna."
        except Exception as e:
            print(f"Error en consulta interna IA: {e}")
            return "No pude completar la consulta interna por un error del sistema."

    # Ruta manual (LLM opcional)
    llm = _build_llm()
    if llm is None:
        return (
            "La ayuda por manual (IA) no está disponible en este servidor. "
            "Puedo responder consultas internas como clientes/productos/ventas/stock."
        )

    try:
        from langchain_core.messages import HumanMessage, SystemMessage

        mensajes = [SystemMessage(content=CUSTOM_PROMPT), HumanMessage(content=pregunta)]
        resultado = llm.invoke(mensajes)
        return getattr(resultado, "content", str(resultado))
    except Exception as e:
        print(f"Error crítico en IA: {e}")
        return "Lo siento, hubo un error de autenticación con el servidor de IA."

