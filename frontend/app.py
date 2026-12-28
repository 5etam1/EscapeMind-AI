import json
import sys
from functools import lru_cache
from pathlib import Path
from time import monotonic

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT / "src", ROOT / "frontend"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from game_logic import get_learning_resource, load_chunk_metadata
from live_room import ERRORS, TIMEOUT, RoomRequest, preload
from terminal import render, OBJECTS, prepare_sites
from player_memory import get_player_memory
from report_agent import respond
from room_session import advance, answer, demo_available, get_board, load_room, new_game


TOPICS = ["Generative AI & LLMs", "Prompt Engineering", "Transformers & Attention",
          "Embeddings & Vector Databases", "RAG", "LangChain & Chains",
          "AI Agents & Tools", "Fine-tuning"]
ROOMS = ["The Archive", "Signal Vault", "Core Repair"]
IMAGES = ROOT / "assets/images"
SCENES = {
    "welcome": "ChatGPT Image Dec 27, 2026, 03_55_46 AM.png",
    1: "Brass Vault of the AI Archive-5.png",
    2: "Broken Data Lab, Four Clue Hotspots-2.png",
    3: "AI Control Center Final Exit-4.png",
    "key": "Dusk at the AI Institute-3.png",
    "victory": "Grand Sunrise Beyond the Door-1.png",
}
DEMO_CLUES = {
    "RAG Purpose and Definition": "لو المعلومة اتغيّرت امبارح، الـ Model هيجيبها منين وقت السؤال؟",
    "Knowledge Base Preprocessing": "فكّر في حجم الجزء اللي محتاج ترجّعه لما تسأل عن فقرة واحدة.",
    "RAG Frameworks": "دوّر على أدوات بتربط مراحل تطبيقات الـ LLM ببعض.",
    "RAG Query Pipeline": "عشان تقارن السؤال بالـ Documents، الاتنين محتاجين نفس نوع التمثيل.",
    "RAG-Token Mechanism": "ركّز على الخطوة اللي بتتكرر قبل ما الإجابة تكتمل.",
    "LLM Optimization Progression": "ابدأ بالتعديل اللي تقدر تجربه من غير Data إضافية أو Training.",
    "RAG Implementation Approaches (RAG-Token vs RAG-Sequence)": "الفرق في توقيت الرجوع للمستندات أثناء الكتابة.",
    "Choosing RAG vs Fine-tuning vs Prompt Engineering": "المشكلة في أسلوب الرد، ولا في المعلومات المتاحة للـ Model؟",
    "RAG Response Evaluation Metrics": "الرد ممكن يكون مكتوب كويس، ومع ذلك ما يجاوبش على السؤال.",
}

st.set_page_config(page_title="EscapeMind AI", page_icon="🗝️")
session = st.session_state


session.setdefault("saves", {})


@lru_cache(maxsize=32)
def lesson_title(number, fallback):
    path = ROOT / f"data/raw/microsoft/lesson_{number}.json"
    if path.is_file():
        content = json.loads(path.read_text(encoding="utf-8"))["page_content"]
        for line in content.splitlines():
            if line.startswith("# "):
                return line[2:].strip()
    return fallback


def source(chunk_id):
    resource = get_learning_resource(chunk_id)
    if not resource or not resource.get("url"):
        return None
    meta = load_chunk_metadata()[chunk_id]
    if meta["source_type"] == "youtube":
        label = f"YouTube · Lecture {meta['lecture']}"
    else:
        number = meta["lesson"]
        title = lesson_title(number, resource["title"])
        label = f"Microsoft · {number:02} · {title}"
    return label, resource["url"]


def retry(game):
    game["error"] = None


def pause_live(game):
    menu(game)
    if ("RAG", "Demo") in session.saves:
        resume(("RAG", "Demo"))
    else:
        session.briefing = ("RAG", "Demo")


def resume(slot):
    session.game = session.saves.pop(slot)
    if session.game["mode"] == "Live":
        retry(session.game)


