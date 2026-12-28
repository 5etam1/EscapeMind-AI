"""Offline EscapeMind mission audit with opt-in SMTP delivery."""
import argparse
import hashlib
import json
import os
import smtplib
import sqlite3
import ssl
import sys
import tempfile
from contextlib import closing
from email.message import EmailMessage
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "out"
INDEX = ROOT / "data/processed/chunks.json"
ROOM_NAMES = {"1": "The Archive", "2": "Signal Vault", "3": "Core Repair"}


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def chunk_ids(path):
    try:
        rows = read_json(path)
    except (OSError, ValueError):
        return set(), "Unavailable or unreadable"
    if isinstance(rows, dict):
        rows = rows.get("records", rows.get("chunks", rows.get("data", rows)))
    if isinstance(rows, dict):
        rows = [rows] if "metadata" in rows or "chunk_id" in rows else list(rows.values())
    ids = set()
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, dict):
                meta = row.get("metadata")
                cid = meta.get("chunk_id") if isinstance(meta, dict) else None
                cid = row.get("chunk_id") if cid is None else cid
                if type(cid) in (str, int) and str(cid).strip():
                    ids.add(str(cid).strip())
    return ids, "Loaded" if ids else "No usable IDs"


def ratio(value, total):
    return round(100 * value / total, 1) if value is not None and total else None


def audit(data, index):
    if not isinstance(data, dict):
        raise ValueError("Expected a report object")
    report = {**data, **(data.get("report") or {})}
    history = report.get("history")
    if not isinstance(history, list) or not all(isinstance(h, dict) for h in history):
        raise ValueError("Expected a history array of solved puzzles")
    session = report.get("session_id")
    if session is None or not str(session).strip():
        session = report.get("start") or "sha256-" + digest(json.dumps(data, sort_keys=True))
    ids, index_status = chunk_ids(index)
    items, counts, points = [], [], {}
    notes = []
    for i, h in enumerate(history, 1):
        room = str(h.get("room", "Unknown"))
        wrong = h.get("wrong_answers")
        n = len(wrong) if isinstance(wrong, list) else None
        if n is None and type(h.get("attempts")) is int and h["attempts"] >= 1:
            n = h["attempts"] - 1
        counts.append(n)
        points.setdefault(room, []).append(h.get("points"))
        cid = h.get("source_chunk_id")
        matched = type(cid) in (int, str) and str(cid).strip() in ids
        items.append(dict(item=i, room=room, concept=h.get("concept"), points=h.get("points"),
                          wrong_attempts=n, source_chunk_id=cid,
                          reference="ID matched" if matched else "Unverified"))

    rooms = {}
    for i, r in enumerate(report.get("rooms") or [], 1):
        if isinstance(r, dict):
            rooms[str(r.get("number", i))] = r
    ranking = []
    for number in sorted(set(points) | set(rooms)):
        room = rooms.get(number, {})
        values = points.get(number, [])
        total = room.get("score")
        if total is None and values and None not in values:
            total = sum(values)
        ranking.append(dict(room=number, name=room.get("name") or ROOM_NAMES.get(number, "Room " + number),
                            score=total))
    ranking.sort(key=lambda r: (r["score"] is None, r["score"]))
    score = report.get("score")
    if ranking and all(r["score"] is not None for r in ranking):
        computed = sum(r["score"] for r in ranking)
        if score is None:
            score = computed
        elif computed != score:
            notes.append("Room totals differ from the recorded score.")
    maximum = report.get("max_score", 90)
    if not isinstance(maximum, (int, float)) or maximum <= 0:
        raise ValueError("Expected positive max_score")
    solved = report.get("solved", len(history))
    if solved != len(history):
        notes.append("History length differs from solved count. Coverage uses supplied history only.")
    known = None not in counts and solved == len(history)
    if not known:
        notes.append("Incomplete attempt history. Missing breakdowns are unavailable.")
    mistakes = sum(counts) if known else report.get("mistakes")
    missed = sum(n > 0 for n in counts) if known else None
    matched = sum(p["reference"] == "ID matched" for p in items)
    memory = report.get("memory") or {}
    return dict(session_id=str(session), topic=report.get("topic"), mode=report.get("mode"),
                score=score, max_score=maximum, percentage=ratio(score, maximum), solved=solved,
                keys=report.get("keys"), hints=report.get("hints_used", report.get("hints")),
                mistakes=mistakes, missed_count=missed, gap=mistakes - missed if known else None,
                single_error_puzzles=counts.count(1) if known else None,
                repeated_error_puzzles=sum(n > 1 for n in counts) if known else None,
                room_ranking=ranking, memory={k: memory.get(k + "_concepts", memory.get(k))
                                             for k in ("strong", "practice", "weak")},
                grounding=dict(index=index_status, matched=matched, total=len(items),
                               unverified=len(items) - matched, coverage_pct=ratio(matched, len(items))),
                items=items, notes=notes)


def show(value):
    return "—" if value is None else escape(str(value))


def table(headers, rows):
    head = "".join(f'<th align="left">{show(h)}</th>' for h in headers)
    body = "".join("<tr>" + "".join(f'<td dir="auto">{show(v)}</td>' for v in row) + "</tr>"
                   for row in rows)
    return f'<table width="100%" cellpadding="7" cellspacing="0"><tr>{head}</tr>{body}</table>'


