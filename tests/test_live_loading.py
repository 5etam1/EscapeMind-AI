"""Offline Streamlit smoke test. Run from the project root."""
import sys
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "frontend"), str(ROOT / "src")]
import live_room


# Install the fake generator inside the isolated worker before running its entry point.
FAKE = """
import sys, runpy, time, types
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).parent))
def generate_room(topic, number, weak_concepts):
    assert topic == 'Prompt Engineering'
    if sys.argv[2] == 'slow':
        time.sleep(30)
    if sys.argv[2] == 'quota':
        raise RuntimeError('429 quota secret')
    if sys.argv[2] == 'network':
        raise ConnectionError('secret')
    from room_session import DEMO, ROOM_TYPES
    return ROOM_TYPES[number].model_validate_json((DEMO / 'room1.json').read_bytes())
sys.modules['puzzle_generator'] = types.SimpleNamespace(generate_room=generate_room)
sys.modules['retriever'] = types.SimpleNamespace(get_vector_store=lambda: None)
runpy.run_path(sys.argv[1], run_name='__main__')
"""


def run_test():
    command = [sys.executable, "-B", "-c", FAKE, live_room.COMMAND[1], "slow"]
    app = AppTest.from_file(str(ROOT / "frontend/app.py"), default_timeout=15)

    def click(label):
        next(b for b in app.button if b.label == label).click().run()
        assert not app.exception

    def finish():
        job = app.session_state["game"]["request"]
        job.thread.join(8)
        assert not job.thread.is_alive()
        app.run()
        assert not app.exception

    with patch.object(live_room, "COMMAND", command), patch.dict(sys.modules, {"puzzle_generator": None}):
        app.run()
        with live_room._worker_lock:
            welcome_worker = live_room._worker
        assert welcome_worker is not None
        assert welcome_worker.stdout.peek(1).startswith(b'{"ready": true}')
        app.selectbox[0].select("Prompt Engineering").run()
        assert live_room._worker is welcome_worker
        click("Enter the Lab")
        click("Begin Mission")
        game = app.session_state["game"]
        job = game["request"]
        app.run()
        assert game["request"] is job
        assert job.process is welcome_worker
        click("Cancel")
        job.thread.join(5)
        assert job.process.poll() is not None
        assert game["error"] == live_room.ERRORS["cancelled"]
        click("Retry")
        click("Back to Menu")
        assert "game" not in app.session_state
        app.selectbox[0].select("Prompt Engineering").run()
        with patch.object(live_room, "TIMEOUT", 1):
            click("Resume Game")
            finish()
        game = app.session_state["game"]
        assert game["error"] == live_room.ERRORS["timeout"]
        for failure in ("network", "quota"):
            command[-1] = failure
            click("Retry")
            finish()
            assert game["error"] == live_room.ERRORS[failure]
        click("Pause Live · Start RAG Demo")
        click("Begin Mission")
        assert app.session_state["game"]["topic"] == "RAG"
        assert app.session_state["game"]["room_data"]
        command[-1] = "success"
        click("Back to Menu")
        click("Resume · Prompt Engineering · Live")
        finish()
        assert game["room_data"] and not game["error"]
        assert "request" not in game
        warm = live_room.RoomRequest(game)
        warm.thread.join(8)
        assert warm.room and warm.process is live_room._worker
        again = live_room.RoomRequest(game)
        again.thread.join(8)
        assert again.room and again.process is warm.process
        warm.cancel()
        assert again.process.poll() is None
        live_room.close_worker()
        print("Offline loading checks passed")


if __name__ == "__main__":
    run_test()
