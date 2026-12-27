from pathlib import Path
from random import sample

from game_logic import ROOM_TYPES, create_game_state, get_current_room, submit_answer


DEMO = Path(__file__).resolve().parents[1] / "data/demo/rag"


def demo_available(topic):
    return topic == "RAG" and all(
        (DEMO / f"room{i}.json").is_file() for i in ROOM_TYPES
    )


def new_game(topic, mode):
    state = create_game_state(topic)
    state.update(mode=mode, feedback=None, error=None, board=None)
    return state


def load_room(state):
    if state["completed"]:
        return None
    if state["mode"] == "Demo" and state["room_data"] is None:
        if not demo_available(state["topic"]):
            raise ValueError("Demo unavailable")
        number = state["current_room"]
        path = DEMO / f"room{number}.json"
        state["room_data"] = ROOM_TYPES[number].model_validate_json(path.read_bytes())

    # الـ Demo بيدخل بنفس الـ cache قبل أي import لـ Gemini
    return get_current_room(state)


def get_board(state):
    if state["board"] is None:
        state["board"] = {
            "slots": sample(range(4), 4),
            "found": [],
            "order": []
        }
    return state["board"]


def answer(state, token, value):
    # تجاهل أي click قديم أو مكرر
    if ("points" in (state["feedback"] or {}) or state["completed"]
            or token != (len(state["history"]), state["attempts"])):
        return
    if state["current_room"] == 2 and len(get_board(state)["found"]) != 4:
        return
    result = submit_answer(state, state["room_data"], value)
    if "points" in result or "remaining_points" in result:
        state["feedback"] = result


def advance(state):
    if "points" in (state["feedback"] or {}):
        state["board"] = None
        state["feedback"] = None
