import os
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from backend.config import settings

def load_vector_store(domain_name):
    """
    Loads a FAISS vector store for a specific domain.
    """
    store_path = os.path.join(settings.VECTOR_STORE_PATH, domain_name)
    
    if not os.path.exists(store_path):
        print(f"Vector store not found for domain: {domain_name}")
        return None

    embeddings = OpenAIEmbeddings(
        openai_api_key=settings.OPENAI_API_KEY,
        model=settings.EMBEDDING_MODEL
    )
    
    vector_store = FAISS.load_local(
        store_path, 
        embeddings,
        allow_dangerous_deserialization=True
    )
    
    return vector_store
