"""One cancellable room request. Only the Streamlit thread updates game state."""
import atexit
import json
from pathlib import Path
import subprocess
import sys
from threading import Lock, Thread, Timer
from time import monotonic


TIMEOUT = 300
COMMAND = [sys.executable, str(Path(__file__).resolve())]
ERRORS = {
    "quota": "وصلنا لحد استخدام Gemini. جرّب بعد شوية أو العب الـ Demo.",
    "network": "الاتصال بالخدمة اتقطع. راجع الإنترنت وجرّب تاني.",
    "timeout": "تجهيز الغرفة أخد وقت طويل. جرّب تاني أو اختار الـ Demo.",
    "failed": "تعذّر تجهيز الغرفة. تقدّمك محفوظ.",
    "cancelled": "وقّفنا التحميل. تقدّمك محفوظ.",
}


def classify(error):
    message = f"{type(error).__name__} {error}".lower()
    if any(s in message for s in ("429", "quota", "resource_exhausted", "rate limit")):
        return "quota"
    if any(s in message for s in ("timeout", "timed out", "deadline", "504")):
        return "timeout"
    if any(s in message for s in ("connect", "network", "dns", "unavailable", "503",
                                  "getaddrinfo", "transport", "proxy")):
        return "network"
    return "failed"


# One request at a time keeps replies and cached resources isolated from concurrent use.
_worker = None
_ready_worker = None
_worker_lock = Lock()


@atexit.register
def close_worker():
    global _worker, _ready_worker
    _ready_worker = None
    if _worker is not None:
        if _worker.poll() is None:
            _worker.kill()
        _worker.wait()
        _worker.stdin.close()
        _worker.stdout.close()
        _worker = None


def get_worker():
    global _worker
    if _worker is None or _worker.poll() is not None or _worker.args != COMMAND:
        close_worker()
        _worker = subprocess.Popen(
            COMMAND.copy(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
    return _worker


def preload():
    # Reruns and other sessions must never wait for a busy worker.
    if not _worker_lock.acquire(blocking=False):
        return

    def start():
        try:
            get_worker()
        except OSError:
            # Live can retry startup. Demo remains available.
            print("stage=preload status=failed", file=sys.stderr, flush=True)
        finally:
            _worker_lock.release()

    if _worker is not None and _worker.poll() is None and _worker.args == COMMAND:
        _worker_lock.release()
        return
    Thread(target=start, daemon=True).start()


class RoomRequest:
    def __init__(self, game):
        self.started = monotonic()
        self.phase_started = self.started
        self.loading = False
        self.error = "failed"
        self.room = None
        self.number = game["current_room"]
        self.process = None
        self._lock = Lock()
        self._done = False
        self._discard_worker = False
        payload = json.dumps({k: game[k] for k in ("topic", "current_room", "history")})
        self._start_timer()
        self.thread = Thread(target=self._wait, args=(payload.encode(),), daemon=True)
        self.thread.start()

    def _start_timer(self):
        self.timer = Timer(TIMEOUT, self.cancel, args=("timeout", self.phase_started))
        self.timer.daemon = True
        self.timer.start()

    def cancel(self, reason="cancelled", phase=None):
        with self._lock:
            if self._done or (phase is not None and phase != self.phase_started):
                return
            self._done = True
            self.error = reason
            self._discard_worker = True
            if self.process is not None and self.process.poll() is None:
                self.process.kill()

    def _wait(self, payload):
        global _ready_worker
        from game_logic import ROOM_TYPES

        try:
            while not self._done:
                if _worker_lock.acquire(timeout=0.1):
                    break
            else:
                return
            try:
                with self._lock:
                    if self._done:
                        return
                    self.process = get_worker()
                    self.loading = self.process is not _ready_worker
                if self.loading:
                    result = json.loads(self.process.stdout.readline())
                    with self._lock:
                        if self._done:
                            return
                        if result != {"ready": True}:
                            self.error = result["error"]
                            self._discard_worker = self._done = True
                            return
                        _ready_worker = self.process
                        self.loading = False
                self.process.stdin.write(payload + b"\n")
                self.process.stdin.flush()
                result = json.loads(self.process.stdout.readline())
                with self._lock:
                    if self._done:
                        return
                    if "room" in result:
                        self.room = ROOM_TYPES[self.number].model_validate(result["room"])
                        self.error = None
                    else:
                        self.error = result["error"]
                    self._done = True
            except (ValueError, KeyError, OSError):
                self.cancel("failed")
            finally:
                try:
                    if self.process is not None and self._discard_worker:
                        close_worker()
                finally:
                    _worker_lock.release()
        finally:
            self.timer.cancel()
            print(f"room={self.number} stage=total status={self.error or 'ok'} "
                  f"seconds={monotonic() - self.started:.3f}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    # Keep library output separate from the JSON reply.
    from contextlib import redirect_stdout

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    started = monotonic()
    with redirect_stdout(sys.stderr):
        from room_session import load_room, new_game
        print(f"stage=worker_init seconds={monotonic() - started:.3f}", flush=True)

    # Prepare local resources before waiting for the first Live request.
    try:
        with redirect_stdout(sys.stderr):
            started = monotonic()
            from retriever import get_vector_store
            get_vector_store()
            print(f"stage=cold_start seconds={monotonic() - started:.3f}", flush=True)
    except Exception as exc:
        print(json.dumps({"error": classify(exc)}), flush=True)
        sys.exit(1)
    print(json.dumps({"ready": True}), flush=True)

    for line in sys.stdin.buffer:
        request = json.loads(line)
        with redirect_stdout(sys.stderr):
            state = new_game(request["topic"], "Live")
            state.update(request)
            try:
                if "puzzle_generator" not in sys.modules:
                    started = monotonic()
                    import puzzle_generator
                    print(f"stage=generator_import seconds={monotonic() - started:.3f}", flush=True)
                response = {"room": load_room(state).model_dump(mode="json")}
            except Exception as exc:
                response = {"error": classify(exc)}
        print(json.dumps(response), flush=True)
