"""Optional Blender adapter: renders user/AI-authored .blend scenes into importable MP4."""

import shutil, subprocess, tempfile
from pathlib import Path


def render_blend(source, out, start=1, end=24, fps=24, percent=100):
    if not shutil.which("blender"):
        raise RuntimeError(
            "Blender not installed; use CPU visual presets or install Blender."
        )
    source = Path(source).resolve()
    out = Path(out).resolve()
    if source.suffix.lower() != ".blend" or not source.is_file():
        raise ValueError("Provide an existing .blend file")
    if not (1 <= start <= end <= 100000 and 1 <= fps <= 60 and 1 <= percent <= 100):
        raise ValueError("Invalid frame range, fps or scale")
    if out.suffix != ".mp4":
        raise ValueError("Output needs .mp4")
    out.parent.mkdir(parents=True, exist_ok=True)
    # Do not run .blend embedded Python code automatically.
    with tempfile.TemporaryDirectory(prefix="motion-blender-") as tmp:
        template = str(Path(tmp) / "frame-")
        expr = f"import bpy; s=bpy.context.scene; s.render.image_settings.file_format='PNG'; s.render.resolution_percentage={percent}; s.render.fps={fps}; s.render.fps_base=1"
        cmd = [
            "blender",
            "--disable-autoexec",
            "-b",
            str(source),
            "-t",
            "4",
            "--python-expr",
            expr,
            "-o",
            template,
            "-F",
            "PNG",
            "-s",
            str(start),
            "-e",
            str(end),
            "-a",
        ]
        subprocess.run(cmd, check=True)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-framerate",
                str(fps),
                "-start_number",
                str(start),
                "-i",
                template + "%04d.png",
                "-frames:v",
                str(end - start + 1),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                "-y",
                str(out),
            ],
            check=True,
        )
    return out
