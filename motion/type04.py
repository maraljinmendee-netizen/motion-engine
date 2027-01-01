"""Art-directed typography plates. Normalized coordinates, local cue/word time.
Each design has its own composition and motion grammar. No generative services.
"""

import math, unicodedata
from functools import lru_cache
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageColor

# id, title, family, composition, motion, material, face, anchor, width,height, tilt, perspective, depth, footage, genres
DESIGNS = [
    (
        "wall-monument",
        "Wall Monument",
        "Spatial underground",
        "stack",
        "slam",
        "concrete",
        "bold",
        (0.50, 0.43),
        0.91,
        0.57,
        -2,
        0.14,
        8,
        "green",
        "rap drill",
    ),
    (
        "floor-inscription",
        "Floor Inscription",
        "Spatial underground",
        "wide",
        "plane",
        "steel",
        "speed",
        (0.49, 0.73),
        0.88,
        0.30,
        -4,
        0.46,
        4,
        "stairs",
        "rap electronic",
    ),
    (
        "architectural-slice",
        "Architectural Slice",
        "Spatial underground",
        "split",
        "shutter",
        "ivory",
        "bold",
        (0.51, 0.43),
        0.90,
        0.64,
        0,
        0.23,
        0,
        "green",
        "rap alternative",
    ),
    (
        "depth-counter",
        "Depth Counter",
        "Spatial underground",
        "tower",
        "rise",
        "shadow",
        "bold",
        (0.72, 0.51),
        0.43,
        0.75,
        -5,
        0.17,
        14,
        "room",
        "rap pop",
    ),
    (
        "perspective-banner",
        "Perspective Banner",
        "Spatial underground",
        "wide",
        "slide",
        "amber",
        "speed",
        (0.50, 0.31),
        0.89,
        0.30,
        -10,
        0.28,
        5,
        "stairs",
        "drill electronic",
    ),
    (
        "negative-space",
        "Negative Space",
        "Editorial",
        "margin",
        "track",
        "ivory",
        "serif",
        (0.28, 0.43),
        0.44,
        0.62,
        0,
        0,
        0,
        "shadow",
        "ballad indie",
    ),
    (
        "headline-column",
        "Headline Column",
        "Editorial",
        "tower",
        "cascade",
        "ivory",
        "bold",
        (0.25, 0.48),
        0.43,
        0.78,
        0,
        0,
        0,
        "room",
        "rap indie",
    ),
    (
        "off-register",
        "Off Register",
        "Experimental Cyrillic",
        "split",
        "offset",
        "paper",
        "bold",
        (0.50, 0.50),
        0.84,
        0.70,
        -8,
        0,
        0,
        "stairs",
        "alternative rap",
    ),
    (
        "glyph-assembly",
        "Glyph Assembly",
        "Experimental Cyrillic",
        "grid",
        "assemble",
        "ink",
        "mono",
        (0.53, 0.47),
        0.79,
        0.69,
        -2,
        0,
        0,
        "room",
        "experimental electronic",
    ),
    (
        "diagonal-pressure",
        "Diagonal Pressure",
        "Underground rap",
        "wide",
        "slam",
        "amber",
        "speed",
        (0.55, 0.55),
        0.88,
        0.32,
        -12,
        0,
        8,
        "green",
        "drill rap",
    ),
    (
        "street-stamp",
        "Street Stamp",
        "Underground rap",
        "badge",
        "stamp",
        "concrete",
        "bold",
        (0.70, 0.56),
        0.47,
        0.47,
        8,
        0,
        2,
        "room",
        "rap drill",
    ),
    (
        "redaction",
        "Redaction",
        "Masked",
        "strip",
        "shutter",
        "ink",
        "mono",
        (0.49, 0.67),
        0.90,
        0.25,
        0,
        0,
        0,
        "green",
        "rap experimental",
    ),
    (
        "silk-entry",
        "Silk Entry",
        "Smooth motion",
        "stack",
        "float",
        "ivory",
        "bold",
        (0.66, 0.51),
        0.58,
        0.57,
        0,
        0,
        0,
        "room",
        "pop rnb",
    ),
    (
        "spring-rail",
        "Spring Rail",
        "Smooth motion",
        "rail",
        "spring",
        "ivory",
        "bold",
        (0.50, 0.72),
        0.89,
        0.24,
        0,
        0,
        0,
        "stairs",
        "pop electronic",
    ),
    (
        "mercury",
        "Mercury Sweep",
        "Metallic luxury",
        "wide",
        "shine",
        "chrome",
        "speed",
        (0.52, 0.38),
        0.89,
        0.36,
        -4,
        0.10,
        5,
        "shadow",
        "rnb rap",
    ),
    (
        "gold-leaf",
        "Gold Leaf",
        "Metallic luxury",
        "margin",
        "track",
        "gold",
        "serif",
        (0.73, 0.51),
        0.42,
        0.62,
        0,
        0,
        0,
        "shadow",
        "rnb ballad",
    ),
    (
        "signal-drop",
        "Signal Drop",
        "Glitch",
        "wide",
        "glitch",
        "cyan",
        "mono",
        (0.52, 0.69),
        0.91,
        0.25,
        0,
        0,
        0,
        "neon",
        "electronic drill",
    ),
    (
        "fracture-index",
        "Fracture Index",
        "Glitch",
        "split",
        "fracture",
        "ivory",
        "bold",
        (0.52, 0.43),
        0.83,
        0.69,
        0,
        0,
        0,
        "neon",
        "rap electronic",
    ),
    (
        "cutout-passage",
        "Cutout Passage",
        "Masked",
        "stack",
        "curtain",
        "amber",
        "bold",
        (0.51, 0.44),
        0.88,
        0.65,
        0,
        0.08,
        0,
        "green",
        "rap indie",
    ),
    (
        "portrait-reveal",
        "Portrait Reveal",
        "Masked",
        "margin",
        "wipe",
        "ivory",
        "bold",
        (0.27, 0.47),
        0.42,
        0.64,
        0,
        0,
        0,
        "room",
        "pop indie",
    ),
    (
        "film-breath",
        "Film Breath",
        "Cinematic emotional",
        "serif",
        "breathe",
        "ivory",
        "serif",
        (0.72, 0.63),
        0.43,
        0.39,
        0,
        0,
        0,
        "shadow",
        "ballad indie",
    ),
    (
        "after-hours",
        "After Hours",
        "Cinematic emotional",
        "rail",
        "dissolve",
        "ivory",
        "serif",
        (0.50, 0.83),
        0.78,
        0.16,
        0,
        0,
        0,
        "neon",
        "rnb ballad",
    ),
    (
        "brush-mark",
        "Brush Mark",
        "Handwritten brush",
        "brush",
        "stroke",
        "ivory",
        "serif",
        (0.67, 0.53),
        0.51,
        0.51,
        -6,
        0,
        0,
        "room",
        "indie pop",
    ),
    (
        "chalk-note",
        "Chalk Note",
        "Handwritten brush",
        "margin",
        "write",
        "chalk",
        "serif",
        (0.24, 0.47),
        0.42,
        0.64,
        7,
        0,
        0,
        "stairs",
        "indie alternative",
    ),
    (
        "split-poster",
        "Split Poster",
        "Editorial",
        "split",
        "cascade",
        "amber",
        "speed",
        (0.51, 0.47),
        0.91,
        0.66,
        0,
        0,
        0,
        "green",
        "rap pop",
    ),
]
NAMES = (
    "id",
    "title",
    "family",
    "layout",
    "motion",
    "material",
    "font",
    "anchor",
    "width",
    "height",
    "rotation",
    "perspective",
    "depth",
    "footage",
    "genres",
)
REGISTRY = {row[0]: dict(zip(NAMES, row)) for row in DESIGNS}
for r in REGISTRY.values():
    r.update(
        languages=["mn", "en"],
        genres=r["genres"].split(),
        occlusion=r["family"] == "Spatial underground" or r["id"] == "cutout-passage",
        purpose={
            "Spatial underground": "place words inside the scene, pass subject in front",
            "Editorial": "strong hierarchy with deliberate negative space",
            "Experimental Cyrillic": "disrupt the grid, preserve authentic glyphs",
            "Underground rap": "accent strong attacks and compact phrases",
            "Smooth motion": "controlled easing on melodic phrases",
            "Metallic luxury": "restrained highlights with rich letter surfaces",
            "Glitch": "short digital disturbances at attacks",
            "Masked": "reveal through a deliberate edge or subject",
            "Cinematic emotional": "leave breathing room and protect the face",
            "Handwritten brush": "human, tactile emphasis without a fake handwriting font",
        }[r["family"]],
        timing="Use supplied local word_times; anchor first word at or after zero. Short phrase entrance, hold, gentle exit. No speech transcription.",
        limitations="2.5D homography, not solved 3D scene geometry. For tracked placement supply normalized track_keys. Occlusion requires an aligned subject matte. Review framing and edges.",
        parameters=[
            "anchor",
            "plate_width",
            "plate_height",
            "rotation",
            "perspective",
            "depth",
            "font",
            "color",
            "accent",
            "word_times",
            "track_keys",
            "keyword_index",
            "entrance",
            "opacity",
        ],
        composition_rule="Use a short exact phrase, retain punctuation and case. Avoid face coverage; where available use a subject matte or move into negative space. Do not repeat the same entry several cues in a row.",
    )
