"""Compositor + FFmpeg streaming encoder. No shell commands or network dependencies."""

import json, math, os, subprocess, tempfile, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from . import audio, filters, typekit, composite
from .visuals import RENDERERS, grid, font, im, noise


def easing(u):
    return u * u * (3 - 2 * u)


def camera_at(keys, t):
    default = dict(zoom=1.0, pan_x=0.0, pan_y=0.0, rotation=0.0)
    if not keys:
        return default
    vals = []
    cur = default.copy()
    for k in keys:
        cur = {**cur, **{n: k[n] for n in default if n in k}}
        vals.append((k["time"], cur))
    if t <= vals[0][0]:
        return vals[0][1]
    for (a, x), (b, y), key in zip(vals, vals[1:], keys[1:]):
        if a <= t <= b:
            q = (t - a) / (b - a)
            u = dict(
                smooth=easing(q),
                linear=q,
                hold=float(q >= 1),
                **{"in": q * q, "out": 1 - (1 - q) ** 2},
            )[key.get("ease", "smooth")]
            return {k: x[k] + (y[k] - x[k]) * u for k in default}
    return vals[-1][1]


def camera_transform(img, c):
    w, h = img.size
    z = c["zoom"]
    a = math.radians(c["rotation"])
    ca, sa = math.cos(a) / z, math.sin(a) / z
    dx, dy = c["pan_x"] * w, c["pan_y"] * h
    if z == 1 and a == 0 and dx == dy == 0:
        return img
    return img.transform(
        (w, h),
        Image.Transform.AFFINE,
        (
            ca,
            sa,
            w / 2 - ca * (w / 2 + dx) - sa * (h / 2 + dy),
            -sa,
            ca,
            h / 2 + sa * (w / 2 + dx) - ca * (h / 2 + dy),
        ),
        Image.Resampling.BICUBIC,
    )


def apply_effect(img, e, t, f, seed):
    amount = e.get("amount", 0.3)
    kind = e["type"]
    w, h = img.size
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    alpha = img.getchannel("A") if img.mode == "RGBA" else None
    x, y = grid(w, h)
    if kind == "grade":
        a = (a - 128) * (1 + amount * 0.38) + 128 + np.array([18, 3, -12]) * amount
    elif kind == "grain":
        a += noise(w, h, (seed + int(t * 24)) % 100000)[..., None] * amount * 12
    elif kind == "vignette":
        a *= 1 - np.minimum(1, (x * x + y * y) * 0.34)[..., None] * amount
    elif kind == "bloom":
        bright = np.maximum(0, a - 130) * 1.6
        a += (
            np.asarray(im(bright).filter(ImageFilter.GaussianBlur(max(2, h * 0.018))))
            * amount
        )
    elif kind == "chromatic":
        d = int(w * 0.008 * amount * (1 + f["onset"]))
        a[:, :, 0] = np.roll(a[:, :, 0], d, axis=1)
        a[:, :, 2] = np.roll(a[:, :, 2], -d, axis=1)
    elif kind == "glitch":
        for j in range(6):
            y0 = int((0.11 + j * 0.13) * h)
            z = int(h * 0.013 + 2)
            a[y0 : y0 + z] = np.roll(
                a[y0 : y0 + z],
                int(w * 0.04 * amount * f["onset"] * ((j % 2) * 2 - 1)),
                axis=1,
            )
    elif kind == "scanlines":
        a *= 1 - (np.arange(h) % 3 == 0)[:, None, None] * amount * 0.12
    elif kind == "wave":
        rows = np.arange(h)
        shift = (
            np.sin(rows * 0.045 + t * 3) * w * 0.018 * amount * (0.3 + f["bass"])
        ).astype(int)
        a = a[rows[:, None], (np.arange(w)[None, :] + shift[:, None]) % w]
    result = im(a)
    if alpha is not None:
        result.putalpha(alpha)
    return result


