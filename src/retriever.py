from functools import cache
from time import monotonic
import sys
from pathlib import Path
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings

project_root = Path(__file__).resolve().parent.parent


def log_stage(stage, started):
    print(f"stage={stage} seconds={monotonic() - started:.3f}", file=sys.stderr, flush=True)


@cache
def get_vector_store():
    started = monotonic()
    embedding_model = HuggingFaceEmbeddings(
        model_name="intfloat/multilingual-e5-small",
        encode_kwargs={
            "normalize_embeddings": True,
            "prompt": "passage: "
        },
        query_encode_kwargs={
            "normalize_embeddings": True,
            "prompt": "query: "
        }
    )

    log_stage("embedding_load", started)
    started = monotonic()
    vector_store = FAISS.load_local(
        str(project_root / "vectorstore"),
        embedding_model,
        allow_dangerous_deserialization=True
    )
    log_stage("faiss_load", started)
    return vector_store


def retrieve_documents(query, k=4):
    vector_store = get_vector_store()
    started = monotonic()
    results = vector_store.similarity_search_with_score(query, k=k)
    log_stage(f"retrieval k={k}", started)
    return [doc for doc, score in results]


if __name__ == "__main__":
    query = "يعني إيه RAG وإيه خطواته؟"
    vector_store = get_vector_store()
    results = vector_store.similarity_search_with_score(query, k=4)

    for i, (doc, score) in enumerate(results, start=1):
        print("\nResult:", i)
        print("Squared L2 distance (lower is closer):", round(float(score), 4))
        print("Metadata:", doc.metadata)
        print("Text:", doc.page_content)
