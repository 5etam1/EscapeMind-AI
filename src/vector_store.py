import json
from pathlib import Path

import numpy as np
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings

# 1. Load and check the saved chunks and vectors
project_root = Path(__file__).resolve().parent.parent
data_dir = project_root / "data" / "processed"

with open(data_dir / "chunks.json", encoding="utf-8") as file:
    chunks = json.load(file)
vectors = np.load(data_dir / "embeddings.npy")

print("Total chunks:", len(chunks))
print("Vectors shape:", vectors.shape)

if not chunks or vectors.shape != (len(chunks), 384):
    raise ValueError("Expected one 384-dimensional E5 vector per chunk.")

# 2. Use the same E5 model and prefixes for documents and questions
embedding_model = HuggingFaceEmbeddings(
    model_name="intfloat/multilingual-e5-small",
    encode_kwargs={"normalize_embeddings": True, "prompt": "passage: "},
    query_encode_kwargs={"normalize_embeddings": True, "prompt": "query: "},
)

# 3. Keep each chunk, vector and metadata record in the same order
texts = [chunk["page_content"] for chunk in chunks]
metadatas = [chunk["metadata"] for chunk in chunks]

vector_store = FAISS.from_embeddings(
    text_embeddings=zip(texts, vectors.tolist()),
    embedding=embedding_model,
    metadatas=metadatas,
)

# 4. Save the FAISS index and its documents
save_path = project_root / "vectorstore"
vector_store.save_local(str(save_path))

print("Total indexed vectors:", vector_store.index.ntotal)
print("Saved:", save_path)