DESCRIPTIONS = {k: r["title"] + " — " + r["purpose"] for k, r in REGISTRY.items()}


def ease(u):
    u = float(np.clip(u, 0, 1))
    return u * u * (3 - 2 * u)


def pop(u):
    x = float(np.clip(u, 0, 1)) - 1
    return 1 + 2.2 * x * x * x + 1.2 * x * x


def check(c, finite):
    r = REGISTRY[c["typography"]]
    for name, lo, hi in [
        ("plate_width", 0.12, 1.0),
        ("plate_height", 0.08, 0.95),
        ("rotation", -30, 30),
        ("perspective", -0.65, 0.65),
        ("depth", 0, 30),
        ("entrance", 0.08, 2),
    ]:
        if name in c:
            finite(c[name], name, lo, hi)
    for k in ["anchor"]:
        if k in c:
            if len(c[k]) != 2:
                raise ValueError("anchor expects x,y")
            for v in c[k]:
                finite(v, k, 0, 1)
    last = -1
    for key in c.get("track_keys", []):
        if len(key) != 3:
            raise ValueError("track_keys: [time,x,y]")
        t = finite(key[0], "track time", 0, c["end"] - c["start"])
        if t <= last:
            raise ValueError("track times must increase")
        for v in key[1:]:
            finite(v, "track offset", -1, 1)
        last = t
    if "keyword_index" in c and (
        type(c["keyword_index"]) is not int
        or not 0 <= c["keyword_index"] < len(c["text"].split())
    ):
        raise ValueError("keyword_index out of range")


