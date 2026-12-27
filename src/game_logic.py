import json
from pathlib import Path
from functools import lru_cache

from player_memory import get_player_memory
from schemas import OrderingPuzzle, Room1, Room2, Room3


ROOM_TYPES = {1: Room1, 2: Room2, 3: Room3}


# Game State - الحالة الأولية للعبة
def create_game_state(topic):

    return {
        "topic": topic,
        "current_room": 1,
        "room_data": None,
        "current_puzzle": 0,
        "score": 0,
        "attempts": 0,
        "hints_used": 0,
        "keys": 0,
        "wrong_answers": [],
        "history": [],
        "completed": False
    }


# Keep the same puzzles until the player finishes the room.
def get_current_room(state):
    if state["completed"]:
        return None

    if state["room_data"] is None:
        from puzzle_generator import generate_room

        memory = get_player_memory(state)
        focus_concepts = (
            memory["weak_concepts"]
            + memory["practice_concepts"]
        )[:3]
        room = generate_room(
            state["topic"],
            state["current_room"],
            weak_concepts=focus_concepts
        )
        if not isinstance(room, ROOM_TYPES[state["current_room"]]):
            raise ValueError("Generated room does not match the current room")
        state["room_data"] = room

    return state["room_data"]


# Answer Validation - التأكد من الإجابة
def check_answer(puzzle, user_answer):

    # لو السؤال Ordering
    if isinstance(puzzle, OrderingPuzzle):

        return user_answer == puzzle.correct_order

    # لو السؤال MCQ أو Scenario
    else:

        return user_answer == puzzle.correct_index


# Load Chunk Metadata
@lru_cache(maxsize=1)
def load_chunk_metadata():

    project_root = Path(__file__).resolve().parent.parent

    file_path = project_root / "data/processed/chunks.json"

    with open(file_path, "r", encoding="utf-8") as file:
        chunks = json.load(file)

    metadata_index = {}

    # ربط كل Chunk ID بالـ Metadata بتاعته
    for chunk in chunks:

        metadata = chunk["metadata"]

        metadata_index[metadata["chunk_id"]] = metadata

    return metadata_index


# Learning Resources - استخراج رابط المحاضرة
def get_learning_resource(chunk_id):

    metadata_index = load_chunk_metadata()

    metadata = metadata_index.get(chunk_id)

    # لو الـ Chunk مش موجود
    if metadata is None:
        return None

    # YouTube Source
    if metadata["source_type"] == "youtube":

        return {
            "title": f"Course Lecture {metadata['lecture']}",
            "url": metadata["video_url"],
            "source_type": "youtube"
        }

    # Microsoft Source
    elif metadata["source_type"] == "microsoft":

        # تحويل Raw Link لرابط صفحة الدرس
        url = metadata["source"].replace(
            "https://raw.githubusercontent.com/microsoft/generative-ai-for-beginners/main/",
            "https://github.com/microsoft/generative-ai-for-beginners/blob/main/"
        )

        return {
            "title": metadata["topic"],
            "url": url,
            "source_type": "microsoft"
        }


# Submit Answer - التعامل مع إجابة اللاعب
def submit_answer(state, room, user_answer):

    # التأكد إن اللعبة لسه شغالة
    if state["completed"]:
        return {"status": "game_completed"}

    # Reject a locked room or a different set of puzzles.
    if not isinstance(room, ROOM_TYPES[state["current_room"]]):
        return {"status": "wrong_room"}
    if state["room_data"] is not None and room != state["room_data"]:
        return {"status": "wrong_room"}

    # تحديد اللغز الحالي
    puzzle = room.puzzles[state["current_puzzle"]]

    # An incomplete selection should not cost an attempt.
    if isinstance(puzzle, OrderingPuzzle):
        if (not isinstance(user_answer, list)
                or not all(type(i) is int for i in user_answer)
                or sorted(user_answer) != [0, 1, 2, 3]):
            return {"status": "invalid_answer"}
        answer_text = [puzzle.steps[i] for i in user_answer]
    else:
        if type(user_answer) is not int or user_answer not in range(4):
            return {"status": "invalid_answer"}
        answer_text = puzzle.options[user_answer]

    if state["room_data"] is None:
        state["room_data"] = room

    # زيادة عدد المحاولات
    state["attempts"] += 1
    attempts = state["attempts"]


    # Wrong Answer
    if not check_answer(puzzle, user_answer):
        state["wrong_answers"].append(answer_text)

        # Available points after wrong answer
        remaining_points = max(10 - attempts * 3, 0)

        # First Hint
        if attempts == 1:

            state["hints_used"] += 1

            return {
                "status": "hint",
                "message": puzzle.hint_1,
                "remaining_points": remaining_points
            }

        # Second Hint
        elif attempts == 2:

            state["hints_used"] += 1

            return {
                "status": "hint",
                "message": puzzle.hint_2,
                "remaining_points": remaining_points
            }

        # Show Learning Resource
        elif attempts == 3:

            return {
                "status": "resource",
                "source_chunk_id": puzzle.source_chunk_id,
                "resource": get_learning_resource(
                    puzzle.source_chunk_id
                ),
                "remaining_points": remaining_points
            }

        # Show Explanation
        else:

            return {
                "status": "explanation",
                "message": puzzle.explanation,
                "remaining_points": remaining_points
            }


    # Correct Answer - حساب النقاط
    points = max(10 - (attempts - 1) * 3, 0)

    state["score"] += points


    # Player History - حفظ أداء اللاعب
    state["history"].append({
        "room": state["current_room"],
        "puzzle": state["current_puzzle"],
        "concept": puzzle.concept,
        "question": puzzle.question,
        "wrong_answers": state["wrong_answers"],
        "correct_answer": answer_text,
        "attempts": attempts,
        "points": points,
        "source_chunk_id": puzzle.source_chunk_id
    })

    # Reset attempts for next puzzle
    state["attempts"] = 0
    state["wrong_answers"] = []

    status = "correct"


    # Room Progression - التنقل بين الغرف
    if state["current_puzzle"] == len(room.puzzles) - 1:

        # اللاعب خلص كل ألغاز الغرفة
        state["keys"] += 1
        state["room_data"] = None

        # Last Room
        if state["current_room"] == 3:

            state["completed"] = True
            status = "game_completed"

        # Unlock Next Room
        else:

            state["current_room"] += 1
            state["current_puzzle"] = 0
            status = "room_unlocked"

    else:

        # Move to Next Puzzle
        state["current_puzzle"] += 1


    # Return Feedback
    return {
        "status": status,
        "points": points,
        "message": puzzle.explanation,
        "source_chunk_id": puzzle.source_chunk_id
    }


# Test
if __name__ == "__main__":

    print(create_game_state("RAG"))

    print(get_learning_resource(343))
