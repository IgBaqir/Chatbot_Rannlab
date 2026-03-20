import os
from pathlib import Path
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from backend.config import settings

def load_vector_store(domain_name):
    """
    Loads a FAISS vector store for a specific domain.
    """
    # Resolve vector store path relative to the project root so it works
    # regardless of the current working directory.
    project_root = Path(__file__).resolve().parent.parent.parent
    store_path = project_root / settings.VECTOR_STORE_PATH / domain_name
    
    if not store_path.exists():
        print(f"Vector store not found for domain: {domain_name}")
        return None

    embeddings = OpenAIEmbeddings(
        openai_api_key=settings.OPENAI_API_KEY,
        model=settings.EMBEDDING_MODEL
    )
    
    vector_store = FAISS.load_local(
        str(store_path),
        embeddings,
        allow_dangerous_deserialization=True
    )
    
    return vector_store
