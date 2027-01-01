"""CPU image operators. RGB in memory, premultiplied assets composited by the timeline."""

import math
from functools import lru_cache
import cv2 as cv
import numpy as np
from PIL import Image

cv.setNumThreads(1)
BORDER = cv.BORDER_REFLECT_101
FX = {
    "rgb-split": "Move red and blue plates in opposite directions.",
    "tear": "Stagger short horizontal strips with a seeded signal fault.",
    "blocks": "Break the frame into offset rectangular prediction blocks.",
    "sort": "Reorder bright pixels inside selected scan rows by luminance.",
    "signal": "Bend the picture around a rolling band of interference.",
    "crt": "Curve the screen behind a fine phosphor grille.",
    "vhs": "Bleed chroma through a soft, jittering tape signal.",
    "gate": "Weave the frame and add seeded vertical emulsion scratches.",
    "leak": "Move a warm optical flare in from the film edge.",
    "halation": "Scatter red light around bright detail.",
    "grain-film": "Add fine luminance texture with stable per-frame seeds.",
    "half-tone": "Convert local luminance to weighted print dots.",
    "xerox": "Combine an adaptive threshold with high-contrast toner noise.",
    "poster": "Quantize the color channels into hard graphic planes.",
    "neon-edge": "Isolate outlines with a two-tone electric halo.",
    "ink": "Lay adaptive dark outlines over a smoothed, quantized image.",
    "negative": "Invert the image as a photographic color negative.",
    "heat": "Map light values onto a thermal palette.",
    "duo": "Map shadows to ink and highlights to sulfur yellow.",
    "silhouette": "Separate the subject into light and ink by luminance.",
    "mirror": "Fold the composition at the center line.",
    "kaleido": "Fold nine mirrored wedges around a turning axis.",
    "liquify": "Bend coordinates with a pair of traveling sine waves.",
    "fisheye": "Expand the center with a radial lens map.",
    "contact": "Repeat a moving exposure across three film windows.",
    "prism": "Offset triangular shards along diagonals.",
    "mosaic": "Reduce the picture to square sampling cells.",
    "fog": "Bloom highlights across a low-contrast diffusion veil.",
    "streak": "Stretch highlights horizontally for an anamorphic flare.",
    "sketch": "Use a blurred negative as a pencil dodge mask.",
    "newsprint": "Lay a repeating diagonal hatch across printed tones.",
    "pixel-drift": "Hold moving blocks of the previous image as digital residue.",
    "double": "Screen a mirrored second exposure into the frame.",
    "frame": "Float an inset print over a defocused background.",
    "soft-matte": "Darken the perimeter around a moving elliptical pool of light.",
    "ghost": "Blend offset cyan and red time samples from the preceding frame.",
    "feedback": "Re-inject a magnified copy of the previous output.",
    "solar": "Reverse the brightest tones around a curved exposure threshold.",
    "edge-light": "Turn a horizontal luminance gradient into embossed relief.",
    "scan": "Sweep a bright scanning bar across the image.",
}
MOTION = {
    "whip": "Whip the picture sideways with directional smearing.",
    "snap": "Punch into the frame on a sharp, decaying zoom.",
    "handheld": "Layer low-frequency camera drift and roll.",
    "shock": "A fast, damped impact shake settles into place.",
    "radial": "Accumulate seven focal lengths around the optical center.",
    "drift": "A slow lateral tracking move with overscan.",
    "roll": "Bank the frame back and forth around its optical center.",
    "shutter": "Average a short series of angular exposures.",
    "echo": "Build a three-exposure trail from adjacent frames.",
    "drag": "Drag the image along a single diagonal shutter path.",
}
TIME = {
    "ramp": "An eased acceleration followed by a held landing.",
    "rewind": "Read the source in reverse.",
    "freeze": "Stop time halfway through the shot.",
    "stutter": "Hold successive samples in rhythmic steps.",
    "boomerang": "Drive forward, then retrace the same frames.",
}
# Per-look tone anchors, chroma and contrast. Each matrix is applied in RGB display space.
LOOKS = {
    "noir": ("#030409", "#faf7eb", 0, 1.36),
    "steel": ("#071422", "#c1e8ff", 0.68, 1.19),
    "ember": ("#180815", "#ffcc87", 0.96, 1.15),
    "algae": ("#031913", "#dcff97", 0.59, 1.31),
    "bleach": ("#040909", "#fffbda", 0.41, 1.68),
    "candy": ("#392653", "#ffe6f3", 0.86, 0.95),
    "copper": ("#051d25", "#ffc47e", 0.7, 1.26),
    "carbon-blue": ("#081746", "#afe9ff", 0.18, 1.37),
    "news": ("#231e19", "#ffedc9", 0.08, 1.09),
    "ruby": ("#17051d", "#ff5455", 0.28, 1.5),
    "silver": ("#101324", "#dee6ff", 0, 0.93),
    "arctic": ("#052b37", "#96fff1", 0.7, 1.31),
    "sunset": ("#270d44", "#ffab6c", 1.27, 1.21),
    "frost": ("#284153", "#ffffed", 0.46, 0.93),
    "orchid": ("#140f40", "#ffa6e7", 1.4, 1.17),
    "citrus": ("#1d1d05", "#fff689", 1.15, 1.18),
    "mercury": ("#272630", "#fffbf0", 0.52, 1.06),
    "infra": ("#16090e", "#ff5b29", 1.43, 1.31),
    "lavender": ("#40374e", "#e7dcff", 0.31, 0.92),
    "tungsten": ("#331905", "#ffefb7", 1.09, 1.23),
    "cyanotype": ("#0b0f2b", "#63ddeb", 0, 1.23),
    "plum": ("#270923", "#fbdfce", 0.51, 1.27),
    "acid": ("#152021", "#dcff42", 1.7, 1.4),
    "pearl": ("#353133", "#fffaff", 0.32, 0.95),
    "crush": ("#020203", "#ffffff", 1.28, 1.58),
}
CUTS = {
    "dissolve": "Crossfade both plates in display space.",
    "whip-cut": "Slide the outgoing and incoming scenes along one axis.",
    "push-up": "Push one frame up with the next.",
    "luma": "Open the new frame in order of incoming brightness.",
    "iris-cut": "Open a soft circular reveal.",
    "blinds": "Alternate a bank of vertical shutters.",
    "split": "Open a pair of central doors.",
    "diagonal": "Sweep across both axes.",
    "diamond": "Expand a diamond aperture.",
    "clock": "Turn a radial matte clockwise.",
    "tiles": "Reveal a seeded mosaic one group at a time.",
    "tape-cut": "Roll a noisy tape splice down the screen.",
    "crash": "Meet both scenes at a sudden change of focal length.",
    "spin": "Rotate the outgoing and incoming plates in opposite arcs.",
    "defocus": "Rack both plates through a shared blur.",
    "burn": "Sweep a hot film edge across the edit.",
    "ripple-cut": "Send concentric distortion out from the center.",
    "glitch-cut": "Stagger horizontal slices and split the channels.",
    "page": "Fold a narrowing page over the next frame.",
    "shred": "Pull alternating horizontal strips in from opposite sides.",
}


