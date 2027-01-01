"""Bilingual caption compositor. All times are local seconds, including word starts."""

import math, unicodedata
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageColor, ImageChops
from fontTools.ttLib import TTFont

FACES = {
    "bold": "Sans-Bold",
    "speed": "SansCondensed-BoldOblique",
    "serif": "Serif-Italic",
    "mono": "SansMono-Bold",
}
DIR = Path(__file__).parent / "fonts"
STYLES = {
    "impact": "A compressed headline punches in and settles over the downbeat.",
    "karaoke": "A hot color follows the active word. Tune word_times to the vocal.",
    "marker": "A highlighter tracks each word against a black keyline.",
    "word-cut": "One word at a time, cut at the cue boundaries.",
    "subtitle": "An italic line rises gently out of the shadows.",
    "terminal": "A monospaced typewriter with a blinking insertion point.",
    "glitch-type": "Offset red and cyan plates shear into registration.",
    "chrome": "A brushed-metal gradient reflects a moving light band.",
    "afterglow": "A thin cyan line lights up with a soft colored halo.",
    "extrude": "Solid offset layers pull forward into a dimensional title.",
    "hollow": "A heavy outline draws on with a clean transparent interior.",
    "paste-up": "Independently rotated paper letters alternate light and dark ink.",
    "tracker": "Wide letter spacing settles into a compact logo.",
    "ripple": "A traveling wave lifts successive letters.",
    "decode": "Scrambled glyphs resolve from the left edge.",
    "focus": "The line comes into focus with a gentle opacity ramp.",
    "curtain": "A moving matte reveals the line from its center.",
    "stomp": "Successive words land with a small overshoot.",
    "headliner": "A wide italic title stretches from a narrow strip.",
    "bulletin": "A red editorial banner grows behind condensed type.",
    "echo-type": "Two colored type shadows trail the leading edge.",
    "ledger": "A restrained lowercase serif line with a growing underline.",
    "carbon": "Rough toner knocks holes into an off-white letterpress print.",
    "slice-type": "Offset horizontal cuts converge into solid type.",
    "split-type": "Alternating letters slide in from opposite directions.",
    "cue-card": "A dark pill expands behind crisp white captions.",
    "pulse": "Type swells with the beat envelope, with a gentle silent fallback.",
    "outline-fill": "A solid ink fill rises through an outlined silhouette.",
}


from . import type04

STYLES.update(type04.DESCRIPTIONS)


@lru_cache(maxsize=12)
def charset(path):
    with TTFont(path, lazy=True) as font:
        return frozenset(font.getBestCmap())


def path_for(face, text):
    for name in dict.fromkeys([face, "bold", "serif", "mono"]):
        if name not in FACES:
            continue
        path = DIR / ("DejaVu" + FACES[name] + ".ttf")
        if path.is_file() and all(
            ord(x) in charset(path) for x in text if not x.isspace()
        ):
            return str(path)
    raise ValueError(
        "No bundled font covers the entire line. Check characters and installed faces."
    )


@lru_cache(maxsize=96)
def font(path, size):
    return ImageFont.truetype(path, size)


def rgb(c):
    return ImageColor.getrgb(c)[:3]


def smooth(u):
    u = max(0, min(1, u))
    return u * u * (3 - 2 * u)


def write(draw, xy, t, f, color, outline=0, stroke=(12, 12, 17)):
    draw.text(
        xy, t, font=f, anchor="ls", fill=color, stroke_width=outline, stroke_fill=stroke
    )


def words_at(c, t):
    words = c["text"].split()
    starts = c.get("word_times") or [
        i * (c["end"] - c["start"]) / len(words) for i in range(len(words))
    ]
    return sum(v <= t + 1e-8 for v in starts) - 1, starts