def render(a):
    g = a["grounding"]
    metrics = table(["Solved", "Wrong attempts", "Missed puzzles", "Extra attempts", "Single", "Repeated"],
                    [[a[k] for k in ("solved", "mistakes", "missed_count", "gap",
                                     "single_error_puzzles", "repeated_error_puzzles")]])
    rooms = table(["Room", "Points"], [(r["name"], r["score"]) for r in a["room_ranking"]])
    memory = table(["Recorded category", "Concepts"],
                   [(k.title(), None if v is None else " · ".join(map(str, v)) or "None listed")
                    for k, v in a["memory"].items()])
    sources = table(["#", "Room", "Concept", "Errors", "Chunk", "Reference"],
                    [[p[k] for k in ("item", "room", "concept", "wrong_attempts", "source_chunk_id", "reference")]
                     for p in a["items"]])
    notes = "".join(f"<p>{show(note)}</p>" for note in a["notes"])
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>EscapeMind | Mission audit</title>
<style>body{{background:#edf3f2;color:#142e36;font:15px/1.5 Arial,sans-serif}}
main{{max-width:820px;margin:auto;background:white;padding:24px}}th{{background:#dbece8}}
td{{border-bottom:1px solid #dae4e6;overflow-wrap:anywhere}}h2{{color:#116b63;font-size:18px}}</style>
<main><header style="background:#102e39;color:white;padding:20px">
<b style="color:#efcc88">ESCAPEMIND AI &nbsp; / &nbsp; MISSION AUDIT</b>
<h1>{show(a['score'])}/{show(a['max_score'])} &nbsp; {show(a['percentage'])}%</h1>
{show(a['input_file'])} · Session {show(a['session_id'])}</header>
{notes}<h2>Attempt breakdown</h2>{metrics}
<p>Extra attempts count errors after the first mistake on each puzzle.
Single and repeated count puzzles with one and multiple errors.</p>
<h2>Rooms · lowest to highest score</h2>{rooms}
<h2>Recorded memory</h2>{memory}
<h2>Reference coverage · {g['matched']}/{g['total']} ({show(g['coverage_pct'])}%)</h2>
<p>Index: {show(g['index'])}. A match confirms the chunk ID only. Excerpts and factual accuracy are unchecked.</p>
{sources}<p>— indicates unavailable data. Results describe this recorded session.</p></main></html>"""


def save(path, text):
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=OUT, delete=False) as tmp:
        tmp.write(text)
    Path(tmp.name).replace(path)


def dispatch(db, sid, html, send):
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, status TEXT NOT NULL)")
        db.execute("INSERT OR IGNORE INTO sessions VALUES (?, 'local')", (sid,))
    state = db.execute("SELECT status FROM sessions WHERE id=?", (sid,)).fetchone()[0]
    if state != "local":
        return f"Skipped: session already {state}. No duplicate send."
    if not send:
        return "Local only. SMTP disabled without --send."
    names = ("MENTOR_EMAIL", "SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASS")
    if not all(os.getenv(k) for k in names):
        return "Local only. SMTP configuration incomplete."
    recipient, host, port, user, password = (os.environ[k] for k in names)
    # Commit a reservation before contacting SMTP to prevent concurrent sends.
    with db:
        if not db.execute("UPDATE sessions SET status='pending' WHERE id=? AND status='local'", (sid,)).rowcount:
            return "Skipped: session already claimed."
    try:
        msg = EmailMessage()
        msg["Subject"] = "EscapeMind AI | Recorded mission audit"
        msg["From"], msg["To"] = user, recipient
        msg.set_content("EscapeMind mission audit. Open the HTML version for details.")
        msg.add_alternative(html, subtype="html")
        tls = ssl.create_default_context()
        if int(port) == 465:
            client = smtplib.SMTP_SSL(host, 465, timeout=12, context=tls)
        else:
            client = smtplib.SMTP(host, int(port), timeout=12)
        with client:
            if int(port) != 465:
                client.starttls(context=tls)
            client.login(user, password)
            state = "pending"
            client.send_message(msg)
            state = "sent"
    except (OSError, ValueError, OverflowError) as exc:
        if isinstance(exc, (smtplib.SMTPRecipientsRefused, smtplib.SMTPSenderRefused, smtplib.SMTPDataError)):
            state = "local"
        if state == "local":
            return f"Local only. SMTP failed ({type(exc).__name__}). Retry with --send."
        if state == "pending":
            return "SMTP delivery uncertain. Pending reservation retained. Check the mailbox."
    finally:
        with db:
            db.execute("UPDATE sessions SET status=? WHERE id=?", (state, sid))
    return "SMTP accepted the message."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, nargs="?", help="Defaults to latest live-rag-*.json")
    parser.add_argument("--send", action="store_true", help="Opt in to SMTP delivery")
    args = parser.parse_args()
    path = args.report or max(ROOT.glob("live-rag-*.json"), default=None)
    if path is None:
        parser.error("No recorded report found. Provide a session JSON path.")
    try:
        result = audit(read_json(path), INDEX)
        result["input_file"] = path.name
        sid = result["session_id"]
        OUT.mkdir(exist_ok=True)
        base = OUT / ("mission-" + digest(sid)[:24])
        html = render(result)
        save(base.with_suffix(".html"), html)
        save(base.with_suffix(".json"), json.dumps(result, ensure_ascii=False, indent=2))
        print("Saved", base.with_suffix(".html"))
        print("Saved", base.with_suffix(".json"))
        with closing(sqlite3.connect(OUT / "ledger.sqlite3")) as db:
            print(dispatch(db, sid, html, args.send))
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        print(f"Audit error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

