import requests
import json
from pathlib import Path
from langchain_core.documents import Document


# روابط الدروس
base_url = "https://raw.githubusercontent.com/microsoft/generative-ai-for-beginners/main/"

# This dictionary organizes the 11 selected lessons.
# Each key is a topic name, and its value is the corresponding folder name on GitHub.
lessons = {
    "Generative AI": "01-introduction-to-genai",
    "LLMs": "02-exploring-and-comparing-different-llms",
    "Prompt Engineering": "04-prompt-engineering-fundamentals",
    "Advanced Prompts": "05-advanced-prompts",
    "Text Generation": "06-text-generation-apps",
    "Embeddings": "08-building-search-applications",
    "Function Calling": "11-integrating-with-function-calling",
    "RAG": "15-rag-and-vector-databases",
    "Hugging Face": "16-open-source-models",
    "Agents": "17-ai-agents",
    "Fine-tuning": "18-fine-tuning"
}


# تحديد مكان حفظ البيانات
save_path = Path("data/raw/microsoft")
save_path.mkdir(parents=True, exist_ok=True)
all_documents = []


# تحميل الدروس وحفظها
for topic, folder in lessons.items():

    lecture_number = int(folder[:2])
    file_path = save_path / f"lesson_{lecture_number}.json"
    url = f"{base_url}{folder}/README.md"

    # قراءة البيانات إذا كانت محفوظة مسبقاً
    if file_path.exists():

        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        document = Document(
            page_content=data["page_content"],
            metadata=data["metadata"]
        )

        print(f"Loaded locally: {topic}")

    # تحميل الدرس إذا لم يكن موجوداً
    else:

        response = requests.get(url, timeout=30)
        response.raise_for_status()

        # إنشاء Document وإضافة Metadata
        document = Document(
            page_content=response.text,
            metadata={
                "source": url,
                "source_type": "microsoft",
                "lesson": lecture_number,
                "topic": topic,
                "language": "en"
            }
        )

        # تحويل Document إلى Dictionary للحفظ
        data = {
            "page_content": document.page_content,
            "metadata": document.metadata
        }

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=4)

        print(f"Downloaded and saved: {topic}")

    all_documents.append(document)


# فحص البيانات
print("\nTotal documents:", len(all_documents))

for doc in all_documents:

    print("\nTopic:", doc.metadata["topic"])
    print("Characters:", len(doc.page_content))
    print("Preview:", doc.page_content[:200])


# حساب عدد الأحرف لجميع الدروس
total_characters = sum(
    len(doc.page_content)
    for doc in all_documents
)

print("\nTotal characters:", total_characters)