def cancel_loading(game):
    request = game.pop("request", None)
    if request:
        request.cancel()
        game["error"] = ERRORS["cancelled"]


def menu(game):
    cancel_loading(game)
    session.last_slot = (game["topic"], game["mode"])
    session.saves[session.last_slot] = game
    session.pop("game", None)


# A single Streamlit component keeps the scene, controls and inventory together.
# No answer key or locked assistance is sent to the client.

session.setdefault("revision", 0)


def resource(chunk):
    item = source(chunk)
    return dict(title=item[0], url=item[1]) if item else None


def act():
    event = session.cinematic.get("action")
    if not event or event.get("rev") != session.revision:
        return
    session.revision += 1
    op, value = event["op"], event.get("value")
    game = session.get("game")
    if not game:
        if op == "menu":
            session.pop("briefing", None)
        elif op == "begin" and "briefing" in session:
            session.game = new_game(*session.pop("briefing"))
        elif op in ("brief", "restart", "resume"):
            slot = tuple(value)
            if slot[0] not in TOPICS or slot[1] not in ("Demo", "Live"):
                return
            if slot[1] == "Demo" and not demo_available(slot[0]):
                return
            session.last_slot = slot
            if op == "resume" and slot in session.saves:
                resume(slot)
            elif op == "restart" or slot not in session.saves:
                session.saves.pop(slot, None)
                session.briefing = slot
        return

    if op == "tutor":
        if (game["completed"] and not game["feedback"] and isinstance(value, str)
                and 0 < len(value.strip()) <= 600):
            report = play(game)
            turns = game.setdefault("conversation_history", [])
            reply = respond(report, turns, value.strip())
            turns.extend([dict(role="user", content=value.strip()), reply])
    elif op == "menu":
        menu(game)
    elif op == "restart":
        cancel_loading(game)
        session.briefing = (game["topic"], game["mode"])
        session.pop("game")
    elif op == "again" and game["completed"]:
        session.last_slot = (game["topic"], game["mode"])
        session.briefing = session.last_slot
        session.pop("game")
    elif op == "retry":
        retry(game)
    elif op == "cancel":
        cancel_loading(game)
    elif op == "demo" and game["error"]:
        pause_live(game)
    elif op == "continue":
        advance(game)
    elif game["room_data"] and "points" not in (game["feedback"] or {}):
        if op == "answer":
            answer(game, (len(game["history"]), game["attempts"]), value)
            if "points" in (game["feedback"] or {}) and game["history"][-1]["wrong_answers"]:
                game.setdefault("review_notes", {})[len(game["history"]) - 1] = game["feedback"].get("message")
        elif op == "inspect" and game["current_room"] == 2 and value in range(len(OBJECTS)):
            board = get_board(game)
            board["last"] = value
            if value not in board["seen"]:
                board["seen"].append(value)
                if value in board["sites"]:
                    board["found"].append(board["slots"][board["sites"].index(value)])
        elif op == "order" and game["current_room"] == 2:
            board = get_board(game)
            if len(set(value)) == len(value) and set(value) <= set(board["found"]):
                board["order"] = value


@st.fragment(run_every=0.5)
def monitor(game, request):
    if game.get("request") is request and not request.thread.is_alive():
        game.pop("request")
        game["room_data"] = request.room
        game["error"] = ERRORS.get(request.error)
        st.rerun()


def ensure_room(game):
    if not game["room_data"] and not game["error"]:
        try:
            if game["mode"] == "Demo":
                load_room(game)
            elif "request" not in game:
                game["request"] = RoomRequest(game)
        except (OSError, ValueError):
            game["error"] = ERRORS["failed"]
    if "request" in game:
        monitor(game, game["request"])


