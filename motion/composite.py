"""Edit-time mapping, stack evaluation, layer blending and keyframe tracking."""

import math
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image, ImageChops, ImageColor
from . import filters, typekit

BLENDS = {
    "normal",
    "multiply",
    "screen",
    "add",
    "overlay",
    "difference",
    "lighten",
    "darken",
}


def value_at(points, t, default=0):
    if not points:
        return default
    if t <= points[0][0]:
        return points[0][1]
    for a, b in zip(points, points[1:]):
        if t <= b[0]:
            f = (t - a[0]) / (b[0] - a[0])
            if len(b) > 2 and b[2] == "smooth":
                f = f * f * (3 - 2 * f)
            if len(b) > 2 and b[2] == "hold":
                f = float(f >= 1)
            return a[1] + f * (b[1] - a[1])
    return points[-1][1]


def time_map(k, d):
    return {
        "ramp": [
            [0, 0],
            [d * 0.43, d * 0.13, "smooth"],
            [d * 0.73, d * 0.91, "smooth"],
            [d, d],
        ],
        "rewind": [[0, d], [d, 0]],
        "freeze": [[0, 0], [d / 2, d / 2], [d, d / 2]],
        "stutter": [[d * i / 8, d * i / 8, "hold"] for i in range(9)],
        "boomerang": [[0, 0], [d / 2, d * 0.85, "smooth"], [d, 0, "smooth"]],
    }[k]


def effect_stack(p, c):
    return p.get("stacks", {}).get(c.get("stack"), []) + c.get("effects", [])


def check(c, p, finite):
    duration = c["end"] - c["start"]

    def curve(points, hi):
        last = -1
        for pt in points:
            if len(pt) not in (2, 3) or (
                len(pt) == 3 and pt[2] not in ("smooth", "hold", "linear")
            ):
                raise ValueError("Bad curve point")
            t = finite(pt[0], "curve time", 0, duration + 1e-6)
            if t <= last:
                raise ValueError("Curve must be ordered")
            finite(pt[1], "curve value", 0, hi)
            last = t

    if c.get("stack") and c["stack"] not in p.get("stacks", {}):
        raise ValueError("Missing effect stack")
    curve(c.get("time_map", []), 3600)
    if c.get("time_map") and c.get("kind") != "video":
        raise ValueError("time_map needs video")
    if c.get("blend", "normal") not in BLENDS:
        raise ValueError("Invalid blend")
    finite(c.get("feather", 0), "feather", 0, 0.5)
    if "transition" in c:
        if c["transition"] not in filters.CUTS:
            raise ValueError("Unknown transition")
        finite(
            c.get("transition_time", 0.35),
            "transition duration",
            0.001,
            duration + 1e-6,
        )
    if "typography" in c:
        if c.get("kind") != "text" or c["typography"] not in typekit.STYLES:
            raise ValueError("Unknown typography")
        if c["typography"] in typekit.type04.REGISTRY:
            typekit.type04.check(c, finite)
        if c.get("align", "center") not in ("left", "center", "right"):
            raise ValueError("Invalid alignment")
        finite(c.get("tracking", 0), "tracking", -0.05, 0.5)
        finite(c.get("leading", 1.26), "leading", 1, 2)
        if not c["text"].strip():
            raise ValueError("Blank caption")
        typekit.path_for(
            c.get("font", "bold"), typekit.unicodedata.normalize("NFC", c["text"])
        )
        for name in ("color", "accent"):
            if name in c:
                ImageColor.getrgb(c[name])
        if "word_times" in c:
            a = c["word_times"]
            if len(a) != len(c["text"].split()):
                raise ValueError("One local timestamp per word required")
            curve([[q, 0] for q in a], 1)
            if a[-1] >= duration:
                raise ValueError("Last word is outside clip")
    for e in effect_stack(p, c):
        if e.get("type") not in {
            *filters.FX,
            *filters.MOTION,
            *filters.LOOKS,
            "grade",
            "grain",
            "vignette",
            "bloom",
            "chromatic",
            "glitch",
            "scanlines",
            "wave",
        }:
            raise ValueError(f"Unknown effect {e.get('type')}")
        finite(e.get("amount", 0.75), "intensity", 0, 1)
        curve(e.get("curve", []), 1)
        a = finite(e.get("start", 0), "effect start", 0, duration)
        b = finite(e.get("end", duration), "effect end", 0, duration + 1e-6)
        if b <= a:
            raise ValueError("Empty effect")
        finite(e.get("beat", 0), "beat modulation", 0, 1)


def composite(result, img, clip, local):
    mode = clip.get("blend", "normal")
    if mode != "normal":
        blend = {
            "multiply": ImageChops.multiply,
            "screen": ImageChops.screen,
            "add": ImageChops.add,
            "difference": ImageChops.difference,
            "overlay": ImageChops.overlay,
            "lighten": ImageChops.lighter,
            "darken": ImageChops.darker,
        }[mode]
        col = blend(result.convert("RGB"), img.convert("RGB"))
        col.putalpha(img.getchannel("A"))
        img = col
    out = Image.alpha_composite(result, img)
    if "transition" in clip and local < clip.get("transition_time", 0.35):
        return filters.transition(
            result,
            out,
            clip["transition"],
            local / clip.get("transition_time", 0.35),
            clip.get("seed", 42),
        )
    return out


def track(source, x, y, seconds, step=3):
    """Return normalized LK feature positions from the supplied crop. Stop on loss."""
    cap = cv.VideoCapture(str(source))
    try:
        fps = cap.get(cv.CAP_PROP_FPS)
        ok, a = cap.read()
        if not ok or fps <= 0:
            raise ValueError("No frames")
        h, w = a.shape[:2]
        last = cv.cvtColor(a, cv.COLOR_BGR2GRAY)
        pts = np.array([[[x * w, y * h]]], dtype=np.float32)
        keys = [dict(time=0, x=x, y=y)]
        for i in range(1, math.ceil(fps * seconds)):
            ok, b = cap.read()
            if not ok:
                break
            cur = cv.cvtColor(b, cv.COLOR_BGR2GRAY)
            q, status, error = cv.calcOpticalFlowPyrLK(
                last, cur, pts, None, winSize=(25, 25)
            )
            if not status[0, 0] or error[0, 0] > 32:
                break
            back, st, _ = cv.calcOpticalFlowPyrLK(cur, last, q, None, winSize=(25, 25))
            if not st[0, 0] or np.linalg.norm(back - pts) > 1.5:
                break
            u, v = q[0, 0] / [w, h]
            if not (0 <= u < 1 and 0 <= v < 1):
                break
            if i % step == 0:
                keys.append(
                    dict(
                        time=round(i / fps, 6),
                        x=round(float(u), 6),
                        y=round(float(v), 6),
                    )
                )
            last = cur
            pts = q
        if len(keys) < 2:
            raise ValueError("Tracking lost. Choose a more distinctive point.")
        return keys
    finally:
        cap.release()
