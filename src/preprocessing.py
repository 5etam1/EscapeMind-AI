import json
import re
import unicodedata
from pathlib import Path

from langchain_core.documents import Document

# مسارات البيانات الأصلية
project_root = Path(__file__).resolve().parent.parent
data_paths = [
    project_root / "data/raw/youtube",
    project_root / "data/raw/microsoft"
]

all_documents = []

# قراءة ملفات JSON
for folder in data_paths:
    files = sorted(folder.glob("*.json"))
    if not files:
        raise FileNotFoundError(f"No JSON files found in {folder}")

    for file_path in files:

        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)  # هون الداتا  dictionary

        document = Document(
            page_content=data["page_content"],
            metadata=data["metadata"]
        )

        all_documents.append(document)

print("Total documents:", len(all_documents))

###############################################################
#YouTube Data Cleaning

# تصحيح المصطلحات العلمية
corrections = {
    "اللانجين": "LangChain",
    "لانجين": "LangChain",
    "اللانج تشين": "LangChain",
    "لانج تشين": "LangChain",
    "الراج": "RAG",
    "الاي اي": "AI",
    "التولز": "Tools",
    "تولز": "Tools",
    "التول": "Tool",
    "تول": "Tool",
    "الترانسفورمرز": "Transformers",
    "الترانسفورمر": "Transformer",
    "ترانسفورمر": "Transformer",
    "تشات جي بي تي": "ChatGPT",
    "الامبيدينج": "Embedding",
    "امبيدينج": "Embedding",
    "امبيدنج": "Embedding",
    "الفانكشنز": "Functions",
    "فانكشنز": "Functions",
    "الفانكشن": "Function",
    "فانكشن": "Function",
    "الاوتبوت": "Output",
    "الابليكيشن": "Application",
    "ابليكيشن": "Application",
    "فيكتور داتا بيز": "Vector Database",
    "فاين تيوننج": "Fine-tuning"
}


def clean_youtube_text(text):
    text = unicodedata.normalize("NFC", text)
    # إزالة المسافات الزائدة
    text = re.sub(r"[^\S\n]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    for wrong, correct in corrections.items():
        text = re.sub(rf"\b{re.escape(wrong)}\b", correct, text)

    return text.strip()


#############################################################
#Microsoft Data Cleaning

def clean_microsoft_text(text):
    text = text.replace("\r\n", "\n")
    # Split around fenced code blocks and clean only the text between them.
    code_block = r"(^[ \t]*```.*?^[ \t]*```[ \t]*$)"
    parts = re.split(code_block, text, flags=re.M | re.S)
    inline_code = r"(`[^`\n]+`)"
    image = r"!\[[^\]\n]*\]\([^\n)]*\)"
    link = r"\[([^\[\]]*)\]\([^\n)]*\)"

    for i in range(0, len(parts), 2):
        paragraph = unicodedata.normalize("NFC", parts[i])
        # إزالة الصور وروابطها
        paragraph = re.sub(inline_code + "|" + image, r"\1", paragraph)
        # الاحتفاظ بنص الرابط وإزالة عنوانه
        paragraph = re.sub(inline_code + "|" + link, r"\1\2", paragraph)
        # إزالة الأسطر الفارغة الزائدة
        parts[i] = re.sub(r"\n{3,}", "\n\n", paragraph)

    return "".join(parts).strip("\n")


###########################
#Apply Data Cleaning

cleaned_documents = []
# تنظيف البيانات حسب المصدر
for doc in all_documents:

    source_type = doc.metadata["source_type"]
    if source_type == "youtube":
        cleaned_text = clean_youtube_text(doc.page_content)
    elif source_type == "microsoft":
        cleaned_text = clean_microsoft_text(doc.page_content)
    else:
        cleaned_text = doc.page_content

    if not cleaned_text.strip():
        raise ValueError(f"Empty text after cleaning: {doc.metadata}")

    cleaned_doc = Document(
        page_content=cleaned_text,
        metadata=doc.metadata.copy()
    )

    cleaned_documents.append(cleaned_doc)


# comparsion between after and before cleaning data 
before = sum(len(doc.page_content) for doc in all_documents)
after = sum(len(doc.page_content) for doc in cleaned_documents)

print("Cleaned documents:", len(cleaned_documents))
print("Characters before:", before)
print("Characters after:", after)
print(cleaned_documents[0].metadata)
print(cleaned_documents[0].page_content[:500])


#############################################
#Saving clean Data

# تحديد مكان الحفظ
save_path = project_root / "data/processed"
save_path.mkdir(parents=True, exist_ok=True)

# تحويل Documents إلى Dictionaries
cleaned_data = []

for doc in cleaned_documents:
    data = {
        "page_content": doc.page_content,
        "metadata": doc.metadata
    }

    cleaned_data.append(data)

# حفظ البيانات بصيغة JSON
file_path = save_path / "cleaned_documents.json"

with open(file_path, "w", encoding="utf-8") as file:
    json.dump(cleaned_data, file, ensure_ascii=False, indent=4)

print("Saved:", file_path)
