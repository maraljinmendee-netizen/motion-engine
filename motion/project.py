"""Validated timeline format; all time values in seconds, camera offsets normalized."""

from pathlib import Path
import json, math
from .presets import STYLES
from . import composite


def finite(v, label, lo=None, hi=None):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError(f"{label} must be a finite number")
    if lo is not None and v < lo or hi is not None and v > hi:
        raise ValueError(f"{label} out of range")
    return v


def validate(p, root=None):
    if not isinstance(p, dict):
        raise ValueError("Project must be a JSON object")
    for k in ("width", "height", "fps", "duration", "clips"):
        if k not in p:
            raise ValueError(f"Missing project.{k}")
    for k in ("width", "height"):
        if type(p[k]) != int or p[k] % 2 or not 64 <= p[k] <= 4096:
            raise ValueError(f"{k} must be an even integer 64..4096")
    if type(p["fps"]) != int or not 1 <= p["fps"] <= 60:
        raise ValueError("fps must be an integer 1..60")
    duration = finite(p["duration"], "duration", 1 / p["fps"], 3600)
    if not isinstance(p["clips"], list) or not p["clips"]:
        raise ValueError("At least one clip is required")

    def local(path):
        if not isinstance(path, str) or "://" in path:
            raise ValueError("Media must be a local file path")
        if root is not None and not (Path(root) / path).is_file():
            raise ValueError(f"Missing media: {path}")

    if p.get("audio"):
        local(p["audio"])
        finite(p.get("audio_offset", 0), "audio_offset", 0)
    if type(p.get("samples", 1)) != int or not 1 <= p.get("samples", 1) <= 4:
        raise ValueError("Use 1 to 4 temporal samples")
    for track in p.get("audio_tracks", []):
        local(track.get("source"))
        a = finite(track.get("start", 0), "audio start", 0, duration)
        b = finite(track.get("end", duration), "audio end", 0, duration)
        if a >= b:
            raise ValueError("Invalid audio interval")
        for k in ("fade_in", "fade_out"):
            finite(track.get(k, 0), k, 0, b - a)
        finite(track.get("gain", 1), "gain", 0, 4)
        finite(track.get("source_start", 0), "source_start", 0)
    for c in p["clips"]:
        if not isinstance(c, dict):
            raise ValueError("Clip must be an object")
        a = finite(c.get("start"), "start", 0, duration)
        b = finite(c.get("end"), "end", 0, duration)
        if b <= a:
            raise ValueError("Clip end must follow start")
        kind = c.get("kind", "visual")
        if kind == "visual" and c.get("style") not in STYLES:
            raise ValueError(f"Unknown style: {c.get('style')}")
        elif kind in ("video", "image"):
            local(c.get("source"))
            if "matte_source" in c:
                if kind != "video":
                    raise ValueError("matte_source requires video")
                local(c["matte_source"])
            finite(c.get("source_start", 0), "source_start", 0)
        elif kind == "text":
            if not isinstance(c.get("text"), str) or not c["text"]:
                raise ValueError("Text clip needs text")
            if c.get("position", "bottom") not in ("top", "center", "bottom"):
                raise ValueError("Unknown text position")
        elif kind == "group":
            validate(
                dict(
                    width=p["width"],
                    height=p["height"],
                    fps=p["fps"],
                    duration=b - a,
                    clips=c.get("children"),
                    stacks=p.get("stacks", {}),
                ),
                root,
            )
        elif kind not in ("visual", "video", "image", "text", "adjustment"):
            raise ValueError(f"Unknown clip kind: {kind}")
        finite(c.get("layer", 0), "layer", -100, 100)
        finite(c.get("opacity", 1), "opacity", 0, 1)
        for key in ("fade_in", "fade_out"):
            finite(c.get(key, 0), key, 0, b - a)
        if c.get("mask", "none") not in ("none", "circle", "wipe", "iris"):
            raise ValueError("Invalid mask")
        finite(c.get("reveal", b - a), "reveal", 0.00001, b - a)
        if kind == "text":
            finite(c.get("size", 0.065), "size", 0.01, 0.6)
        if type(c.get("seed", 0)) != int or c.get("seed", 0) < 0:
            raise ValueError("seed must be integer")
        params = c.get("params", {})
        if not isinstance(params, dict):
            raise ValueError("params must be a JSON object")
        for key, lo, hi in [
            ("speed", 0.1, 4),
            ("reactivity", 0, 2),
            ("hue", -180, 180),
            ("light", 0, 2),
            ("shader_limit", 64, 4096),
            ("phase", 0, 3600),
        ]:
            if key in params:
                finite(params[key], key, lo, hi)
        for key in ("title", "subtitle"):
            if key in params and (
                not isinstance(params[key], str) or len(params[key]) > 40
            ):
                raise ValueError(f"{key} must be text up to 40 characters")
        frames = c.get("camera", [])
        last = -1
        for key in frames:
            ts = finite(key.get("time"), "camera.time", 0, b - a)
            if ts <= last:
                raise ValueError("Camera keyframes must be strictly ascending")
            if key.get("ease", "smooth") not in (
                "linear",
                "hold",
                "in",
                "out",
                "smooth",
            ):
                raise ValueError("Invalid easing")
            last = ts
            for name, lo, hi in [
                ("zoom", 0.25, 5),
                ("pan_x", -1, 1),
                ("pan_y", -1, 1),
                ("rotation", -360, 360),
            ]:
                if name in key:
                    finite(key[name], name, lo, hi)
        composite.check(c, p, finite)
    return p


