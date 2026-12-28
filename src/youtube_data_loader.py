# ==========================================
# 1. Import Libraries
# ==========================================
# Use JSON for storage and LangChain for transcript documents.
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from langchain_community.document_loaders import YoutubeLoader
from langchain_core.documents import Document

from lectures import LECTURES, lecture_metadata


# ==========================================
# 2. YouTube Video URLs
# ==========================================
# Generative AI Internship by Tips Hindawi. Lecture numbers come from video IDs.
video_urls = [lecture_metadata(video_id)["video_url"] for video_id in LECTURES]


# ==========================================
# 3. Data Loading and Metadata
# ==========================================
# Read saved lectures first and download only missing transcripts.
def load_lectures(urls, save_path=None, download_missing=False):
    """بتاخد روابط المحاضرات وبترجع قائمة واحدة بكل الـ Documents اللي اتحمّلت."""
    all_documents = []

    for url in urls:
        parsed = urlparse(url)
        video_id = parse_qs(parsed.query).get("v", [parsed.path.split("/")[-1]])[0]
        metadata = lecture_metadata(video_id)
        lecture_number = metadata["lecture"]
        # Without a local folder, load_lectures(urls) reads directly from YouTube.
        if save_path is not None:
            file_path = save_path / f"lecture_{lecture_number}.json"
            if file_path.exists():
                with open(file_path, encoding="utf-8") as file:
                    data = json.load(file)
                if data["metadata"]["source"] != video_id:
                    raise ValueError(f"Unexpected video ID in {file_path}")
                data["metadata"].update(metadata)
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
            if doc.metadata.get("source", video_id) != video_id:
                raise ValueError(f"Unexpected video ID for {url}")
            doc.metadata.update(metadata)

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
