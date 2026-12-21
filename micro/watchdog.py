"""Check the Windows worker lock without changing the user's requested mode."""
import logging
from logging.handlers import RotatingFileHandler
import msvcrt
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
import thermal

HERE = Path(__file__).resolve().parent
STATE = HERE / "state"


def alive():
    with (STATE / "worker.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except PermissionError:
            return True
        return False


def health(db, state):
    guard = thermal.Guard(state)
    sensor, _, _ = guard.sample()
    activity = db.execute("SELECT value FROM settings WHERE name='activity'").fetchone()
    last = db.execute("SELECT rowid,at FROM calls WHERE success=1 ORDER BY rowid DESC LIMIT 1").fetchone()
    stamp = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(last[1])) if last else 'none'
    message = "Worker alive | telemetry=%s | cooldown=%s | last_success=%s | call_id=%s | activity=%s" % (
        sensor, guard.marker.exists(), stamp, last[0] if last else 'none',
        activity[0] if activity else 'unknown')
    if sensor == 'sensor unavailable':
        message += " | sensor recovery required, inference unavailable"
    return message


def check():
    db = sqlite3.connect((STATE / "lab.db").as_uri() + "?mode=ro", uri=True)
    try:
        mode = db.execute("SELECT value FROM settings WHERE name='mode'").fetchone()
        if mode == ("run",) and alive():
            return health(db, STATE)
    finally:
        db.close()
    if mode != ("run",):
        return "Skipped: " + (mode[0] if mode else "unset")
    if alive():
        return "Worker started during check"
    with (STATE / "worker.log").open("ab") as out, (STATE / "worker.err").open("ab") as err:
        worker = subprocess.Popen(
            [sys.executable, "-u", str(HERE / "lab.py"), "worker"],
            cwd=HERE.parent, stdout=out, stderr=err, creationflags=subprocess.CREATE_NO_WINDOW)
    for _ in range(30):
        time.sleep(0.5)
        if alive():
            return f"Worker recovered, launch PID {worker.pid}"
        if worker.poll() is not None:
            break
    raise RuntimeError("Worker lock not acquired, check worker.err")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
        handlers=[RotatingFileHandler(STATE / "watchdog.log", maxBytes=500000, backupCount=2)])
    while True:
        started = time.monotonic()
        try:
            logging.info(check())
        except Exception:
            logging.exception("Worker check failed")
            if "--loop" not in sys.argv:
                raise
        if "--loop" not in sys.argv:
            break
        time.sleep(max(1, 900 - (time.monotonic() - started)))
