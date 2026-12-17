import shutil
import subprocess

import pytest

from fileconverter.jobs import convert_file
from fileconverter.registry import default_registry
from fileconverter.store import LocalStore

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is not installed")


def make_video(path):
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "lavfi", "-i", "testsrc=duration=1:size=160x120:rate=10",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
            "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            str(path),
        ],
        check=True,
        capture_output=True,
    )
    return path


def convert(base, src, dst_ext):
    return convert_file(default_registry(), LocalStore(base / "store"), src, dst_ext, base / "out", private=False)


def test_video_offers_video_and_audio_targets():
    outputs = default_registry().outputs_for("mp4")
    assert "mov" in outputs and "webm" in outputs and "mp3" in outputs
    assert "mp4" not in outputs


def test_audio_offers_only_audio_targets():
    outputs = default_registry().outputs_for("mp3")
    assert "wav" in outputs
    assert "mp4" not in outputs and "mp3" not in outputs


@needs_ffmpeg
def test_mp4_to_mp3_extracts_audio(tmp_path):
    src = make_video(tmp_path / "clip.mp4")
    out = convert(tmp_path, src, "mp3")
    assert out.suffix == ".mp3" and out.stat().st_size > 0


@needs_ffmpeg
def test_mp4_to_mov(tmp_path):
    src = make_video(tmp_path / "clip.mp4")
    out = convert(tmp_path, src, "mov")
    assert out.suffix == ".mov" and out.stat().st_size > 0


@needs_ffmpeg
def test_mp3_to_wav(tmp_path):
    video = make_video(tmp_path / "clip.mp4")
    mp3 = convert(tmp_path / "first", video, "mp3")
    wav = convert(tmp_path / "second", mp3, "wav")
    assert wav.suffix == ".wav" and wav.stat().st_size > 0


@needs_ffmpeg
def test_corrupt_video_gives_short_message(tmp_path):
    bad = tmp_path / "broken.mp4"
    bad.write_bytes(b"not a video")
    with pytest.raises(RuntimeError, match="ffmpeg could not convert this file"):
        convert(tmp_path, bad, "mp3")
