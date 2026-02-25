import os
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings

# 🔹 rutas
BASE_DIR = Path(__file__).resolve().parent.parent
MANUAL_PATH = BASE_DIR / "manual" / "manual_usuario.pdf"
VECTOR_PATH = BASE_DIR / "vector_store"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

def generar_vector():
    print("🔄 Generando vector store...")

    # ✅ crear carpeta vector si no existe
    VECTOR_PATH.mkdir(parents=True, exist_ok=True)

    # ✅ si no existe el manual → vector vacío
    if not MANUAL_PATH.exists():
        print("⚠️ Manual no encontrado. Creando vector vacío...")

        embeddings = OpenAIEmbeddings(api_key=OPENAI_API_KEY)

        db = FAISS.from_texts(
            ["Manual no disponible todavía."],
            embedding=embeddings
        )

        db.save_local(str(VECTOR_PATH))
        print("✅ Vector vacío creado correctamente.")
        return

    # ✅ si el manual existe → procesar
    print("📄 Manual encontrado, procesando...")

    loader = PyPDFLoader(str(MANUAL_PATH))
    docs = loader.load()

    embeddings = OpenAIEmbeddings(api_key=OPENAI_API_KEY)

    db = FAISS.from_documents(docs, embeddings)
    db.save_local(str(VECTOR_PATH))

    print("✅ Vector generado correctamente.")


if __name__ == "__main__":
    generar_vector()