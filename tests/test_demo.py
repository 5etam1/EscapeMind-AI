import sys
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "frontend")]
from game_logic import get_learning_resource, submit_answer
from room_session import answer


def click(label):
    next(b for b in app.button if b.label == label).click().run()
    assert not app.exception, label


def run_game(errors):
    click("Enter the Lab")
    assert "game" not in app.session_state
    click("Begin Mission")
    game = app.session_state["game"]
    for i, mistakes in enumerate(errors):
        room = game["room_data"]
        assert game["current_room"] == i // 3 + 1 and game["keys"] == i // 3
        assert game["current_puzzle"] == i % 3
        puzzle = room.puzzles[i % 3]
        app.run()
        assert game["room_data"] is room
        if 3 <= i < 6:
            assert submit_answer(game, room, [0, 0, 2, 3])["status"] == "invalid_answer"
            for j in range(4):
                click(f"Search site {j + 1}")
                assert len(game["board"]["found"]) == j + 1
                if j == 1 and mistakes:
                    sites = game["board"]["sites"].copy()
                    round_trip(game)
                    assert game["board"]["sites"] == sites
            order = puzzle.correct_order
            for attempt in range(mistakes + 1):
                if attempt:
                    click("Clear order")
                for index in order[::-1] if attempt < mistakes else order:
                    click(puzzle.steps[index])
                    assert game["board"]["order"][-1] == index
                click("Check pipeline")
                if attempt < mistakes:
                    check_attempt(game, i, attempt)
        else:
            for attempt in range(mistakes):
                click(puzzle.options[(puzzle.correct_index + 1) % 4])
                result = game["feedback"]
                assert result["status"] == ["hint", "hint", "resource", "explanation"][attempt]
                assert result["remaining_points"] == max(7 - 3 * attempt, 0)
                if attempt == 2:
                    assert result["resource"] == get_learning_resource(puzzle.source_chunk_id)
                    assert result["resource"]["url"].startswith("https://")
                check_attempt(game, i, attempt)
                if i == 0 and attempt == 0:
                    round_trip(game)
                    assert game["attempts"] == 1 and game["feedback"]["remaining_points"] == 7
            click(puzzle.options[puzzle.correct_index])
        assert game["feedback"]["points"] == max(10 - 3 * mistakes, 0)
        assert len(game["history"]) == i + 1
        if i == 2 and any(errors):
            round_trip(game)
        click("Continue")
        answer(game, (i, mistakes), 0)
        assert game["feedback"] is None
    assert game["completed"] and game["keys"] == 3
    assert game["hints_used"] == sum(min(2, e) for e in errors)
    assert game["score"] == sum(max(10 - 3 * e, 0) for e in errors)
    assert any(f"Mistakes {sum(errors)}" in m.value for m in app.markdown)
    assert app.get("link_button")
    assert len(app.get("link_button")) == 2
    print("Report:", game["score"], game["keys"], game["hints_used"])
    if any(errors):
        round_trip(game)
    click("Play Again")
    assert "game" not in app.session_state


def round_trip(game):
    click("Back to Menu")
    assert "game" not in app.session_state
    click("Resume Game")
    assert app.session_state["game"] is game


def check_attempt(game, i, attempt):
    result = game["feedback"]
    assert result["remaining_points"] == [7, 4, 1, 0][attempt]
    answer(game, (i, attempt), 0)
    app.run()
    assert game["attempts"] == attempt + 1
    assert len(app.get("link_button")) == int(attempt >= 2)
    assert len(app.get("popover")) == [1, 2, 2, 3][attempt]


if __name__ == "__main__":
    with patch.dict(sys.modules, {"puzzle_generator": None}), patch("live_room.preload"):
        app = AppTest.from_file(str(ROOT / "frontend/app.py"), default_timeout=15).run()
        click("How to Play")
        click("Close")
        click("Enter the Lab")
        click("Back to Menu")
        click("Enter the Lab")
        click("Begin Mission")
        game = app.session_state["game"]
        puzzle = game["room_data"].puzzles[0]
        click(puzzle.options[(puzzle.correct_index + 1) % 4])
        click("How to Play")
        click("Close")
        click("Restart Game")
        click("Keep Progress")
        assert game["attempts"] == 1
        click("Restart Game")
        click("Confirm Restart")
        assert "game" not in app.session_state and not app.session_state["saves"]
        click("Back to Menu")
        run_game([4, 1, 0, 4, 0, 0, 4, 0, 0])
        run_game([0] * 9)
