import os
import glob
from langchain_community.document_loaders import TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from backend.config import settings

# Chunking config
CHUNK_SIZE = 800
CHUNK_OVERLAP = 150

def ingest_domain(domain_name, folder_path):
    """
    Ingests text files from a folder into a FAISS vector store.
    """
    print(f"Ingesting domain: {domain_name} from {folder_path}...")
    
    # Recursively find all .txt files in the folder
    files = glob.glob(f"{folder_path}/**/*.txt", recursive=True)
    
    if not files:
        print(f"No files found for domain: {domain_name}")
        return

    documents = []
    for file_path in files:
        try:
            loader = TextLoader(file_path, encoding='utf-8')
            documents.extend(loader.load())
        except Exception as e:
            print(f"Error loading {file_path}: {e}")

    # Split text into chunks
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP
    )
    docs = text_splitter.split_documents(documents)
    
    print(f"Split into {len(docs)} chunks for domain: {domain_name}")

    # Create embeddings and vector store
    embeddings = OpenAIEmbeddings(
        openai_api_key=settings.OPENAI_API_KEY,
        model=settings.EMBEDDING_MODEL
    )
    
    vector_store = FAISS.from_documents(docs, embeddings)
    
    # Save vector store
    store_path = os.path.join(settings.VECTOR_STORE_PATH, domain_name)
    vector_store.save_local(store_path)
    print(f"Saved FAISS store for {domain_name} to {store_path}\n")

def run_ingestion():
    """
    Run ingestion for all domains.
    """
    # Create vector_stores directory if it doesn't exist
    if not os.path.exists(settings.VECTOR_STORE_PATH):
        os.makedirs(settings.VECTOR_STORE_PATH)

    # Domain mapping (folder_name: domain_key)
    # SERVICES: services/
    # SERVICES_AI: services_ai/
    # CAREER: career/
    # CUSTOMER_ISSUE: customer_issues/
    # EMPLOYEE: employee/
    
    domains = {
        "services": os.path.join(settings.DATA_PATH, "services"),
        "services_ai": os.path.join(settings.DATA_PATH, "services_ai"),
        "career": os.path.join(settings.DATA_PATH, "career"),
        "customer_issue": os.path.join(settings.DATA_PATH, "customer_issues"),
        "employee_hr": os.path.join(settings.DATA_PATH, "employee", "hr"),
        "employee_bd": os.path.join(settings.DATA_PATH, "employee", "bd"),
        "employee_engineering": os.path.join(settings.DATA_PATH, "employee", "engineering"),
    }

    for domain_name, folder_path in domains.items():
        if os.path.exists(folder_path):
            ingest_domain(domain_name, folder_path)
        else:
            print(f"Folder path does not exist: {folder_path}")

if __name__ == "__main__":
    run_ingestion()