def summary(game):
    history = game["history"]
    memory = get_player_memory(game)
    rooms = []
    for number, name in enumerate(ROOMS, 1):
        solved = [item for item in history if item["room"] == number]
        if solved:
            rooms.append(dict(name=name, puzzles=len(solved),
                              score=sum(item["points"] for item in solved)))

    review = memory["weak_concepts"] + memory["practice_concepts"]
    links = {}
    for concept in review:
        sources = {}
        for item in history:
            if item["concept"] == concept:
                link = resource(item["source_chunk_id"])
                if link:
                    sources[link["url"]] = link
        links[concept] = list(sources.values())

    # Lecture 1 covers RAG with LangChain. Keep it separate from puzzle sources.
    lecture = None
    if review and game["topic"] == "RAG":
        lecture = next((resource(cid) for cid, meta in load_chunk_metadata().items()
                        if meta["source_type"] == "youtube" and meta["lecture"] == 1), None)
        if lecture and any(lecture in sources for sources in links.values()):
            lecture = None
    return dict(memory=memory, links=links, lecture=lecture, rooms=rooms,
                percentage=round(game["score"] * 100 / 90, 1), hints=game["hints_used"],
                mistakes=sum(len(item["wrong_answers"]) for item in history))


def play(game):
    result = game["feedback"] or {}
    solved = len(game["history"])
    number = min(3, (solved - int("points" in result)) // 3 + 1)
    view = dict(scene=number, room=number, name=ROOMS[number - 1], solved=solved,
                topic=game["topic"], mode=game["mode"], keys=game["keys"], score=game["score"])
    if "points" in result:
        if result["status"] != "correct":
            view["scene"] = "key"
        return dict(view, page="feedback", points=result["points"],
                    correct=game["history"][-1]["correct_answer"], explanation=result.get("message"),
                    resource=resource(result["source_chunk_id"]))
    if game["completed"]:
        missed = [dict(room=h["room"], number=h["puzzle"] + 1, concept=h["concept"],
                       question=h["question"], answer=h["correct_answer"],
                       explanation=game.get("review_notes", {}).get(i))
                  for i, h in enumerate(game["history"]) if h["wrong_answers"]]
        return dict(view, page="victory", scene="victory", missed=missed,
                    turns=game.get("conversation_history", []), **summary(game))
    ensure_room(game)
    if game["error"]:
        return dict(view, page="error", error=game["error"], live=game["mode"] == "Live")
    if "request" in game:
        job = game["request"]
        return dict(view, page="loading", elapsed=int(monotonic() - job.started), limit=TIMEOUT)

    room = game["room_data"]
    puzzle = room.puzzles[game["current_puzzle"]]
    attempts = game["attempts"]
    hints = []
    if attempts:
        clue = DEMO_CLUES.get(puzzle.concept, puzzle.hint_1) if game["mode"] == "Demo" else puzzle.hint_1
        hints.append(clue)
    if attempts >= 2:
        hints.append(puzzle.hint_2)
    view.update(page="puzzle", intro=room.room_intro, question=puzzle.question,
                attempts=attempts, points=result.get("remaining_points", 10), hints=hints,
                previous=game["wrong_answers"][-1] if attempts else None,
                resource=resource(puzzle.source_chunk_id) if attempts >= 3 else None,
                explanation=puzzle.explanation if attempts >= 4 else None)
    if number == 2:
        board = get_board(game)
        prepare_sites(board)
        pieces = [dict(id=i, text=puzzle.steps[i]) for i in board["found"]]
        view.update(objects=OBJECTS, seen=board["seen"], last=board.get("last"),
                    hits=[i for i in board["seen"] if i in board["sites"]],
                    pieces=pieces, order=board["order"])
    else:
        view.update(options=puzzle.options, scenario=getattr(puzzle, "scenario", None))
    return view


if "game" in session:
    screen = play(session.game)
elif "briefing" in session:
    screen = dict(page="briefing", scene="welcome", slot=session.briefing)
else:
    preload()
    screen = dict(page="welcome", scene="welcome", topics=TOPICS,
                  demo=[topic for topic in TOPICS if demo_available(topic)],
                  slot=session.get("last_slot", ("RAG", "Demo")),
                  saves=[dict(slot=slot, solved=len(game["history"]), keys=game["keys"],
                              score=game["score"]) for slot, game in session.saves.items()])

render(screen, IMAGES / SCENES[screen["scene"]], session.revision, act)

