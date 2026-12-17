import sys
import threading
import time

import pytest

from fileconverter.process import Cancelled, run_process, set_cancel_event


def test_run_process_returns_output():
    result = run_process([sys.executable, "-c", "print('hi')"], timeout=30)
    assert result.returncode == 0
    assert "hi" in result.stdout


def test_cancel_stops_a_running_process():
    event = threading.Event()
    set_cancel_event(event)
    threading.Timer(0.5, event.set).start()
    start = time.monotonic()
    try:
        with pytest.raises(Cancelled):
            run_process([sys.executable, "-c", "import time; time.sleep(30)"], timeout=60)
    finally:
        set_cancel_event(None)
    assert time.monotonic() - start < 10


def test_short_error_skips_banner_lines():
    from fileconverter.process import short_error

    text = "[mov,mp4 @ 0x1]\n[in#0 @ 0x2] Error opening input\nbroken.mp4: moov atom not found\n"
    assert short_error(text) == "broken.mp4: moov atom not found"
