import os
import re
from pypdf import PdfReader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.vectorstores import FAISS
from langchain.embeddings import OpenAIEmbeddings

PDF_PATH = "manual.pdf"
VECTOR_PATH = "ia_assistant/vector_store"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

reader = PdfReader(PDF_PATH)

texto = ""
for page in reader.pages:
    contenido = page.extract_text()
    if contenido:
        texto += contenido + "\n"

splitter = RecursiveCharacterTextSplitter(
    chunk_size=700,
    chunk_overlap=100
)

chunks = splitter.split_text(texto)

embeddings = OpenAIEmbeddings(openai_api_key=OPENAI_API_KEY)

vectorstore = FAISS.from_texts(chunks, embeddings)
vectorstore.save_local(VECTOR_PATH)

print("✅ Manual indexado")
