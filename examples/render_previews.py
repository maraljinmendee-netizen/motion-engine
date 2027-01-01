"""Rebuild all preview MP4 and poster assets from repository root."""

from pathlib import Path
import subprocess, sys

root = Path(__file__).resolve().parent.parent
for p in sorted((root / "examples/previews").glob("*.json")):
    video = root / "site/previews" / f"{p.stem}.mp4"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "motion",
            "render",
            str(p),
            "-o",
            str(video),
            "--crf",
            "19",
        ],
        cwd=root,
        check=True,
    )
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            "2.5",
            "-i",
            str(video),
            "-frames:v",
            "1",
            "-y",
            str(video.with_suffix(".jpg")),
        ],
        check=True,
    )