def read(path):
    path = Path(path).resolve()
    return validate(json.loads(path.read_text()), path.parent), path.parent


def plan(
    analysis,
    style="liquid-chrome",
    width=1280,
    height=720,
    fps=24,
    seconds=None,
    seed=42,
    genre="auto",
    mood="neutral",
    also=(),
):
    pool = [style, *also]
    if any(s not in STYLES for s in pool):
        raise ValueError("Unknown style")
    if not analysis and seconds is None:
        raise ValueError("Supply audio or a duration")
    duration = seconds if seconds is not None else analysis["duration"]
    finite(duration, "duration", 1 / fps, 3600)
    cues = (analysis or {}).get("beats", [])
    regions = (analysis or {}).get("sections", [])
    slow = genre in ("ambient", "ballad", "cinematic")
    fast = genre in ("dance", "electronic", "rock", "hip-hop")
    gain = {"dreamy": 0.9, "dark": 0.78, "bright": 1.1, "intense": 1.05}.get(mood, 1)
    clips = []
    a = 0
    while a < duration:
        i = len(clips)
        region = next(
            (s["state"] for s in regions if s["start"] <= a < s["end"]), "lift"
        )
        count = {"quiet": 10, "lift": 6, "peak": 4}[region] + (
            4 if slow else -1 if fast else 0
        )
        future = [x for x in cues if x > a + 0.08]
        if len(future) >= count:
            cut = future[count - 1]
        else:
            cut = a + min(6, count * 0.62) if not cues else duration
        # Prefer an upcoming change in energy if it coincides with a usable shot length.
        edge = next((s["start"] for s in regions if a + 1.6 < s["start"] < cut), None)
        if edge:
            cut = min(future, key=lambda x: abs(x - edge)) if future else edge
        b = round(cut * fps) / fps
        if duration - b < 0.95 or b <= a:
            b = duration
        phase = (
            "establish"
            if not i
            else (
                "resolve"
                if b == duration
                else "climax" if region == "peak" else "develop"
            )
        )
        framing = (1.025, 1.14, 1.26, 1.07)
        z0 = framing[i % 4]
        z1 = framing[(i + 1) % 4]
        if b == duration:
            z1 = 1.03
        target = pool[min(len(pool) - 1, int(a / duration * len(pool)))]
        pace = (0.73 if slow else 1.1 if fast else 0.93) * (
            0.78 if region == "quiet" else 1.05
        )
        clips.append(
            dict(
                start=a,
                end=b,
                style=target,
                seed=seed + i,
                cue=phase,
                energy=region,
                params=dict(
                    speed=round(min(pace, 6.8 / (b - a)), 3) if b - a < 60 else 0.1,
                    reactivity=1.1 if region == "peak" else 0.72,
                    hue=(0, 6, -5, 0)[i % 4],
                    light=gain,
                ),
                camera=[
                    dict(time=0, zoom=z0, pan_x=0),
                    dict(
                        time=b - a,
                        zoom=z1,
                        pan_x=min(0.03, (z1 - 1) * 0.37) * (-1) ** i,
                        ease="out" if region == "peak" else "smooth",
                    ),
                ],
                effects=[
                    dict(type="vignette", amount=0.19 if mood != "dark" else 0.29)
                ],
            )
        )
        a = b
    return validate(
        dict(
            width=width,
            height=height,
            fps=fps,
            duration=duration,
            genre=genre,
            mood=mood,
            clips=clips,
        )
    )
