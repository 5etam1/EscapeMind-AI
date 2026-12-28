# EscapeMind AI · Mission Intelligence & Audit

Run from the repository root in PowerShell with Python 3.10+ (standard library only).

```powershell
python -B .\tools\mission_audit_agent\run_audit.py .\live-rag-20261227-185941.json
```

Omit the path for the latest timestamped live-rag JSON. The bundled report is an automated evaluation with deliberate mistakes. Its results measure that run, not student ability.

The runner reads the selected JSON and optional data/processed/chunks.json. It writes HTML, JSON and ledger.sqlite3 under this tool's out/ only. Keep out/ private. The filename uses a digest of the session ID. Re-runs refresh the same files. Identity uses session_id, then start, then a canonical JSON hash. Supply a unique stable session_id for new sessions.

## Data contract

A session has a history array of solved puzzles and optional score, max_score (default 90), solved, hints_used, keys and memory. Metrics can also be nested under report. Each history entry can supply room, concept, points, source_chunk_id and wrong_answers (one element per attempt). For solved items attempts minus one is the fallback. Missing breakdowns remain null. The recorded score takes precedence over room totals. Rooms use supplied scores or sums of recorded puzzle points. Unknown scores sort last.

Coverage counts puzzle references, including repeats. Unverified means no matching ID in this local index, including missing IDs or unavailable index. It says nothing about factual accuracy. Demo answers are never substituted for recorded results.

## Email

Local generation is the default even with credentials present. Append `--send` to opt in. Set MENTOR_EMAIL, SMTP_HOST, SMTP_PORT, SMTP_USER and SMTP_PASS in the process environment. Use a sender email as SMTP_USER. Gmail uses smtp.gmail.com with port 465 (implicit TLS) or 587 (STARTTLS), and an app password where enabled. No browser login, Docker, LLM or configuration file is required.

The ledger records local runs and permits a later send. Missing configuration or connection failure leaves snapshots available for retry. SMTP acceptance marks the session sent. Pending means another process reserved delivery or acceptance is uncertain. Check the mailboxes before manually reconciling pending records. Automatic retries are blocked for pending and sent sessions. Keep the ledger across runs. Deleting it removes duplicate protection.