def layout(text, path, size, width, height, spacing, leading):
    # Preserve explicit line boundaries and wrap on word boundaries, shrinking for long words.
    for sz in range(max(8, size), 6, -1):
        f = font(path, sz)
        adv = lambda s: f.getlength(s) + max(0, len(s) - 1) * spacing * sz
        lines = []
        for raw in text.splitlines():
            line = ""
            for word in raw.split():
                trial = (line + " " + word).strip()
                if line and adv(trial) > width:
                    lines.append(line)
                    line = word
                else:
                    line = trial
            if line:
                lines.append(line)
        lh = math.ceil(sz * leading)
        if lines and max(map(adv, lines)) <= width and lh * len(lines) <= height:
            return lines, sz, lh
    raise ValueError("Caption is too long. Split it into shorter cues.")


def draw_type(w, h, c, t, features):
    style = c["typography"]
    if style in type04.REGISTRY:
        return type04.draw(w, h, c, t, features)
    text = unicodedata.normalize("NFC", c["text"]).strip()
    if not text:
        raise ValueError("Empty caption")
    face = (
        "serif"
        if style in ("subtitle", "ledger")
        else (
            "mono"
            if style in ("terminal", "decode")
            else (
                "speed"
                if style in ("impact", "headliner", "bulletin", "carbon")
                else "bold"
            )
        )
    )
    path = path_for(c.get("font", face), text)
    active, starts = words_at(c, t)
    z = t / (c["end"] - c["start"])
    intro = smooth(z / 0.31)
    animate = smooth(z / 0.68)
    if style == "word-cut":
        if active < 0:
            return Image.new("RGBA", (w, h))
        text = text.split()[active]
        intro = smooth((t - starts[active]) / 0.1)
    spacing = c.get("tracking", 0) + (
        0.30 * (1 - intro)
        if style == "tracker"
        else 0.095 if style == "paste-up" else 0
    )
    amount = c.get(
        "size", 0.09 if style in ("subtitle", "ledger", "cue-card") else 0.165
    )
    size = int(min(h * amount, w * amount * 0.95))
    lines, sz, lh = layout(
        text, path, size, 0.775 * w, 0.66 * h, spacing, c.get("leading", 1.26)
    )
    fg = rgb(c.get("color", "#fff9eb"))
    accent = rgb(c.get("accent", "#dfff36"))
    black = (12, 13, 16)
    sw = max(1, round(sz * 0.035))
    margin = round(sz * 0.44)
    f = font(path, sz)
    plane = Image.new("RGBA", (w, lh * len(lines) + 2 * margin))
    d = ImageDraw.Draw(plane)
    rng = np.random.default_rng(c.get("seed", 17))
    nchar = sum(len(s) for s in lines)
    idx = 0
    wi = 0
    for row, s in enumerate(lines):
        base = margin + int(sz * 0.96) + row * lh
        width = f.getlength(s) + spacing * sz * (len(s) - 1)
        x = {"left": 0.1 * w, "center": (w - width) / 2, "right": 0.9 * w - width}[
            c.get("align", "center")
        ]
        if style in ("bulletin", "cue-card"):
            xx = x - 0.22 * sz
            d.rounded_rectangle(
                (
                    xx,
                    base - 0.99 * sz,
                    xx + max(1, (width + 0.44 * sz) * intro),
                    base + 0.24 * sz,
                ),
                radius=sz * 0.23 if style == "cue-card" else 0,
                fill=(12, 13, 16, 233) if style == "cue-card" else (211, 34, 33),
            )
        if style == "ledger":
            d.line(
                (x, base + 0.15 * sz, x + width * animate, base + 0.15 * sz),
                fill=accent,
                width=sw,
            )
        if style in ("marker", "karaoke", "stomp"):
            pos = 0
            for word in s.split():
                left = x + f.getlength(s[:pos])
                right = left + f.getlength(word)
                hot = wi == active
                if style == "marker" and hot:
                    d.rounded_rectangle(
                        (
                            left - sz * 0.058,
                            base - sz * 0.88,
                            right + sz * 0.058,
                            base + 0.17 * sz,
                        ),
                        radius=sw,
                        fill=accent,
                    )
                if style != "stomp" or wi <= active:
                    dy = (
                        -0.2
                        * sz
                        * math.sin(math.pi * min(1, max(0, (t - starts[wi]) / 0.2)))
                        if style == "stomp"
                        else 0
                    )
                    write(
                        d,
                        (left, base + dy),
                        word,
                        f,
                        black if hot and style == "marker" else accent if hot else fg,
                        0 if hot and style == "marker" else sw,
                    )
                wi += 1
                pos += len(word) + 1
        elif (
            style
            in ("paste-up", "ripple", "split-type", "terminal", "decode", "tracker")
            or spacing != 0
        ):
            for j, ch in enumerate(s):
                xx = x + f.getlength(s[: j + 1]) - f.getlength(ch) + spacing * sz * j
                phase = idx / max(1, nchar)
                idx += 1
                if ch == " ":
                    continue
                if style == "terminal" and phase > z * 1.45:
                    continue
                if style == "decode" and phase > z * 1.7:
                    ch = "ЖҮӨ7MZ3XАЙ"[int((idx * 7 + t * 29) % 10)]
                if style == "paste-up":
                    ww = round(f.getlength(ch) + 0.08 * sz)
                    tile = Image.new(
                        "RGBA",
                        (ww, round(sz * 1.15)),
                        [fg, black, accent, fg, black][idx % 5],
                    )
                    write(
                        ImageDraw.Draw(tile),
                        (0.035 * sz, sz * 0.91),
                        ch,
                        f,
                        fg if idx % 5 in (1, 4) else black,
                    )
                    tile = tile.rotate(
                        rng.uniform(-7, 7), Image.Resampling.BICUBIC, expand=True
                    )
                    plane.alpha_composite(
                        tile,
                        (
                            round(xx),
                            round(base - 0.98 * sz + sz * rng.uniform(-0.05, 0.05)),
                        ),
                    )
                else:
                    dy = (
                        0.15 * sz * math.sin(phase * 8 + z * 8)
                        if style == "ripple"
                        else (
                            0.38 * sz * (1 - intro) * (-1) ** idx
                            if style == "split-type"
                            else 0
                        )
                    )
                    write(d, (xx, base + dy), ch, f, fg, sw)
                    if (
                        style == "terminal"
                        and int(z * 1.45 * nchar) == idx - 1
                        and int(t * 8) % 2 == 0
                    ):
                        end = xx + f.getlength(ch)
                        d.line(
                            (end, base, end, base - 0.8 * sz), fill=accent, width=sw * 2
                        )
        else:
            if style == "extrude":
                for j in range(round(sz * (0.18 + 0.08 * intro)), 0, -1):
                    write(d, (x + j, base + j), s, f, (145, 37, 32), sw, black)
            if style in ("echo-type", "glitch-type"):
                shift = sz * (0.25 * (1 - intro) + 0.045)
                for sign, col in [(-1, (38, 224, 230)), (1, (255, 44, 55))]:
                    write(
                        d,
                        (
                            x + sign * shift,
                            base + (sign * shift * 0.6 if style == "echo-type" else 0),
                        ),
                        s,
                        f,
                        col,
                    )
            if style in ("hollow", "outline-fill", "afterglow"):
                write(d, (x, base), s, f, (0, 0, 0, 0), sw, fg)
            else:
                write(d, (x, base), s, f, fg, sw)
    if style in (
        "afterglow",
        "outline-fill",
        "chrome",
        "carbon",
        "glitch-type",
        "slice-type",
    ):
        a = np.array(plane)
        H = plane.height
        if style == "afterglow":
            tint = Image.new("RGBA", plane.size, accent)
            tint.putalpha(
                plane.getchannel("A")
                .filter(ImageFilter.GaussianBlur(max(2, 0.064 * sz)))
                .point(lambda v: min(255, 4 * v))
            )
            plane = Image.alpha_composite(tint, plane)
        elif style == "outline-fill":
            mask = plane.getchannel("A")
            fill = Image.new("L", plane.size)
            for row, s in enumerate(lines):
                left = {
                    "left": 0.1 * w,
                    "center": (w - f.getlength(s)) / 2,
                    "right": 0.9 * w - f.getlength(s),
                }[c.get("align", "center")]
                write(
                    ImageDraw.Draw(fill),
                    (left, margin + int(sz * 0.96) + row * lh),
                    s,
                    f,
                    255,
                )
            fill.paste(0, (0, 0, w, round(H * (1 - z))))
            ink = Image.new("RGBA", plane.size, accent)
            ink.putalpha(fill)
            plane = Image.alpha_composite(plane, ink)
        else:
            if style == "chrome":
                y, x = np.ogrid[:H, :w]
                k = ((y - margin + x * 0.025 + z * lh * 0.2) % lh) / lh
                colors = [
                    [104, 128, 164],
                    [248, 249, 252],
                    [86, 112, 144],
                    [12, 22, 40],
                    [227, 255, 255],
                    [130, 142, 160],
                    [255, 234, 221],
                ]
                for m in range(3):
                    a[:, :, m] = np.interp(
                        k, [0, 0.23, 0.46, 0.49, 0.53, 0.77, 1], [v[m] for v in colors]
                    )
            if style == "carbon":
                a[:, :, 3][rng.random((H, w)) < 0.16] = 0
                for _ in range(22):
                    xx = int(rng.random() * w)
                    yy = int(rng.random() * H)
                    a[yy : yy + sw, xx : xx + int(rng.random() * sz), 3] //= 3
            if style in ("glitch-type", "slice-type"):
                for i in range(5):
                    y = int(H * (0.25 + i * 0.11))
                    dx = round(
                        (1 - intro + 0.11)
                        * sz
                        * 0.31
                        * (-1) ** (i + int(t * 12) if style == "glitch-type" else i)
                    )
                    a[y : y + max(1, sz // 10)] = np.roll(
                        a[y : y + max(1, sz // 10)], dx, 1
                    )
            plane = Image.fromarray(a)
    box = plane.getbbox()
    if not box:
        return Image.new("RGBA", (w, h))
    if style == "focus":
        plane = plane.filter(ImageFilter.GaussianBlur((1 - intro) * 0.12 * sz))
    if style in ("curtain", "hollow"):
        l, r = (
            (0.5 - 0.5 * intro, 0.5 + 0.5 * intro) if style == "curtain" else (0, intro)
        )
        plane.paste((0, 0, 0, 0), (0, 0, round(w * l), plane.height))
        plane.paste((0, 0, 0, 0), (round(w * r), 0, w, plane.height))
    # Crop around the layout, not around the revealed characters. Avoid moving the typewriter origin.
    if style in (
        "terminal",
        "stomp",
        "curtain",
        "hollow",
        "decode",
        "outline-fill",
        "bulletin",
        "cue-card",
    ):
        box = (round(w * 0.055), 0, round(w * 0.945), plane.height)
    clip = plane.crop(box)
    scale = 1
    if style in ("impact", "word-cut"):
        scale = 0.72 + 0.28 * intro + 0.16 * math.sin(math.pi * intro)
    if style == "pulse":
        scale = 0.92 + 0.09 * max(
            features.get("beat", 0), 0.32 * (1 + math.cos(z * math.tau * 3))
        )
    sx = scale * (0.42 + 0.58 * intro if style == "headliner" else 1)
    sy = scale * (0.55 + 0.45 * intro if style == "headliner" else 1)
    if style == "subtitle":
        sy *= 0.98
    fit = min(1, w * 0.88 / (clip.width * sx), h * 0.84 / (clip.height * sy))
    ww, hh = max(1, round(clip.width * sx * fit)), max(1, round(clip.height * sy * fit))
    if (ww, hh) != clip.size:
        clip = clip.resize((ww, hh), Image.Resampling.LANCZOS)
    if style in ("subtitle", "focus", "bulletin", "cue-card"):
        clip.putalpha(clip.getchannel("A").point(lambda a: round(a * intro)))
    cx = (box[0] + box[2]) * 0.5
    cy = {"top": 0.18, "center": 0.5, "bottom": 0.79}[c.get("position", "bottom")]
    if style == "subtitle":
        cy += 0.041 * (1 - intro)
    xx = max(math.ceil(0.055 * w), min(round(cx - ww / 2), int(0.945 * w) - ww))
    yy = max(math.ceil(0.06 * h), min(round(cy * h - hh / 2), int(0.94 * h) - hh))
    out = Image.new("RGBA", (w, h))
    out.alpha_composite(clip, (xx, yy))
    return out
