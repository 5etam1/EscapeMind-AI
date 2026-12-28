"""YouTube sources for the Generative AI Internship by Tips Hindawi."""

RAG_VIDEO_ID = "g1UvUzZhB4o"
LECTURES = {
    "1xAJrym1bkQ": (1, "Understanding Transformers"),
    "_ElE59Bg7Ss": (2, "Using LLMs and Pretrained Models from Hugging Face"),
    RAG_VIDEO_ID: (3, "Retrieval-Augmented Generation (RAG) Explained"),
    "5TjGg3dFJTs": (4, "LangChain Explained"),
}


def lecture_metadata(video_id):
    """Identify the lecture by its YouTube ID, independent of file or list order."""
    number, title = LECTURES[video_id]
    return {
        "source": video_id,
        "source_type": "youtube",
        "lecture": number,
        "title": title,
        "course": "Generative AI Internship",
        "author": "Tips Hindawi",
        "video_url": f"https://youtu.be/{video_id}",
    }


def lecture_link(video_id):
    meta = lecture_metadata(video_id)
    return {
        "title": f"{meta['author']} · {meta['course']} · Lecture {meta['lecture']} — {meta['title']}",
        "url": meta["video_url"],
    }
