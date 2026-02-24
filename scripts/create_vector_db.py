import os
import glob
import chromadb
from tqdm import tqdm

# all-MiniLM-L6-v2 (ChromaDB default) has a 256-token limit (~1000 chars).
# Files smaller than this get one embedding each (ideal for small API docs).
# Larger files are split into overlapping chunks so no content is lost.
CHUNK_SIZE = 1000       # characters per chunk
CHUNK_OVERLAP = 100     # overlap between chunks to preserve context at boundaries


def chunk_text(text: str) -> list[str]:
    """
    Split text into overlapping chunks of CHUNK_SIZE characters.
    Files that fit in a single chunk are returned as-is (no splitting needed).
    """
    if len(text) <= CHUNK_SIZE:
        return [text]

    chunks = []
    start = 0
    while start < len(text):
        end = start + CHUNK_SIZE
        chunks.append(text[start:end])
        start += CHUNK_SIZE - CHUNK_OVERLAP  # slide forward with overlap
    return chunks


def build_vector_db(docs_dir: str, db_path: str):
    # 1. Configuration
    BATCH_SIZE = 500  # Push to ChromaDB every N chunks to keep RAM usage low

    # 2. Initialize ChromaDB (PersistentClient saves the DB to disk)
    print("Initializing ChromaDB...")
    client = chromadb.PersistentClient(path=db_path)

    # The default embedding model (all-MiniLM-L6-v2) downloads on first run (~80 MB)
    collection = client.get_or_create_collection(
        name="vault_inventor_api",
        metadata={"hnsw:space": "cosine"}  # cosine similarity is standard for text
    )

    # 3. Gather Files
    md_files = glob.glob(os.path.join(docs_dir, "*.md"))
    total_files = len(md_files)
    print(f"Found {total_files} Markdown files. Starting ingestion...")

    documents = []
    metadatas = []
    ids = []
    doc_counter = 0      # unique ID counter across all chunks
    skipped = failed = 0

    # 4. Read files, chunk them, and batch-ingest into ChromaDB
    bar = tqdm(md_files, desc="Ingesting", unit="file", colour="green")
    for file_path in bar:
        bar.set_description(f"File: {os.path.basename(file_path)[:35]:<42}")
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read().strip()

            if not content:
                skipped += 1
                continue

            filename = os.path.basename(file_path)
            chunks = chunk_text(content)

            for chunk_idx, chunk in enumerate(chunks):
                documents.append(chunk)
                metadatas.append({
                    "source": filename,
                    "chunk": chunk_idx,          # which chunk within the file
                    "total_chunks": len(chunks)  # useful for knowing if file was split
                })
                ids.append(f"doc_{doc_counter}")
                doc_counter += 1

                # Flush batch when full
                if len(documents) >= BATCH_SIZE:
                    collection.add(documents=documents, metadatas=metadatas, ids=ids)
                    documents.clear()
                    metadatas.clear()
                    ids.clear()

        except Exception as e:
            tqdm.write(f"  [ERROR] {os.path.basename(file_path)}: {e}")
            failed += 1

    # 5. Push any remaining chunks in the final partial batch
    if documents:
        collection.add(documents=documents, metadatas=metadatas, ids=ids)

    print(f"\nDone! {total_files} files → {doc_counter} chunks stored in: {db_path}")
    print(f"     {skipped} skipped (empty) | {failed} failed")


if __name__ == "__main__":
    _SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    DOCS_DIR = os.path.join(_SCRIPT_DIR, "..", "data", "_autodesk_docs")
    DB_PATH = os.path.join(_SCRIPT_DIR, "..", "data", "autodesk_vectordb")
    build_vector_db(DOCS_DIR, DB_PATH)
