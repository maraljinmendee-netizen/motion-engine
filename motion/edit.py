"""Local media adapters for editable audio, text and portable projects."""

import hashlib, json, re, shutil, subprocess
from pathlib import Path
from .project import read


def mix(p, root, silent, final, duration):
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-i", str(silent)]
    tracks = list(p["audio_tracks"])
    if p.get("audio"):
        tracks.insert(0, dict(source=p["audio"], source_start=p.get("audio_offset", 0)))
    graph = []
    for i, c in enumerate(tracks, 1):
        start = c.get("start", 0)
        length = c.get("end", duration) - start
        cmd += ["-ss", str(c.get("source_start", 0)), "-i", str(root / c["source"])]
        filters = [
            f"atrim=duration={length}",
            "asetpts=PTS-STARTPTS",
            "aformat=sample_rates=48000:channel_layouts=stereo",
            f"volume={c.get('gain',1)}",
        ]
        if c.get("fade_in"):
            filters.append(f"afade=t=in:d={c['fade_in']}")
        if c.get("fade_out"):
            filters.append(f"afade=t=out:st={length-c['fade_out']}:d={c['fade_out']}")
        filters.append(f"adelay={round(start*48000)}S:all=1")
        graph.append(f"[{i}:a:0]" + ",".join(filters) + f"[a{i}]")
    names = "".join(f"[a{i}]" for i in range(1, len(tracks) + 1))
    graph.append(
        names
        + f"amix=inputs={len(tracks)}:normalize=0,alimiter=limit=0.90:level=false:latency=true,apad[bus]"
    )
    subprocess.run(
        cmd
        + [
            "-filter_complex",
            ";".join(graph),
            "-map",
            "0:v:0",
            "-map",
            "[bus]",
            "-t",
            str(duration),
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "-y",
            str(final),
        ],
        check=True,
    )


def bundle(source, dest):
    """Explicitly gather referenced local files for private delivery."""
    p, root = read(source)
    dest = Path(dest)
    (dest / "media").mkdir(parents=True, exist_ok=False)
    refs = [(p, "audio")] if "audio" in p else []

    def visit(clips):
        for c in clips:
            if "source" in c:
                refs.append((c, "source"))
            if "matte_source" in c:
                refs.append((c, "matte_source"))
            visit(c.get("children", []))

    visit(p["clips"] + p.get("audio_tracks", []))
    for c, k in refs:
        src = root / c[k]
        with src.open("rb") as fd:
            digest = hashlib.file_digest(fd, "sha256").hexdigest()
        new = Path("media") / (digest[:16] + src.suffix.lower())
        if not (dest / new).exists():
            shutil.copyfile(src, dest / new)
        c[k] = new.as_posix()
    out = dest / "project.json"
    out.write_text(json.dumps(p, indent=2))
    read(out)
    return out


def captions(source, offset, duration):
    def clock(value):
        h, m, s = value.replace(",", ".").split(":")
        return int(h) * 3600 + int(m) * 60 + float(s) - offset

    result = []
    for block in re.split(
        r"\n\s*\n", Path(source).read_text(encoding="utf-8-sig").strip()
    ):
        rows = block.splitlines()
        if rows and rows[0].isdigit():
            rows = rows[1:]
        if len(rows) < 2 or "-->" not in rows[0]:
            raise ValueError("Expected timed SRT cues")
        a, b = map(clock, rows[0].split("-->"))
        if b <= a:
            raise ValueError("Invalid SRT interval")
        if b > 0 and a < duration:
            result.append(
                dict(
                    kind="text",
                    text="\n".join(rows[1:]),
                    layer=90,
                    start=max(a, 0),
                    end=min(b, duration),
                )
            )
    return result


def transcribe(path, model, out):
    """Optional offline Whisper. Require an existing local checkpoint, no automatic downloads."""
    if not Path(model).is_file() or Path(model).suffix != ".pt":
        raise ValueError("Supply a trusted Whisper .pt checkpoint")
    import whisper

    engine = whisper.load_model(str(Path(model).resolve()), device="cpu")
    result = engine.transcribe(str(path), fp16=False, word_timestamps=True)

    def stamp(t):
        sec, ms = divmod(round(1000 * t), 1000)
        mins, s = divmod(sec, 60)
        h, m = divmod(mins, 60)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"

    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        "".join(
            f"{i}\n{stamp(s['start'])} --> {stamp(s['end'])}\n{s['text'].strip()}\n\n"
            for i, s in enumerate(result["segments"], 1)
            if s["text"].strip()
        )
    )
    Path(str(out) + ".words.json").write_text(
        json.dumps(
            [w for s in result["segments"] for w in s.get("words", [])],
            ensure_ascii=False,
        )
    )
