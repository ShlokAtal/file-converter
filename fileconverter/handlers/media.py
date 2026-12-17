from __future__ import annotations

import shutil
from functools import partial
from pathlib import Path

from fileconverter.process import run_process, short_error
from fileconverter.registry import Registry, Route

VIDEO_CODECS = {
    "mp4": ["-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac"],
    "mov": ["-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac"],
    "mkv": ["-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-c:a", "aac"],
    "avi": ["-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-c:a", "aac"],
    "webm": ["-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "35", "-c:a", "libopus"],
}

AUDIO_CODECS = {
    "mp3": ["-c:a", "libmp3lame", "-q:a", "2"],
    "wav": ["-c:a", "pcm_s16le"],
    "m4a": ["-c:a", "aac", "-b:a", "192k"],
    "aac": ["-c:a", "aac", "-b:a", "192k"],
    "ogg": ["-c:a", "libvorbis", "-q:a", "5"],
    "flac": ["-c:a", "flac"],
}

VIDEO_INPUTS = ["mp4", "mov", "mkv", "avi", "webm"]
AUDIO_INPUTS = list(AUDIO_CODECS)

COMMON_FFMPEG_PATHS = [
    r"C:\ffmpeg\bin\ffmpeg.exe",
    r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
    "/opt/homebrew/bin/ffmpeg",
    "/usr/local/bin/ffmpeg",
    "/usr/bin/ffmpeg",
]


def find_ffmpeg() -> str:
    path = shutil.which("ffmpeg")
    if path:
        return path
    for candidate in COMMON_FFMPEG_PATHS:
        if Path(candidate).exists():
            return candidate
    raise RuntimeError(
        "ffmpeg was not found. Install ffmpeg, add it to your PATH, then restart File Converter."
    )


def build_ffmpeg_args(ffmpeg: str, src: Path, dst: Path, target: str) -> list[str]:
    args = [ffmpeg, "-y", "-nostdin", "-loglevel", "error", "-i", str(src)]
    if target in VIDEO_CODECS:
        args += VIDEO_CODECS[target]
    else:
        args += ["-vn", *AUDIO_CODECS[target]]
    args.append(str(dst))
    return args


def convert_media(src: Path, dst: Path, *, target: str) -> None:
    ffmpeg = find_ffmpeg()
    result = run_process(build_ffmpeg_args(ffmpeg, Path(src), Path(dst), target), timeout=3600)
    if result.returncode != 0:
        raise RuntimeError(
            f"ffmpeg could not convert this file: {short_error(result.stderr + result.stdout)}"
        )


def register(registry: Registry) -> None:
    for src in VIDEO_INPUTS + AUDIO_INPUTS:
        targets = list(AUDIO_CODECS)
        if src in VIDEO_INPUTS:
            targets = list(VIDEO_CODECS) + targets
        for target in targets:
            if target == src:
                continue
            registry.register(
                Route(
                    src_ext=src,
                    dst_ext=target,
                    category="media",
                    convert=partial(convert_media, target=target),
                )
            )
