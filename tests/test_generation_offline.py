"""Check warm generation with local fixtures and no model or network calls."""
import os
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def run_test():
    from langchain_core.documents import Document
    from langchain_google_genai import ChatGoogleGenerativeAI
    from schemas import Room1

    data = (ROOT / "data/demo/rag/room1.json").read_text(encoding="utf-8")
    room = Room1.model_validate_json(data)
    docs = [(Document(page_content=p.evidence, metadata={"chunk_id": p.source_chunk_id}), 0)
            for p in room.puzzles]

    with patch.dict(os.environ, {"GOOGLE_API_KEY": "offline", "GEMINI_API_KEY": "offline"}), \
            patch.object(ChatGoogleGenerativeAI, "invoke") as invoke, \
            patch("retriever.HuggingFaceEmbeddings") as embeddings, \
            patch("retriever.FAISS.load_local") as load:
        import puzzle_generator as generator

        assert generator.llm.timeout == 120 and generator.llm.max_retries == 1
        assert generator.llm.thinking_level == "low"
        search = load.return_value.similarity_search_with_score
        search.return_value = docs
        invalid = room.model_copy(deep=True)
        invalid.puzzles[0].evidence = "Missing evidence"
        invoke.side_effect = ["invalid JSON", data, invalid.model_dump_json(), data]
        client = generator.llm
        assert generator.generate_room("RAG", 1) == room
        assert generator.generate_room("RAG", 1, ["Retrieval"]) == room
        assert generator.llm is client and invoke.call_count == 4
        assert embeddings.call_count == load.call_count == 1
        assert [call.kwargs["k"] for call in search.call_args_list] == [8, 5, 3]
        print("Offline generation checks passed")


if __name__ == "__main__":
    run_test()
