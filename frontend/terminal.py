"""Scene geometry and the Streamlit bridge. Coordinates are percentages of the lab art."""
from pathlib import Path
from random import sample

import streamlit as st

HERE = Path(__file__).parent
# The hit areas follow the actual equipment, including when the player pans.
OBJECTS = [
    ("Server rack", 9, 45, 11, 49),
    ("Desk lamp", 22, 42, 9, 16),
    ("Notebook", 29, 49, 8, 7),
    ("Locked drawers", 23, 64, 8, 18),
    ("Brass armillary", 39, 42, 7, 13),
    ("Cooling chamber", 31, 33, 10, 13),
    ("Door lock", 53, 40, 9, 14),
    ("Dark monitor", 75, 35, 15, 18),
    ("Keyboard", 74, 48, 11, 7),
    ("Warning lamp", 85, 42, 6, 11),
    ("Clipboard", 82, 69, 11, 12),
    ("Loose paper", 93, 73, 8, 10),
]


def prepare_sites(board):
    if "sites" not in board:
        previous = st.session_state.get("last_sites", [])
        available = [i for i in range(len(OBJECTS)) if i not in previous]
        sites = sample([i for i in available if i < 6], 2)
        sites += sample([i for i in available if i >= 6], 2)
        board.update(sites=sites, seen=[])
        st.session_state.last_sites = sites


def read(name):
    return (HERE / name).read_text(encoding="utf-8")


# Keep image delivery in Streamlit's media cache, separate from the small event payload.
cinema = st.components.v2.component(
    "escape_cinema", html='<main id="escape"></main>',
    css=read("cinema.css"), js=read("icons.js") + "\n" + read("cinema.js")
)


def render(screen, image, revision, callback):
    st.html("<style>" + read("stage.css") + "</style>")
    with st.container(key=f"art-{screen['scene']}"):
        st.image(str(image), width="stretch")
    cinema(key="cinematic", data=dict(screen, rev=revision),
           on_action_change=callback, height=1)

