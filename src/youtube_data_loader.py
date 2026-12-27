# ==========================================
# 1. Import Libraries
# ==========================================
# Use JSON for storage and LangChain for transcript documents.
import json
from pathlib import Path

from langchain_community.document_loaders import YoutubeLoader
from langchain_core.documents import Document


# ==========================================
# 2. YouTube Video URLs
# ==========================================
# The order of the URLs determines the lecture numbers.
video_urls = [
    "https://www.youtube.com/watch?v=5TjGg3dFJTs",  # Lecture 1 - Understanding Transformers
    "https://www.youtube.com/watch?v=g1UvUzZhB4o",  # Lecture 2 - Using LLMs and Pretrained Models from Hugging Face
    "https://www.youtube.com/watch?v=_ElE59Bg7Ss",  # Lecture 3 - Retrieval-Augmented Generation (RAG)
    "https://www.youtube.com/watch?v=1xAJrym1bkQ",  # Lecture 4 - LangChain
]


# ==========================================
# 3. Data Loading and Metadata
# ==========================================
# Read saved lectures first and download only missing transcripts.
def load_lectures(urls, save_path=None, download_missing=False):
    """بتاخد روابط المحاضرات وبترجع قائمة واحدة بكل الـ Documents اللي اتحمّلت."""
    all_documents = []

    # رقم المحاضرة حسب ترتيب الرابط، حتى لو محاضرة قبلها فشل تحميلها.
    for lecture_number, url in enumerate(urls, start=1):
        # Without a local folder, load_lectures(urls) reads directly from YouTube.
        if save_path is not None:
            file_path = save_path / f"lecture_{lecture_number}.json"
            if file_path.exists():
                with open(file_path, encoding="utf-8") as file:
                    data = json.load(file)
                all_documents.append(
                    Document(page_content=data["page_content"], metadata=data["metadata"])
                )
                print(f"Loaded locally: {file_path.name}")
                continue

            if not download_missing:
                print(f"Missing local file: {file_path.name}")
                continue

        try:
            loader = YoutubeLoader.from_youtube_url(
                url,
                add_video_info=False,  # بنحمّل الـ Transcript من غير معلومات إضافية زي عنوان الفيديو واسم القناة
                language=["ar", "en"],  # بندوّر على العربي الأول، وبعده الإنجليزي
            )
            lecture_docs = loader.load()
        except Exception as error:
            print(f"Lecture {lecture_number} failed ({url}): {error}")
            continue

        if not lecture_docs:
            print(f"Lecture {lecture_number}: No transcript found for {url}")
            continue

        # Add metadata to each new transcript.
        # بنضيف بيانات لكل Document وبنحتفظ بالـ source الأصلي من YouTube.
        for doc in lecture_docs:
            doc.metadata["lecture"] = lecture_number
            doc.metadata["source_type"] = "youtube"
            doc.metadata["video_url"] = url

        # extend بتضيف عناصر القائمة واحدة واحدة، عشان ما نعملش قائمة جوه قائمة.
        all_documents.extend(lecture_docs)
        print(f"Lecture {lecture_number}: {len(lecture_docs)} documents loaded")

    return all_documents


# Find the project folder in a script or an interactive session.
if "__file__" in globals():
    project_root = Path(__file__).resolve().parent.parent
else:
    project_root = Path.cwd()
    if project_root.name == "src":
        project_root = project_root.parent

save_path = project_root / "data" / "raw" / "youtube"
if __name__ == "__main__":
    all_documents = load_lectures(video_urls, save_path, download_missing=True)


# ==========================================
# 4. Data Inspection
# ==========================================
# Preview the text and check each transcript length.
if __name__ == "__main__":
    print(f"Total documents: {len(all_documents)}")

    for doc in all_documents:
        print("\n" + "=" * 50)
        print(doc.metadata)
        # بنعرض أول 300 حرف، لكن بنحسب طول النص بالكامل.
        print("Preview:", doc.page_content[:300])
        print("Characters:", len(doc.page_content))


# ==========================================
# 5. Saving Raw Data as JSON
# ==========================================
# Save only new transcripts and keep existing files unchanged.
def save_lectures(all_documents, save_path):
    for doc in all_documents:
        data = {
            "page_content": doc.page_content,
            "metadata": doc.metadata,
        }

        lecture_number = doc.metadata["lecture"]
        file_path = save_path / f"lecture_{lecture_number}.json"

        if file_path.exists():
            print(f"Already saved: {file_path.name}")
            continue

        with open(file_path, "x", encoding="utf-8") as file:
            # Keep Arabic text readable in the JSON file.
            json.dump(data, file, ensure_ascii=False, indent=4)

        print(f"Saved: {file_path}")


if __name__ == "__main__":
    save_lectures(all_documents, save_path)