def u8(a):
    return np.clip(a, 0, 255).astype(np.uint8)


def gray(a):
    return cv.cvtColor(a, cv.COLOR_RGB2GRAY)


def blur(a, s):
    return cv.GaussianBlur(a, (0, 0), max(0.35, s))


def mix(a, b, k):
    return cv.addWeighted(a, 1 - k, b, k, 0)


def lens(a, scale=1, angle=0, x=0, y=0):
    h, w = a.shape[:2]
    m = cv.getRotationMatrix2D((w / 2, h / 2), angle, scale)
    m[:, 2] += [x * w, y * h]
    return cv.warpAffine(a, m, (w, h), borderMode=BORDER)


@lru_cache(maxsize=4)
def grid(w, h):
    y, x = np.mgrid[:h, :w].astype("f")
    return x, y


def remap(a, x, y):
    return cv.remap(a, x.astype("f"), y.astype("f"), cv.INTER_LINEAR, borderMode=BORDER)


def split(a, n):
    b = a.copy()
    b[:, :, 0] = np.roll(a[:, :, 0], n, 1)
    b[:, :, 2] = np.roll(a[:, :, 2], -n, 1)
    return b


def triple(v):
    return cv.cvtColor(v, cv.COLOR_GRAY2RGB)


def color(code):
    return np.frombuffer(bytes.fromhex(code[1:]), dtype="u1").astype("f")


