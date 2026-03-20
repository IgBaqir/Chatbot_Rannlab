import os
import glob
from pathlib import Path
from langchain_community.document_loaders import TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS

# Support running both as `python3 backend/ingest.py` and `python3 -m backend.ingest`
try:
    from backend.config import settings  # type: ignore
except ModuleNotFoundError:
    from config import settings  # type: ignore

# Paths are resolved relative to the project root:
#   /Users/.../Chatbot_RannlabTech/
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_ROOT = BASE_DIR / settings.DATA_PATH          # e.g. Chatbot_RannlabTech/chatbot_data
VECTOR_ROOT = BASE_DIR / settings.VECTOR_STORE_PATH  # e.g. Chatbot_RannlabTech/vector_stores

# Chunking config
CHUNK_SIZE = 800
CHUNK_OVERLAP = 150


def ingest_domain(domain_name: str, folder_path: Path) -> None:
    """
    Ingests text files from a folder into a FAISS vector store.
    """
    print(f"\n==================================================")
    print(f"Ingesting domain: {domain_name.upper()}")
    print(f"Source folder: {folder_path}")
    print(f"==================================================")

    # Recursively find all .txt files in the folder
    files = list(folder_path.rglob("*.txt"))

    if not files:
        print(f"  No .txt files found for domain: {domain_name} — skipping")
        return

    documents = []
    for file_path in files:
        try:
            loader = TextLoader(str(file_path), encoding="utf-8")
            documents.extend(loader.load())
            rel = file_path.relative_to(DATA_ROOT)
            print(f"  Loaded: {rel}")
        except Exception as e:
            print(f"  Error loading {file_path}: {e}")

    # Split text into chunks
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )
    docs = text_splitter.split_documents(documents)

    print(f"  Split into {len(docs)} chunks for domain: {domain_name}")

    # Create embeddings and vector store
    embeddings = OpenAIEmbeddings(
        openai_api_key=settings.OPENAI_API_KEY,
        model=settings.EMBEDDING_MODEL,
    )

    vector_store = FAISS.from_documents(docs, embeddings)

    # Save vector store under project-level vector_stores/
    store_path = VECTOR_ROOT / domain_name
    store_path.mkdir(parents=True, exist_ok=True)
    vector_store.save_local(str(store_path))
    print(f"  Saved FAISS store for {domain_name} to {store_path}")


def run_ingestion() -> None:
    """
    Run ingestion for all domains using the project-level chatbot_data folders.
    """
    VECTOR_ROOT.mkdir(parents=True, exist_ok=True)

    # Domain mapping (folder_name: domain_key)
    domains = {
        # Public services
        "services": DATA_ROOT / "services",
        "services_ai": DATA_ROOT / "services_ai",

        # Career / jobs
        "career": DATA_ROOT / "career",

        # Customer issues / support
        "customer_issue": DATA_ROOT / "customer_issues",

        # Employee knowledge bases
        "employee_hr": DATA_ROOT / "employee" / "hr",
        "employee_bd": DATA_ROOT / "employee" / "bd",
        "employee_engineering": DATA_ROOT / "employee" / "engineering",
        "employee_product": DATA_ROOT / "employee_product",
        "employee_finance": DATA_ROOT / "employee_finance",
    }

    for domain_name, folder_path in domains.items():
        if folder_path.exists():
            ingest_domain(domain_name, folder_path)
        else:
            print(f"\n==================================================")
            print(f"Ingesting domain: {domain_name.upper()}")
            print(f"==================================================")
            print(f"  WARNING: Folder path does not exist: {folder_path} — skipping")


if __name__ == "__main__":
    run_ingestion()
