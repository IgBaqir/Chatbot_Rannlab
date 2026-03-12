from typing import List, Dict, Any
from backend.rag.loader import load_vector_store

async def retrieve_context(query: str, domain_name: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """
    Retrieves the most relevant chunks for a given query and domain.
    """
    vector_store = load_vector_store(domain_name)
    
    if not vector_store:
        return []

    # Get results with similarity scores
    results = vector_store.similarity_search_with_relevance_scores(query, k=top_k)
    
    retrieved_context = []
    for doc, score in results:
        retrieved_context.append({
            "text": doc.page_content,
            "score": score,
            "metadata": doc.metadata
        })
        
    return retrieved_context
