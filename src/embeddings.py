import json
from pathlib import Path

from sentence_transformers import SentenceTransformer

# Load the saved chunks as a list of dictionaries.
project_root = Path(__file__).resolve().parent.parent
file_path = project_root / "data" / "processed" / "chunks.json"

with open(file_path, encoding="utf-8") as file:
    chunks = json.load(file)

if not chunks:
    raise ValueError("No chunks found in chunks.json")

model = SentenceTransformer(
    "intfloat/multilingual-e5-small"
)

limit = model.max_seq_length
print("Embedding dimension:", model.get_embedding_dimension())
#####################################################################
# Count all tokens before the model truncates the input.
token_lengths = []

for chunk in chunks:
    text = chunk["page_content"]
    tokens = model.tokenizer(
        text,
        truncation=False,
        add_special_tokens=True
    )

    token_count = len(tokens["input_ids"])
    token_lengths.append(token_count)

exceeded = sum(
    1 for count in token_lengths if count > limit
)

print("Total chunks:", len(chunks))
print("Model limit:", limit)
print("Minimum tokens:", min(token_lengths))
print("Maximum tokens:", max(token_lengths))
print("Average tokens:", sum(token_lengths) / len(token_lengths))
print("Chunks exceeding limit:", exceeded)
########################################################################
# تجهيز النصوص
texts = []

for chunk in chunks:
    texts.append("passage: " + chunk["page_content"])

# تحويل النصوص إلى Vectors
embeddings = model.encode(
    texts,
    normalize_embeddings=True,
    show_progress_bar=True
)

print("Embeddings shape:", embeddings.shape)
print("First vector:", embeddings[0][:10])
###############################################
import numpy as np

# حفظ الـ Vectors
save_path = project_root / "data/processed/embeddings.npy"
np.save(save_path, embeddings)
print("Saved:", save_path)
