import json
from pathlib import Path
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

project_root = Path(__file__).resolve().parent.parent

file_path = project_root / "data/processed/cleaned_documents.json"

with open(file_path, "r", encoding="utf-8") as file:
    data = json.load(file)

documents = []

for item in data:
    document = Document(
        page_content=item["page_content"],
        metadata=item["metadata"]
    )

    documents.append(document)

#################################################
 #Chunking 
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200
)

chunks = text_splitter.split_documents(documents)

print("Total documents:", len(documents))
print("Total chunks:", len(chunks))

if not chunks:
    raise ValueError("No chunks to inspect or save.")

# تحديد رقم لكل Chunk
for i, chunk in enumerate(chunks, start=1):
    chunk.metadata["chunk_id"] = i

# Chunk sizes in characters
sizes = [len(chunk.page_content) for chunk in chunks]
print("Minimum size:", min(sizes))
print("Maximum size:", max(sizes))
print("Average size:", round(sum(sizes) / len(sizes), 2))

# Preview the first three chunks
print("First chunk metadata:", chunks[0].metadata)
for chunk in chunks[:3]:
    print("Chunk ID:", chunk.metadata["chunk_id"])
    print(chunk.page_content)
    print()

# تحويل Documents إلى Dictionaries
chunks_data = []

for chunk in chunks:
    data = {
        "page_content": chunk.page_content,
        "metadata": chunk.metadata
    }

    chunks_data.append(data)

# حفظ البيانات بصيغة JSON
save_path = project_root / "data/processed/chunks.json"
with open(save_path, "w", encoding="utf-8") as file:
    json.dump(chunks_data, file, ensure_ascii=False, indent=4)

print("Saved:", save_path)
