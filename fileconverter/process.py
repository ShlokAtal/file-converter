from __future__ import annotations

import subprocess
import threading
import time

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

_state = threading.local()


class Cancelled(RuntimeError):
    pass


def set_cancel_event(event: threading.Event | None) -> None:
    _state.event = event


def short_error(text: str, limit: int = 300) -> str:
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip() and not line.lstrip().startswith("[")
    ]
    detail = " ".join(lines[-2:]) if lines else "no details were reported"
    return detail[-limit:]


def run_process(args: list[str], *, timeout: float) -> subprocess.CompletedProcess:
    event = getattr(_state, "event", None)
    process = subprocess.Popen(
        args,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
        creationflags=NO_WINDOW,
    )
    deadline = time.monotonic() + timeout
    while True:
        try:
            stdout, stderr = process.communicate(timeout=0.2)
        except subprocess.TimeoutExpired:
            if event is not None and event.is_set():
                process.kill()
                process.communicate()
                raise Cancelled("Conversion was stopped.")
            if time.monotonic() > deadline:
                process.kill()
                process.communicate()
                raise subprocess.TimeoutExpired(args, timeout)
            continue
        return subprocess.CompletedProcess(args, process.returncode, stdout, stderr)
