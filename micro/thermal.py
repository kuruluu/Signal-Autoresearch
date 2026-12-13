"""Fail closed on stale telemetry. Monitor during loading and blocking inference."""
import json
import math
import threading
import time


def read(path, now=None):
    data = json.loads(path.read_bytes())
    if now is None:
        now = time.time()
    values = [data[k] for k in ("package", "hottest", "margin", "timestamp")]
    if not all(type(x) in (int, float) and math.isfinite(x) for x in values):
        raise ValueError("Invalid telemetry")
    package, core, margin, stamp = values
    if not 0 <= now-stamp <= 7 or min(package, core) < 5 or margin > 110:
        raise ValueError("Stale or invalid CPU sample")
    return max(package, core), margin


def state(temp, margin):
    if temp >= 75 or margin <= 15:
        return "hot"
    if temp <= 60 and margin >= 25:
        return "cool"
    return "warm"


class Guard:
    def __init__(self, folder):
        self.folder = folder
        self.event = threading.Event()
        self.closed = threading.Event()
        self.cool_since = None
        self.reason = ""
        self.marker = folder/"cooldown"

    def sample(self):
        # Windows may briefly deny reads during atomic replacement. Retry only
        # file access errors. Never accept stale, malformed or hot samples.
        for attempt in range(4):
            try:
                temp, margin = read(self.folder/"cpu.json")
                return state(temp, margin), temp, margin
            except OSError as exc:
                self.detail = type(exc).__name__
                if attempt < 3:
                    time.sleep(0.08)
            except (ValueError, TypeError, KeyError) as exc:
                self.detail = str(exc)
                break
        return "sensor unavailable", None, None

    def ready(self):
        condition, _, _ = self.sample()
        if condition != "cool":
            self.cool_since = None
            return False
        now = time.monotonic()
        if self.cool_since is None:
            self.cool_since = now
        if now-self.cool_since < (120 if self.marker.exists() else 30):
            return False
        self.marker.unlink(missing_ok=True)
        return True

    def watch(self, server):
        self.event.clear()
        self.closed.clear()
        self.cool_since = None
        def monitor():
            while not self.closed.is_set() and server.poll() is None:
                condition, temp, margin = self.sample()
                if condition not in ("cool","warm"):
                    self.reason = f"{condition} peak={temp} margin={margin}"
                    if temp is None:
                        self.reason += " " + self.detail
                    self.event.set()
                    server.terminate()
                    self.marker.write_text(self.reason)
                    return
                self.closed.wait(1)
        self.thread = threading.Thread(target=monitor, daemon=True)
        self.thread.start()

    def close(self):
        self.closed.set()
        if hasattr(self, "thread"):
            self.thread.join()