@lru_cache(maxsize=32)
def tone(k):
    lo, hi, sat, contrast = LOOKS[k]
    v = np.clip((np.arange(256) / 255 - 0.5) * contrast + 0.5, 0, 1)
    return u8(color(lo) + (color(hi) - color(lo)) * v[:, None]).reshape(256, 1, 3), sat


def grade(a, k):
    lut, sat = tone(k)
    m = cv.addWeighted(a, sat, triple(gray(a)), 1 - sat, 0)
    return cv.LUT(m, lut)


def process(img, k, t, strength, seed, state, frame, beat):
    a = np.asarray(img.convert("RGB"))
    h, w = a.shape[:2]
    x, y = grid(w, h)
    r = np.random.default_rng(seed + int(t * 18 + 1e-6))
    u = t * math.tau
    n = max(1, int(w * 0.016))
    m = max(1, round(h / 210))
    if k in LOOKS:
        b = grade(a, k)
    elif k == "rgb-split":
        b = split(a, round(n * (1 + 0.4 * math.sin(3 * u))))
    elif k in ("tear", "blocks"):
        b = a.copy()
        for _ in range(14 if k == "tear" else 38):
            y0 = r.integers(h)
            x0 = 0 if k == "tear" else r.integers(w)
            H = r.integers(1, max(3, int(h * (0.037 if k == "tear" else 0.12))))
            W = w if k == "tear" else r.integers(w // 24, w // 5)
            b[y0 : y0 + H, x0 : x0 + W] = np.roll(
                a[y0 : y0 + H], int(w * r.uniform(-0.13, 0.13)), 1
            )[:, x0 : x0 + W]
    elif k == "sort":
        b = a.copy()
        v = gray(a)
        for j in range(0, h, 3 * m):
            if (j // (3 * m) + int(t * 7)) % 4 == 0:
                continue
            ids = np.flatnonzero(v[j] > 35)
            b[j : j + 3 * m, ids] = a[j : j + 3 * m, ids[np.argsort(v[j, ids])]]
    elif k == "signal":
        off = np.exp(-(((y / h - (t * 0.63 % 1)) / 0.14) ** 2))
        b = remap(a, x + w * 0.112 * off * np.sin(y * 0.13 + u), y)
    elif k in ("crt", "fisheye"):
        dx = x - w / 2
        dy = y - h / 2
        rad = (dx / w) ** 2 + (dy / h) ** 2
        q = 1 + (0.66 if k == "crt" else -0.78) * rad
        b = remap(a, w / 2 + dx * q, h / 2 + dy * q)
        if k == "crt":
            b = u8(b * (0.97 - 0.31 * (y % 3 == 0) - 0.12 * (x % 3 == 0))[..., None])
    elif k == "vhs":
        v = cv.cvtColor(a, cv.COLOR_RGB2YCrCb)
        v[:, :, 1:] = cv.blur(np.roll(v[:, :, 1:], n, 1), (2 * n + 1, 3))
        b = cv.cvtColor(v, cv.COLOR_YCrCb2RGB)
        b = remap(
            b, x + m * 2 * np.sin(y * 0.052 + u) + r.normal(0, m * 0.6, (h, 1)), y
        )
        b[::3] = cv.convertScaleAbs(b[::3], alpha=0.72)
    elif k == "gate":
        b = lens(a, 1.015, 0, r.uniform(-0.006, 0.006), r.uniform(-0.009, 0.009))
        for _ in range(8):
            j = r.integers(w)
            b[:, j] = u8(b[:, j].astype(int) + r.integers(20, 70))
        for _ in range(42):
            cv.circle(
                b, (int(r.integers(w)), int(r.integers(h))), m, (205, 205, 181), -1
            )
    elif k == "leak":
        d = ((x / w - 0.14 - 0.22 * math.sin(u * 0.23) + 0.12 * y / h) / 0.23) ** 2 + (
            (y / h - 0.85) / 0.77
        ) ** 2
        b = u8(a + np.exp(-d)[..., None] * np.array([241, 84, 23], dtype="f"))
    elif k in ("halation", "fog", "streak"):
        v = cv.subtract(gray(a), 75)
        if k == "streak":
            v = cv.blur(v, (max(5, w // 3), 3))
        else:
            v = blur(v, h * (0.013 if k == "halation" else 0.042))
        col = {
            "halation": [1.5, 0.14, 0.04],
            "fog": [1.25, 1.2, 1.12],
            "streak": [0.36, 1.0, 2.8],
        }[k]
        b = u8(a + v[..., None] * np.array(col, dtype="f") + (18 if k == "fog" else 0))
    elif k == "grain-film":
        b = u8(a + r.normal(0, 24, (h, w, 1)).astype("f"))
    elif k == "half-tone":
        d = max(4, round(h * 0.019))
        ink = gray(cv.blur(a, (d, d))) / 255
        dots = ((x + y) % (d * 2) / d - 1) ** 2 + ((x - y) % (d * 2) / d - 1) ** 2
        b = np.where(
            (dots < ink * 1.45)[..., None], [246, 215, 160], [26, 21, 32]
        ).astype("uint8")
    elif k == "xerox":
        g = gray(a)
        v = cv.adaptiveThreshold(
            g, 241, cv.ADAPTIVE_THRESH_GAUSSIAN_C, cv.THRESH_BINARY, 37, -4
        )
        b = triple(u8(v + r.normal(0, 19, (h, w))))
    elif k == "poster":
        b = (a // 51) * 51
    elif k == "neon-edge":
        v = cv.Canny(a, 55, 125)
        v = cv.dilate(v, np.ones((m + 1, m + 1), "u1"))
        b = cv.merge(
            [np.roll(v, 2 * m, 1), cv.add(v, blur(v, 3 * m)), cv.add(v, blur(v, 2 * m))]
        )
    elif k == "ink":
        v = cv.adaptiveThreshold(
            cv.medianBlur(gray(a), 5),
            255,
            cv.ADAPTIVE_THRESH_MEAN_C,
            cv.THRESH_BINARY,
            9,
            4,
        )
        b = cv.bitwise_and((cv.bilateralFilter(a, 5, 88, 9) // 32) * 32, triple(v))
    elif k == "negative":
        b = 255 - a
    elif k == "heat":
        b = cv.applyColorMap(gray(a), cv.COLORMAP_INFERNO)[:, :, ::-1].copy()
    elif k == "duo":
        b = u8(
            [14, 9, 42]
            + (gray(a).astype("f") / 165)[..., None] * np.array([222, 250, 45])
        )
    elif k == "silhouette":
        b = triple(cv.threshold(gray(a), 66, 245, cv.THRESH_BINARY)[1])
    elif k == "mirror":
        b = a.copy()
        b[:, w // 2 :] = a[:, : w // 2][:, ::-1]
    elif k == "kaleido":
        rad = cv.magnitude(x - w / 2, y - h / 2)
        q = np.abs(
            (np.arctan2(y - h / 2, x - w / 2) + t * 0.5) % (math.tau / 9) - math.pi / 9
        )
        b = remap(
            a,
            w * 0.34 + rad * np.cos(q + t * 0.33),
            h * 0.33 + rad * np.sin(q + t * 0.33),
        )
    elif k == "liquify":
        b = remap(
            a,
            x + 0.035 * w * np.sin(y / h * 16 + u),
            y + 0.02 * h * np.sin(x / w * 20 - u),
        )
    elif k == "contact":
        b = np.full_like(a, 15)
        for j in range(3):
            start = j * w // 3
            stop = (j + 1) * w // 3
            dx = (stop - start) // 2
            mid = int(w * (0.34 + j * 0.16))
            b[6 * m : -6 * m, start + m : stop - m] = a[
                6 * m : -6 * m, mid - dx : mid - dx + stop - start - 2 * m
            ]
        for j in range(0, w, 11 * m):
            for iy in [m, h - 4 * m]:
                b[iy : iy + 3 * m, j : j + 6 * m] = 196
    elif k == "prism":
        mask = (x / w + y / h * 0.4 + t * 0.1) % 1
        shift = np.where(mask < 0.35, 1, np.where(mask < 0.66, -1, 0))
        b = remap(a, x + shift * n * 5, y - shift * n * 2)
    elif k == "mosaic":
        b = cv.resize(
            cv.resize(
                a,
                (max(2, w // (5 * m)), max(2, h // (5 * m))),
                interpolation=cv.INTER_AREA,
            ),
            (w, h),
            interpolation=cv.INTER_NEAREST,
        )
    elif k == "sketch":
        g = gray(a)
        b = triple(cv.divide(g, cv.max(1, blur(g, 4 * m)), scale=226))
    elif k == "newsprint":
        s = gray(a) / 255 + 0.19 * np.sin((x + y) * 1.8 / m)
        b = np.where((s > 0.21)[..., None], [243, 232, 198], [41, 34, 31]).astype(
            "uint8"
        )
    elif k == "double":
        b = 255 - cv.multiply(255 - a, 255 - cv.flip(a, 1), scale=1 / 255)
    elif k == "frame":
        b = blur(a, 8 * m)
        dx = w // 8
        dy = h // 8
        b[dy:-dy, dx:-dx] = cv.resize(a, (w - 2 * dx, h - 2 * dy))
        cv.rectangle(b, (dx, dy), (w - dx, h - dy), (236, 225, 201), m * 3)
    elif k == "soft-matte":
        b = u8(
            a
            * np.clip(
                1.25
                - 4 * ((x / w - 0.5 - 0.18 * math.sin(t)) ** 2 + (y / h - 0.5) ** 2),
                0.12,
                1,
            )[..., None]
        )
    elif k == "solar":
        b = cv.LUT(a, u8(255 * np.sin(np.arange(256) * math.pi / 255)))
    elif k == "edge-light":
        b = triple(u8(122 + cv.Sobel(gray(a), cv.CV_32F, 1, 0) * 0.85))
    elif k == "scan":
        b = u8(a * (0.75 + 0.86 * np.exp(-(((y / h - t % 1) / 0.09) ** 2)))[..., None])
    elif k in ("feedback", "ghost", "pixel-drift", "echo"):
        hist = state.setdefault("history", [])
        if state.get("frame") == frame:
            return state["result"]
        prev = hist[-1] if hist else a
        if k == "feedback":
            b = mix(a, lens(prev, 1.085, 2), 0.72)
        if k == "ghost":
            b = split(a, n)
            b[:, :, 0] = np.roll(prev[:, :, 0], 3 * n, 1)
        if k == "pixel-drift":
            mask = cv.resize(
                (r.random((11, 15)) > 0.37).astype("u1"),
                (w, h),
                interpolation=cv.INTER_NEAREST,
            )
            b = np.where(mask[..., None], np.roll(prev, n, 1), a)
        if k == "echo":
            b = mix(
                mix(a, lens(prev, 1.06, x=0.035), 0.42),
                lens(hist[0] if hist else a, 1.14, x=0.09),
                0.32,
            )
        hist.append(b if k in ("feedback", "pixel-drift") else a.copy())
        del hist[:-3]
        state["frame"] = frame
    elif k == "whip":
        b = cv.blur(lens(a, 1.16, x=0.17 * math.sin(u)), (max(3, w // 14), 1))
    elif k == "snap":
        b = lens(a, 1 + 0.43 * math.exp(-5 * (t % 0.6)) + 0.08 * beat)
    elif k == "handheld":
        b = lens(
            a,
            1.12,
            1.6 * math.sin(1.77 * u),
            0.02 * math.sin(u * 1.4),
            0.022 * math.sin(u * 1.2),
        )
    elif k == "shock":
        q = math.exp(-5 * (t % 0.5))
        b = lens(
            a,
            1.14,
            q * 4 * math.sin(12 * u),
            q * 0.06 * math.sin(8 * u),
            q * 0.059 * math.sin(11 * u),
        )
    elif k in ("radial", "shutter"):
        b = a.astype("f")
        for i in range(1, 7):
            b += lens(a, 1 + i * 0.035) if k == "radial" else lens(a, 1, i * 1.1)
        b = u8(b / 7)
    elif k == "drift":
        b = lens(a, 1.32, x=0.14 * math.sin(1.8 * t - 1.5))
    elif k == "roll":
        b = lens(a, 1.22, 9 * math.sin(u * 0.45))
    elif k == "drag":
        d = 8 * m + 1
        b = cv.filter2D(a, -1, np.eye(d, dtype="f") / d)
    else:
        raise ValueError("Unsupported filter " + k)
    out = Image.fromarray(mix(a, b, strength))
    if img.mode == "RGBA":
        out.putalpha(img.getchannel("A"))
    if "history" in state:
        state["result"] = out
    return out


def transition(first, second, key, p, seed):
    if p <= 0:
        return first
    if p >= 1:
        return second
    a = np.asarray(first.convert("RGB"))
    b = np.asarray(second.convert("RGB"))
    h, w = a.shape[:2]
    x, y = grid(w, h)
    X = x / w
    Y = y / h
    q = math.sin(math.pi * p)
    rng = np.random.default_rng(seed)
    if key == "dissolve":
        out = mix(a, b, p)
    elif key in ("push-up", "whip-cut"):
        if key == "whip-cut":
            offset = round(p * w)
            out = np.hstack([a[:, offset:], b[:, :offset]])
            out = cv.blur(out, (1 + int(q * w * 0.08), 1))
        else:
            offset = round(p * h)
            out = np.vstack([a[offset:], b[:offset]])
    elif key == "spin":
        out = mix(lens(a, 1 + q * 0.4, p * 65), lens(b, 1 + q * 0.4, (p - 1) * 65), p)
    elif key == "crash":
        out = mix(lens(a, 1 + 1.9 * p**2), lens(b, 1 + 0.45 * (1 - p)), p)
    elif key == "defocus":
        out = blur(mix(a, b, p), q * h * 0.037)
    elif key == "page":
        n = max(1, round(w * (1 - p)))
        out = b.copy()
        out[:, :n] = cv.resize(a, (n, h))
        out[:, max(0, n - 3) : n] = 230
    elif key == "ripple-cut":
        v = np.hypot(X - 0.5, Y - 0.5)
        z = np.sin(v * 39 - 8 * p) * q
        out = remap(
            mix(a, b, p), x + (X - 0.5) * z * w * 0.13, y + (Y - 0.5) * z * h * 0.13
        )
    else:
        if key == "luma":
            field = gray(b) / 255
        elif key == "iris-cut":
            field = np.hypot(X - 0.5, Y - 0.5) * 1.414
        elif key == "diagonal":
            field = (X + Y) * 0.5
        elif key == "blinds":
            field = (X * 10) % 1
        elif key == "split":
            field = np.abs(X - 0.5) * 2
        elif key == "diamond":
            field = abs(X - 0.5) + abs(Y - 0.5)
        elif key == "clock":
            field = (np.arctan2(Y - 0.5, X - 0.5) / math.tau + 0.25) % 1
        elif key == "tiles":
            field = cv.resize(
                rng.random((7, 12)), (w, h), interpolation=cv.INTER_NEAREST
            )
        elif key == "shred":
            field = np.where((Y * 9).astype(int) % 2, X, 1 - X)
        elif key == "burn":
            field = 0.83 * X + 0.085 * (1 + np.sin(Y * 12 + X * 3))
        elif key == "tape-cut":
            field = Y + 0.06 * q * np.sin(36 * X + Y * 20)
        elif key == "glitch-cut":
            field = X + 0.19 * q * rng.uniform(-1, 1, (32, 1))[(Y * 32).astype(int), 0]
            b = split(b, int(w * q * 0.045))
        else:
            raise ValueError("Unknown transition " + key)
        m = np.clip((p * 1.1 - 0.05 - field) * 10 + 0.5, 0, 1)[..., None].astype("f")
        out = u8(a * (1 - m) + b * m)
        if key == "burn":
            out = u8(
                out
                + q
                * np.exp(-np.square((field - p) / 0.095))[..., None]
                * [228, 133, 36]
            )
        if key == "tape-cut":
            out = split(out, int(w * q * 0.023))
    return Image.fromarray(out).convert("RGBA")
