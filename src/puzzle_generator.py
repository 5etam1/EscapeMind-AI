from pathlib import Path
from time import monotonic
from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.exceptions import OutputParserException
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser

from retriever import log_stage, retrieve_documents
from schemas import Room1, Room2, Room3


# Load API Key
project_root = Path(__file__).resolve().parent.parent
load_dotenv(project_root / ".env")


# LLM
client_started = monotonic()
llm = ChatGoogleGenerativeAI(
    model="gemini-3.1-flash-lite",
    thinking_level="low",
    timeout=120,
    max_retries=1  # The installed SDK counts the initial attempt.
)
log_stage("client_init", client_started)


##################################
# Room Configuration

room_settings = {

    1: {
        "schema": Room1,
        "query": "definitions and fundamental concepts",
        "instructions": """
        Generate 3 easy multiple-choice puzzles.
        Each question must have 4 different options.
        Only one option is correct.
        Use zero-based indices in correct_index (0 to 3).
        """
    },

    2: {
        "schema": Room2,
        "query": "workflows, pipelines and sequential steps",
        "instructions": """
        Generate 3 medium ordering puzzles.
        Each puzzle must have 4 distinct shuffled steps.
        Use zero-based indices in correct_order.
        Choose a process specific to the selected topic.
        The quote must support the entire sequence, not just one step.
        Do not invent an order for unrelated concepts.
        """
    },

    3: {
        "schema": Room3,
        "query": "practical applications, problems and use cases",
        "instructions": """
        Generate 3 hard scenario-based puzzles.
        Present a realistic AI problem in each scenario.
        Provide 4 different possible solutions.
        Only one solution should be correct.
        Use zero-based indices in correct_index (0 to 3).
        """
    }
}


##################################
# Prompt Engineering

prompt = ChatPromptTemplate.from_messages([
    ("system", """
You are the Game Master of EscapeMind AI,
an educational AI escape room.

The player must repair a broken AI system
by solving puzzles and unlocking rooms.

Room number: {room_number}

Room instructions:
{room_instructions}

General rules:
- Use only the provided context as educational content.
- Every puzzle must directly test {topic}. Ignore unrelated chunks.
- Mentioning {topic} in the story is not enough to make a puzzle relevant.
- Choose the supporting passage first, then write a puzzle it fully answers.
- Keep the story and explanations conversational in Egyptian Arabic.
- In every player-facing field (intro, scenario, question, options, steps,
  both hints and explanation), write ALL scientific and technical terms
  in standard English spelling. Keep concept labels entirely in English.
  Never translate terms into Arabic, transliterate them in Arabic letters,
  or pair an Arabic translation with an English term in parentheses.
  Use Egyptian Arabic for verbs and connecting words. Keep full technical
  phrases together, e.g. "إزاي الـ Vector Database بتستخدم الـ Embeddings
  عشان تلاقي أقرب Chunks؟" Use only terms relevant to the supplied context.
  Check every field before returning. Leave evidence and source IDs untouched.
- Test different concepts across the puzzles.
- Generate two progressive hints without revealing the answer.
- Explain the correct answer clearly.
- Connect the puzzles to the escape room story.
- Use a real source_chunk_id from the provided context.
- Copy one continuous excerpt from that same chunk into evidence.
- Preserve its original language, spelling, capitalization, punctuation and Markdown.
- Do not translate, paraphrase, add ellipses or combine separate excerpts.

{retry_feedback}

{format_instructions}
"""),

    ("human", """
Topic: {topic}

Retrieved Context:
{context}
""")
])


##################################
# Generate Room

class SourceValidationError(ValueError):
    pass


def validate_sources(room, documents):
    sources = {doc.metadata["chunk_id"]: doc.page_content for doc in documents}

    for puzzle in room.puzzles:
        chunk_id = puzzle.source_chunk_id
        if chunk_id not in sources:
            raise SourceValidationError(f"Chunk {chunk_id} was not retrieved")

        # Ignore differences in spaces and line breaks.
        evidence = " ".join(puzzle.evidence.split())
        text = " ".join(sources[chunk_id].split())
        if not evidence or evidence not in text:
            raise SourceValidationError(f"Evidence not found in chunk {chunk_id}")


def timed_call(stage, function, *args):
    started = monotonic()
    try:
        return function(*args)
    finally:
        log_stage(stage, started)


def generate_room(topic, room_number, weak_concepts=None):

    if room_number not in room_settings:
        raise ValueError("Invalid room number")

    settings = room_settings[room_number]
    room_instructions = settings["instructions"]

    # Retrieval
    query = f"{topic} {settings['query']}"

    if weak_concepts:
        concepts = ", ".join(weak_concepts)
        focused_query = f"{topic}: {concepts}"
        general_docs = retrieve_documents(query, k=5)
        focused_docs = retrieve_documents(focused_query, k=3)

        # Keep the first occurrence of each chunk.
        unique_docs = {}
        for doc in general_docs + focused_docs:
            chunk_id = doc.metadata["chunk_id"]
            if chunk_id not in unique_docs:
                unique_docs[chunk_id] = doc
        documents = list(unique_docs.values())

        room_instructions += (
            f"\nWeak concepts: {concepts}\n"
            "If the context supports a listed concept and it fits the topic "
            "and room type, make at least one of the three puzzles test it."
        )
    else:
        documents = retrieve_documents(query, k=8)

    if not documents:
        raise ValueError("No chunks found for this room")

    started = monotonic()
    context = "\n\n".join(
        f"Chunk ID: {doc.metadata['chunk_id']}\n"
        f"{doc.page_content}"
        for doc in documents
    )

    # Output Parser
    parser = PydanticOutputParser(
        pydantic_object=settings["schema"]
    )

    # LangChain
    inputs = {
        "topic": topic,
        "room_number": room_number,
        "room_instructions": room_instructions,
        "context": context,
        "format_instructions": parser.get_format_instructions(),
        "retry_feedback": ""
    }

    log_stage("context_and_parser_setup", started)

    # Retry once with the same chunks if the generated room is invalid.
    for attempt in range(2):
        try:
            messages = timed_call("prompt", prompt.invoke, inputs)
            reply = timed_call(f"gemini attempt={attempt + 1}", llm.invoke, messages)
            room = timed_call("parser", parser.invoke, reply)
            timed_call("source_validation", validate_sources, room, documents)
            return room
        except (OutputParserException, SourceValidationError) as error:
            if attempt == 1:
                raise

            if isinstance(error, SourceValidationError):
                inputs["retry_feedback"] = (
                    f"Previous attempt failed: {error}. Regenerate the room "
                    "using exact excerpts and matching chunk IDs."
                )
            else:
                inputs["retry_feedback"] = (
                    "Previous output failed schema validation. Regenerate the room "
                    "as valid JSON following all field and puzzle constraints."
                )


##################################
# Test

if __name__ == "__main__":
    for room_number in (2, 3):
        room = generate_room("RAG", room_number)
        print(room.model_dump_json(indent=2))
