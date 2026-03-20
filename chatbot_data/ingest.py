"""
RANNLAB Chatbot — RAG Data Ingestion Script
=============================================
This script ingests all domain knowledge base documents into a FAISS vector store.
Run this once before starting the chatbot backend.

Requirements:
    pip install openai langchain langchain-openai langchain-community faiss-cpu python-dotenv

Usage:
    python ingest.py
"""

import os
import json
from pathlib import Path
from dotenv import load_dotenv
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain.schema import Document

# Load .env from backend directory
load_dotenv(dotenv_path=Path(__file__).parent.parent / "backend" / ".env")

# ─── CONFIG ──────────────────────────────────────────────────────────────────

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
DATA_DIR = Path("./chatbot_data")
VECTOR_STORE_DIR = Path("./vector_stores")

# Domain → folder mapping
DOMAIN_FOLDERS = {
    "services":         DATA_DIR / "services",
    "services_ai":      DATA_DIR / "services_ai",
    "career":           DATA_DIR / "career",
    "customer_issues":  DATA_DIR / "customer_issues",
    "employee_hr":      DATA_DIR / "employee" / "hr",
    "employee_bd":      DATA_DIR / "employee" / "bd",
    "employee_engineering": DATA_DIR / "employee" / "engineering",
    "employee_product": DATA_DIR / "employee_product",
    "employee_finance": DATA_DIR / "employee_finance",
}

# Text chunking config — tune these for your content
CHUNK_SIZE = 800        # characters per chunk
CHUNK_OVERLAP = 150     # overlap to preserve context across chunks

# ─── HELPERS ─────────────────────────────────────────────────────────────────

def load_documents_from_folder(folder: Path, domain: str) -> list[Document]:
    """Load all .txt files from a folder (recursively) as LangChain Documents."""
    documents = []
    for filepath in folder.rglob("*.txt"):
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
        doc = Document(
            page_content=content,
            metadata={
                "domain": domain,
                "source": str(filepath),
                "filename": filepath.name,
            }
        )
        documents.append(doc)
        print(f"  Loaded: {filepath.relative_to(DATA_DIR)} ({len(content):,} chars)")
    return documents


def chunk_documents(documents: list[Document]) -> list[Document]:
    """Split documents into smaller chunks for embedding."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n---\n\n", "\n\n", "\n", " ", ""],
    )
    chunks = splitter.split_documents(documents)
    return chunks


def build_vector_store(chunks: list[Document], domain: str) -> FAISS:
    """Embed chunks and build a FAISS vector store."""
    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-small",
        openai_api_key=OPENAI_API_KEY
    )
    vector_store = FAISS.from_documents(chunks, embeddings)
    return vector_store


def save_vector_store(vector_store: FAISS, domain: str):
    """Save vector store to disk."""
    save_path = VECTOR_STORE_DIR / domain
    save_path.mkdir(parents=True, exist_ok=True)
    vector_store.save_local(str(save_path))
    print(f"  Saved vector store to: {save_path}")


# ─── MAIN INGESTION ───────────────────────────────────────────────────────────

def main():
    if not OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY not found. Add it to your .env file.")

    VECTOR_STORE_DIR.mkdir(exist_ok=True)
    stats = {}

    for domain, folder in DOMAIN_FOLDERS.items():
        print(f"\n{'='*50}")
        print(f"Processing domain: {domain.upper()}")
        print(f"{'='*50}")

        if not folder.exists():
            print(f"  WARNING: Folder not found: {folder} — skipping")
            continue

        # Load raw documents
        documents = load_documents_from_folder(folder, domain)
        if not documents:
            print(f"  No .txt files found in {folder} — skipping")
            continue

        # Chunk
        chunks = chunk_documents(documents)
        print(f"  Chunked into {len(chunks)} pieces (chunk_size={CHUNK_SIZE})")

        # Embed + build vector store
        print(f"  Embedding {len(chunks)} chunks with OpenAI text-embedding-3-small...")
        vector_store = build_vector_store(chunks, domain)

        # Save to disk
        save_vector_store(vector_store, domain)

        stats[domain] = {
            "files": len(documents),
            "chunks": len(chunks),
        }

    # Summary
    print(f"\n{'='*50}")
    print("INGESTION COMPLETE — SUMMARY")
    print(f"{'='*50}")
    for domain, info in stats.items():
        print(f"  {domain:20s}: {info['files']} files → {info['chunks']} chunks")

    # Save stats
    with open(VECTOR_STORE_DIR / "ingestion_stats.json", "w") as f:
        json.dump(stats, f, indent=2)
    print(f"\nStats saved to: {VECTOR_STORE_DIR / 'ingestion_stats.json'}")
    print("\nYou can now start the chatbot backend!")


if __name__ == "__main__":
    main()