def track(c, t):
    keys = c.get("track_keys", [])
    if not keys:
        return 0, 0
    return tuple(
        float(np.interp(t, [k[0] for k in keys], [k[i] for k in keys])) for i in [1, 2]
    )


@lru_cache(maxsize=256)
def glyph(text, face, w, h):
    from .typekit import path_for, font

    path = path_for(face, text)
    # fit tightly using each glyph's true bbox, including punctuation and Cyrillic diacritics
    lo, hi = 5, max(8, int(h * 1.8))
    while lo < hi:
        sz = (lo + hi + 1) // 2
        f = font(path, sz)
        a, b, x, y = f.getbbox(text)
        if x - a <= w and y - b <= h:
            lo = sz
        else:
            hi = sz - 1
    f = font(path, lo)
    a, b, x, y = f.getbbox(text)
    out = Image.new("L", (max(1, x - a + 4), max(1, y - b + 4)))
    ImageDraw.Draw(out).text((2 - a, 2 - b), text, font=f, fill=255)
    return out


def slots(words, r, W, H, keyword):
    n = len(words)
    k = keyword

    # Rectangles assign hierarchy without changing word sequence.
    def s(x, y, w, h, align="left", face=None):
        return (x * W, y * H, w * W, h * H, align, face or r["font"])

    L = r["layout"]
    if L == "wide":
        return [
            s(0.02, 0.06 + i * 0.88 / n, 0.96, 0.82 / n, "center") for i in range(n)
        ]
    if L in ("stack", "brush"):
        weights = [1.65 if i == k else 0.72 for i in range(n)]
        total = sum(weights)
        y = 0.035
        out = []
        for i, v in enumerate(weights):
            h = 0.91 * v / total
            out.append(
                s(
                    0.025 if i == k else 0.09,
                    y,
                    0.95 if i == k else 0.78,
                    h * 0.88,
                    "left" if i <= k else "right",
                    r["font"] if i == k else "serif",
                )
            )
            y += h
        return out
    if L == "split":
        if n == 1:
            return [s(0.03, 0.10, 0.94, 0.80, "center")]
        return [
            s(
                0.015 if i % 2 == 0 else 0.24,
                0.04 + i * 0.92 / n,
                0.74,
                0.85 / n,
                "left" if i % 2 == 0 else "right",
                "speed" if i != k else r["font"],
            )
            for i in range(n)
        ]
    if L in ("tower", "margin"):
        return [
            s(
                0.03,
                0.05 + i * 0.91 / n,
                0.94,
                (0.88 / n) * (0.95 if i == k or L == "tower" else 0.68),
                "left",
                r["font"] if i == k or L == "tower" else "serif",
            )
            for i in range(n)
        ]
    if L == "grid":
        rows = math.ceil(n / 2)
        return [
            s(
                0.03 + 0.49 * (i % 2),
                0.05 + 0.9 * (i // 2) / rows,
                0.43,
                0.78 / rows,
                "center",
            )
            for i in range(n)
        ]
    if L == "badge":
        return [
            s(0.07, 0.12 + i * 0.75 / n, 0.86, 0.66 / n, "center") for i in range(n)
        ]
    if L in ("rail", "strip"):
        weights = [max(1, len(w)) for w in words]
        total = sum(weights)
        x = 0.03
        out = []
        for weight in weights:
            wi = 0.94 * weight / total
            out.append(s(x, 0.12, wi * 0.91, 0.75, "center"))
            x += wi
        return out
    return [s(0.04, 0.06 + i * 0.88 / n, 0.92, 0.72 / n, "right") for i in range(n)]


PALETTES = {
    "ivory": ((244, 241, 226), (219, 218, 205)),
    "amber": ((251, 219, 97), (231, 154, 39)),
    "steel": ((223, 236, 237), (79, 100, 113)),
    "concrete": ((238, 237, 215), (148, 158, 149)),
    "shadow": ((250, 242, 210), (188, 176, 146)),
    "paper": ((245, 235, 211), (251, 244, 224)),
    "ink": ((235, 236, 224), (189, 196, 188)),
    "chrome": ((240, 249, 255), (58, 76, 94)),
    "gold": ((255, 242, 162), (153, 99, 39)),
    "cyan": ((162, 255, 240), (58, 186, 176)),
    "chalk": ((249, 243, 221), (195, 189, 174)),
}


def material(W, H, r, c, t):
    x, y = np.meshgrid(
        np.linspace(0, 1, W, dtype=np.float32), np.linspace(0, 1, H, dtype=np.float32)
    )
    mat = r["material"]
    a, b = map(np.array, PALETTES[mat])
    if "color" in c:
        a = np.array(ImageColor.getrgb(c["color"])[:3])
        if a.mean() < 85:
            b = np.round(a * 0.65 + 12)
    v = y * 0.48
    if mat in ("chrome", "gold", "steel"):
        v = np.clip(
            0.42 + 0.4 * np.sin(y * math.tau * 3.2) + 0.15 * np.cos(y * 18), 0, 1
        )
        v *= 1 - 0.95 * np.exp(-(((x + y * 0.35 - (t * 0.48) % 1.8 + 0.2) / 0.10) ** 2))
    elif mat in ("concrete", "chalk", "paper"):
        v = np.clip(v + 0.15 * (np.sin(x * 401 + y * 279) * np.cos(y * 727)), 0, 1)
    return np.clip(
        a[None, None, :] * (1 - v[:, :, None]) + b[None, None, :] * v[:, :, None],
        0,
        255,
    ).astype("uint8")


def draw(w, h, c, t, features):
    r = REGISTRY[c["typography"]].copy()
    r.update(
        {
            k: c[k]
            for k in ("font", "rotation", "perspective", "depth", "anchor")
            if k in c
        }
    )
    words = unicodedata.normalize("NFC", c["text"]).split()
    n = len(words)
    k = c.get("keyword_index", max(range(n), key=lambda i: len(words[i])))
    W = max(16, int(w * c.get("plate_width", r["width"])))
    H = max(16, int(h * c.get("plate_height", r["height"])))
    anchor = r["anchor"]
    dx, dy = track(c, t)
    cx = (anchor[0] + dx) * w
    cy = (anchor[1] + dy) * h
    duration = c["end"] - c["start"]
    entry = min(c.get("entrance", 0.5), duration * 0.6)
    timings = c.get(
        "word_times", [0.10 + i * min(0.18, duration * 0.40 / n) for i in range(n)]
    )
    # preserve lyric order and supplied word timing: each word gets its own entrance.
    plate = Image.new("RGBA", (W, H))
    mode = r["motion"]
    family = r["family"]
    accent = ImageColor.getrgb(c.get("accent", "#e0a83c"))[:3]
    geom = slots(words, r, W, H, k)
    texture = material(W, H, r, c, t)
    for i, (word, (x, y, ww, hh, align, face)) in enumerate(zip(words, geom)):
        age = t - timings[i]
        if age < 0:
            continue
        u = float(np.clip(age / entry, 0, 1))
        v = ease(u)
        m = glyph(word, face, max(8, int(ww)), max(8, int(hh)))
        gw, gh = m.size
        sc = 1
        ox = oy = 0
        opacity = min(1, u * 3)
        reveal = 1
        tilt = 0
        if mode in ("slam", "stamp"):
            sc = 0.70 + 0.30 * pop(u) if mode == "slam" else 1.40 - 0.40 * pop(u)
            oy = (1 - v) * hh * 0.45
        elif mode in ("rise", "cascade"):
            oy = (1 - v) * hh * 0.65
        elif mode == "slide":
            ox = (1 - v) * -W * 0.16
        elif mode == "plane":
            oy = (1 - v) * H * 0.30
            sc = 0.86 + 0.14 * v
        elif mode == "offset":
            ox = (1 - v) * W * 0.24 * (-1 if i % 2 else 1)
            tilt = (1 - v) * 12 * (-1 if i % 2 else 1)
        elif mode == "assemble":
            ox = (1 - v) * W * 0.20 * (-1 if i % 2 else 1)
            oy = (1 - v) * H * 0.14 * (-1 if i % 3 else 1)
            sc = 0.65 + 0.35 * v
        elif mode == "float":
            oy = (1 - v) * hh * 0.50
            sc = 0.92 + 0.08 * v
        elif mode == "spring":
            ox = (1 - pop(u)) * -W * 0.11
            sc = 0.82 + 0.18 * pop(u)
        elif mode in ("track", "breathe", "dissolve"):
            sc = 0.96 + 0.04 * v
            opacity = v
            oy = (1 - v) * hh * 0.15
        elif mode in ("shutter", "curtain", "wipe", "write"):
            reveal = v
            opacity = 1
        elif mode in ("glitch", "fracture"):
            glitch = (1 - v) * 0.9 + min(1, float(features.get("beat", 0))) * 0.45
            ox = math.sin(age * 89 + i) * W * 0.035 * glitch
            oy = (1 - v) * hh * 0.20
        elif mode == "stroke":
            oy = (1 - v) * hh * 0.30
            reveal = v
        elif mode == "shine":
            opacity = v
            sc = 0.92 + 0.08 * v
        newsize = (max(1, round(gw * sc)), max(1, round(gh * sc)))
        if newsize != m.size:
            m = m.resize(newsize, Image.Resampling.LANCZOS)
        if tilt:
            m = m.rotate(tilt, resample=Image.Resampling.BICUBIC, expand=True)
        if reveal < 1:
            a = np.asarray(m).copy()
            xx = np.arange(m.width)[None, :]
            if mode in ("shutter", "curtain"):
                ramp = np.clip(
                    (reveal * m.height - np.arange(m.height)[:, None] + 2) / 4, 0, 1
                )
            else:
                ramp = np.clip((reveal * m.width - xx + 2) / 4, 0, 1)
            m = Image.fromarray((a * ramp).astype("uint8"))
        if opacity < 1:
            m = m.point(lambda a: round(a * opacity))
        img = Image.new("L", (W, H))
        px = (
            x + (ww - m.width) / 2
            if align == "center"
            else x + ww - m.width if align == "right" else x
        )
        py = y + (hh - m.height) * 0.5
        img.paste(m, (round(px + ox), round(py + oy)))
        if (
            mode in ("slam", "slide", "offset", "assemble", "spring", "rise", "cascade")
            and 0.02 < u < 0.88
        ):
            # Short directional shutter sampling based on residual movement, not global image blur.
            a = np.asarray(img).astype(np.float32)
            dx = int(np.clip(ox * 0.18, -12, 12))
            dy = int(np.clip(oy * 0.18, -10, 10))
            if dx or dy:
                trail = a * 0.62
                for frac in (0.33, 0.66, 1):
                    shift = np.float32([[1, 0, dx * frac], [0, 1, dy * frac]])
                    trail += cv.warpAffine(a, shift, (W, H)) * (0.38 / 3)
                img = Image.fromarray(np.clip(trail, 0, 255).astype("uint8"))
        if mode == "glitch" or mode == "fracture":
            a = np.asarray(img).copy()
            strength = (1 - v) * 0.85 + float(features.get("beat", 0)) * 0.35
            for q in range(4):
                y0 = int((q + 0.15) * H / 4)
                y1 = min(H, y0 + max(2, H // 14))
                a[y0:y1] = np.roll(
                    a[y0:y1],
                    round(W * 0.06 * strength * math.sin(q * 8 + age * 51)),
                    axis=1,
                )
            img = Image.fromarray(a)
        if r["layout"] == "badge" or r["layout"] == "strip":
            draw = ImageDraw.Draw(plate)
            if r["layout"] == "badge":
                if i == 0:
                    draw.rounded_rectangle(
                        (2, 2, W - 3, H - 3),
                        radius=max(2, W // 30),
                        outline=(*accent, 230),
                        width=max(2, int(W * 0.012)),
                    )
            else:
                draw.rectangle(
                    (
                        round(x),
                        round(y + hh * 0.02),
                        round(x + ww),
                        round(y + hh * 0.98),
                    ),
                    fill=(12, 16, 19, 210),
                )
        # Soft shadow and extrusion use the same glyph mask, never synthesize glyphs.
        if r["depth"]:
            depth = max(1, int(r["depth"] * h / 540))
            for z in range(depth, 0, -max(1, depth // 5)):
                shifted = Image.new("L", (W, H))
                shifted.paste(img, (z // 2, z))
                solid = Image.new("RGBA", (W, H), (22, 32, 33, 255))
                solid.putalpha(shifted)
                plate.alpha_composite(solid)
        if family == "Glitch":
            for color, delta in [((225, 53, 80), -3), ((48, 220, 232), 4)]:
                shifted = Image.new("L", (W, H))
                shifted.paste(
                    img,
                    (
                        round(
                            delta * (1 - v + float(features.get("beat", 0))) * h / 360
                        ),
                        0,
                    ),
                )
                shadow = Image.new("RGBA", (W, H), (*color, 255))
                shadow.putalpha(shifted)
                plate.alpha_composite(shadow)
        elif family != "Cinematic emotional":
            shade = img.filter(ImageFilter.GaussianBlur(max(1, h * 0.004)))
            shadow = Image.new("RGBA", (W, H), (8, 12, 15, 255))
            shadow.putalpha(shade.point(lambda a: round(a * 0.70)))
            plate.alpha_composite(shadow)
        if r["layout"] == "brush" and i == k:
            # tapered irregular swash behind keyword, animated from left to right
            length = (ww * 0.88) * v
            bx = max(2, px - 6)
            by = py + m.height * 0.86
            ImageDraw.Draw(plate).polygon(
                [
                    (bx, by - 4),
                    (bx + length, by - 8),
                    (bx + length * 0.94, by + 7),
                    (bx, by + 10),
                ],
                fill=(*accent, 230),
            )
        glyph_rgba = Image.fromarray(texture).convert("RGBA")
        glyph_rgba.putalpha(img)
        plate.alpha_composite(glyph_rgba)
    # project a flat letter plate onto an editable perspective quad.
    theta = math.radians(r["rotation"])
    persp = r["perspective"]
    coords = np.array(
        [[-W / 2, -H / 2], [W / 2, -H / 2], [W / 2, H / 2], [-W / 2, H / 2]], np.float32
    )
    coords[:, 1] *= 1 + persp * coords[:, 0] / max(1, W / 2) * 0.65
    coords[:, 0] *= 1 + persp * coords[:, 1] / max(1, H / 2) * 0.22
    if mode == "plane":
        coords[:2, 0] *= 0.80
        coords[:, 1] *= 0.86
    rot = np.array(
        [[math.cos(theta), -math.sin(theta)], [math.sin(theta), math.cos(theta)]],
        np.float32,
    )
    dst = np.float32(coords @ rot.T + [cx, cy])
    # Fit the transformed plate, including its full tilt and projection, into safe framing.
    safe = np.float32([math.ceil(0.052 * w), math.ceil(0.052 * h)])
    span = dst.max(axis=0) - dst.min(axis=0)
    scale = min(1.0, *((np.array([w, h]) - 2 * safe) / np.maximum(span, 1)))
    dst = (dst - [cx, cy]) * scale + [cx, cy]
    dst += np.maximum(safe - dst.min(axis=0), 0)
    dst -= np.maximum(dst.max(axis=0) - (np.array([w, h]) - safe), 0)
    dst = dst.astype(np.float32)
    src = np.float32([[0, 0], [W - 1, 0], [W - 1, H - 1], [0, H - 1]])
    mat = cv.getPerspectiveTransform(src, dst)
    arr = np.asarray(plate).astype(np.float32) / 255
    arr[:, :, :3] *= arr[:, :, 3:4]
    war = cv.warpPerspective(
        arr, mat, (w, h), flags=cv.INTER_LINEAR, borderMode=cv.BORDER_CONSTANT
    )
    # premultiplied interpolation avoids dark fringes on transformed plates
    war[:, :, :3] /= np.maximum(war[:, :, 3:4], 1e-6)
    if duration - t < 0.18:
        war[:, :, 3] *= ease((duration - t) / 0.18)
    return Image.fromarray(np.clip(war * 255, 0, 255).astype(np.uint8), "RGBA")


def choose(text, pool, strength, mood, box=None, recent=(), genre=None):
    """Deterministic score, no invented lyrics or random cycling.
    box = normalized occupied rectangle. Reject full overlays with no negative space."""
    words = text.split()
    n = len(words)
    options = [REGISTRY[i] for i in pool if i in REGISTRY]
    if not options:
        return None

    def score(r):
        family = r["family"]
        s = 1.4 if genre in r["genres"] else 0
        if family in ("Underground rap", "Spatial underground", "Glitch"):
            s += 2.5 * strength
        if family in ("Cinematic emotional", "Smooth motion", "Metallic luxury"):
            s += 2.5 * (1 - strength)
        if mood in ("sad", "emotional", "melancholic", "calm"):
            s += 2.4 * (family == "Cinematic emotional")
        if n > 4:
            s += 1.7 * (r["layout"] in ("tower", "margin", "stack")) - 1.3 * (
                r["layout"] == "rail"
            )
        if n <= 2:
            s += 1.3 * (r["layout"] in ("wide", "split", "stack"))
        if box:
            x, y, X, Y = box
            cx, cy = r["anchor"]
            w, h = r["width"], r["height"]
            overlap = max(0, min(X, cx + w / 2) - max(x, cx - w / 2)) * max(
                0, min(Y, cy + h / 2) - max(y, cy - h / 2)
            )
            s -= 3 * overlap / max(0.01, w * h)
        if r["id"] in recent:
            s -= 4.5
        if recent and REGISTRY.get(recent[-1], {}).get("motion") == r["motion"]:
            s -= 1.2
        return s

    return max(options, key=score)["id"]
