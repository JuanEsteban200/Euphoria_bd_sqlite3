import os
from langchain_openai import ChatOpenAI


def obtener_respuesta_ia(pregunta):
    # IMPORTANTE: Usar DEEPSEEK_API_KEY, no OPENAI_API_KEY
    api_key = os.getenv("DEEPSEEK_API_KEY")
    base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
    model_name = os.getenv("LLM_MODEL", "deepseek-chat")

    llm = ChatOpenAI(
        model=model_name,
        openai_api_key=api_key,
        openai_api_base=base_url,
        temperature=0.2
    )

    try:
        # Usamos invoke para evitar el aviso de depreciación
        resultado = llm.invoke(pregunta)
        return resultado.content
    except Exception as e:
        print(f"Error crítico en IA: {e}")
        return "Lo siento, hubo un error de autenticación con el servidor de IA."