def text_img(w, h, c):
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    text = c["text"]
    size = int(h * c.get("size", 0.065))
    F = font(max(10, size))
    limit = w * 0.86
    while (
        d.multiline_textbbox((0, 0), text, font=F, align="center")[2] > limit
        and size > 10
    ):
        size -= 2
        F = font(size)
    bound = d.multiline_textbbox((0, 0), text, font=F, align="center")
    tw = bound[2] - bound[0]
    th = bound[3] - bound[1]
    yy = {"top": h * 0.10, "center": h * 0.50, "bottom": h * 0.82}[
        c.get("position", "bottom")
    ]
    if tw > limit or th > 2 * min(yy - 0.05 * h, 0.95 * h - yy):
        raise ValueError("Text exceeds safe area. Split into shorter cues.")
    d.multiline_text(
        ((w - tw) / 2 - bound[0], yy - th / 2 - bound[1]),
        text,
        font=F,
        fill=c.get("color", "white"),
        align="center",
        stroke_width=max(1, size // 30),
        stroke_fill=(0, 0, 0, 190),
    )
    return img


class VideoReader:
    """Start a decoder on demand. Cache only the current source frame."""

    def __init__(self, c, source, w, h, fps):
        vf = (
            f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
        )
        self.cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-threads",
            "2",
            "-ss",
            str(c.get("source_start", 0)),
            "-i",
            str(source),
            "-an",
            "-filter_threads",
            "2",
            "-vf",
            vf,
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "pipe:1",
        ]
        self.size = (w, h)
        self.buffer = {}
        self.remap = bool(c.get("time_map"))
        self.offset = c.get("source_start", 0)
        self.fps = fps
        self.limit = max(2, min(36, 48_000_000 // (w * h * 3)))
        self.proc = None
        self.index = -1
        self.image = None
        self.done = False

    def get(self, n):
        if n in self.buffer:
            return self.buffer[n]
        if self.remap and (
            n < self.index or (n > self.index + 2 * self.fps and not self.done)
        ):
            self.close()
            first = max(0, n - self.limit + 1)
            self.cmd[self.cmd.index("-ss") + 1] = str(self.offset + first / self.fps)
            self.done = False
            self.index = first - 1
            self.buffer.clear()
            self.image = None
        if self.done:
            return self.image
        if self.proc is None:
            self.proc = subprocess.Popen(self.cmd, stdout=subprocess.PIPE)
        length = self.size[0] * self.size[1] * 3
        while self.index < n:
            raw = self.proc.stdout.read(length)
            if len(raw) != length:
                self.done = True
                if self.proc.wait() != 0 or self.image is None or raw:
                    raise ValueError("Source video decode failed")
                break
            self.index += 1
            self.image = Image.frombytes("RGB", self.size, raw)
            if self.remap:
                self.buffer[self.index] = self.image
                if len(self.buffer) > self.limit:
                    self.buffer.pop(next(iter(self.buffer)))
        return self.image

    def close(self):
        if self.proc:
            if self.proc.poll() is None:
                self.proc.kill()
            self.proc.stdout.close()
            self.proc.wait()
            self.proc = None


def prepare(p, root, temp):
    cache = {}
    stills = {}
    for i, c in enumerate(p["clips"]):
        kind = c.get("kind", "visual")
        if kind == "video":
            cache[i] = VideoReader(
                c, root / c["source"], p["width"], p["height"], p["fps"]
            )
            if c.get("matte_source"):
                cache["matte", i] = VideoReader(
                    c, root / c["matte_source"], p["width"], p["height"], p["fps"]
                )
        elif kind == "image":
            if c["source"] in stills:
                cache[i] = stills[c["source"]]
                continue
            img = Image.open(root / c["source"]).convert("RGBA")
            w, h = p["width"], p["height"]
            scale = max(w / img.width, h / img.height)
            img = img.resize(
                (round(img.width * scale), round(img.height * scale)),
                Image.Resampling.LANCZOS,
            )
            x = (img.width - w) // 2
            y = (img.height - h) // 2
            cache[i] = stills[c["source"]] = img.crop((x, y, x + w, y + h))
        elif kind == "group":
            sub = dict(
                width=p["width"],
                height=p["height"],
                fps=p["fps"],
                clips=c["children"],
                background=(0, 0, 0, 0),
                stacks=p.get("stacks", {}),
            )
            cache[i] = (sub, prepare(sub, root, temp))
        elif kind == "text" and "typography" not in c:
            cache[i] = text_img(p["width"], p["height"], c)
    return cache


def close_cache(cache):
    for item in cache.values():
        if isinstance(item, VideoReader):
            item.close()
        if isinstance(item, tuple):
            close_cache(item[1])


def frame(p, t, analysis, cache, master_time=None, group=False):
    w, h = p["width"], p["height"]
    result = Image.new("RGBA", (w, h), p.get("background", "#08090e"))
    f = audio.at(analysis, t if master_time is None else master_time)
    for i, c in sorted(
        enumerate(p["clips"]), key=lambda item: (item[1].get("layer", 0), item[0])
    ):
        if t >= c["end"] and cache.get(("ended", i)) is None:
            matte_reader = cache.pop(("matte", i), None)
            if matte_reader:
                matte_reader.close()
            item = cache.pop(i, None)
            if isinstance(item, VideoReader):
                item.close()
            if isinstance(item, tuple):
                close_cache(item[1])
            for j in range(len(composite.effect_stack(p, c))):
                cache.pop((i, j), None)
            cache["ended", i] = True
        if not c["start"] <= t < c["end"]:
            continue
        local = t - c["start"]
        kind = c.get("kind", "visual")
        if kind == "visual":
            # Offset the animation clock independently from clip time.
            params = c.get("params", {})
            strength = params.get("reactivity", 1.0)
            features = {k: min(1, v * strength) for k, v in f.items()}
            features["params"] = params
            img = RENDERERS[c["style"]](
                w,
                h,
                params.get("phase", 0) + local * params.get("speed", 1.0),
                c.get("seed", 42),
                features,
            )
            if params.get("light", 1) != 1:
                img = img.point(lambda x: round(x * params["light"]))
            if params.get("hue"):
                arr = np.asarray(img.convert("HSV")).copy()
                arr[:, :, 0] = (
                    arr[:, :, 0].astype(np.int16) + round(params["hue"] * 255 / 360)
                ) % 256
                img = Image.fromarray(arr, "HSV").convert("RGB")
        elif kind == "video":
            sample = composite.value_at(c.get("time_map"), local, local)
            ix = int(sample * p["fps"] + 1e-6)
            img = cache[i].get(ix)
            if c.get("matte_source"):
                img = img.convert("RGBA")
                img.putalpha(cache["matte", i].get(ix).convert("L"))
        elif kind == "text" and "typography" in c:
            img = typekit.draw_type(w, h, c, local, f)
        elif kind == "adjustment":
            img = result.copy()
        elif kind == "group":
            sub, nested = cache[i]
            img = frame(
                sub,
                local,
                analysis,
                nested,
                t if master_time is None else master_time,
                True,
            )
        else:
            img = cache[i].copy()
        img = camera_transform(
            img.convert("RGBA"), camera_at(c.get("camera", []), local)
        )
        for j, e in enumerate(composite.effect_stack(p, c)):
            if not e.get("start", 0) <= local < e.get("end", c["end"] - c["start"]):
                continue
            name = e["type"]
            modern = (
                name in filters.FX or name in filters.MOTION or name in filters.LOOKS
            )
            amount = composite.value_at(
                e.get("curve"), local, e.get("amount", 0.75 if modern else 0.3)
            )
            amount *= 1 - e.get("beat", 0) * (1 - f["beat"])
            if amount <= 0:
                continue
            if modern:
                state = cache.setdefault((i, j), {})
                img = filters.process(
                    img,
                    name,
                    local,
                    amount,
                    c.get("seed", 42),
                    state,
                    int(t * p["fps"] + 1e-6),
                    f["beat"],
                )
            else:
                img = apply_effect(
                    img, dict(e, amount=amount), local, f, c.get("seed", 42)
                )
        alpha = c.get("opacity", 1.0)
        if c.get("fade_in"):
            alpha *= min(1, local / c["fade_in"])
        if c.get("fade_out"):
            alpha *= min(1, (c["end"] - t) / c["fade_out"])
        matte = img.getchannel("A")
        mode = c.get("mask", "none")
        if mode != "none":
            cut = Image.new("L", (w, h))
            u = easing(min(1, local / c.get("reveal", c["end"] - c["start"])))
            if mode == "wipe":
                if u > 0:
                    ImageDraw.Draw(cut).rectangle((0, 0, round(w * u), h), fill=255)
            else:
                r = (
                    0.45 * min(w, h)
                    if mode == "circle"
                    else 0.51 * math.hypot(w, h) * u
                )
                if r > 0:
                    ImageDraw.Draw(cut).ellipse(
                        (w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r), fill=255
                    )
            matte = ImageChops.multiply(
                matte,
                cut.filter(ImageFilter.GaussianBlur(c.get("feather", 1 / 450) * h)),
            )
        img.putalpha(matte.point(lambda x: int(x * alpha)))
        result = composite.composite(result, img, c, local)
    return result if group else result.convert("RGB")


def render(p, root, out, crf=18, progress=True):
    out = Path(out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix.lower() != ".mp4":
        raise ValueError("Output must be .mp4")
    w, h, fps = p["width"], p["height"], p["fps"]
    n = math.ceil(p["duration"] * fps - 1e-9)
    duration = n / fps
    analysis = (
        audio.analyze(root / p["audio"], p.get("audio_offset", 0), duration)
        if p.get("audio")
        else None
    )
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="motion-") as temp:
        cache = prepare(p, root, temp)
        silent = Path(temp) / "video.mp4"
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{w}x{h}",
            "-r",
            str(fps),
            "-i",
            "pipe:0",
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-preset",
            "fast",
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-y",
            str(silent),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        try:
            for i in range(n):
                samples = p.get("samples", 1)
                img = frame(p, i / fps, analysis, cache)
                for j in range(1, samples):
                    t = min((i + 0.5 * j / samples) / fps, p["duration"] - 1e-9)
                    img = Image.blend(img, frame(p, t, analysis, cache), 1 / (j + 1))
                proc.stdin.write(img.tobytes())
                if progress and (i % max(1, fps * 2) == 0 or i == n - 1):
                    print(f"{i+1}/{n} frames", flush=True)
            proc.stdin.close()
            if proc.wait() != 0:
                raise RuntimeError("FFmpeg video encoding failed")
        except BaseException:
            proc.kill()
            proc.wait()
            raise
        finally:
            close_cache(cache)
        final = out.with_name(out.stem + ".partial.mp4")
        if p.get("audio_tracks"):
            from .edit import mix

            mix(p, root, silent, final, duration)
        elif p.get("audio"):
            # Preserve supplied song; audio is only trimmed, padded if needed, and AAC encoded.
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-nostdin",
                    "-i",
                    str(silent),
                    "-ss",
                    str(p.get("audio_offset", 0)),
                    "-i",
                    str(root / p["audio"]),
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a:0",
                    "-af",
                    "apad",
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
        else:
            import shutil

            shutil.copy2(silent, final)
        os.replace(final, out)
    return {
        "output": str(out),
        "frames": n,
        "duration": duration,
        "elapsed_seconds": round(time.monotonic() - started, 2),
        "bpm_estimate": analysis.get("bpm_estimate") if analysis else None,
        "decoded_audio_duration": analysis["duration"] if analysis else None,
        "audio_was_padded": bool(
            analysis and analysis["duration"] + 1 / 22050 < duration
        ),
    }
