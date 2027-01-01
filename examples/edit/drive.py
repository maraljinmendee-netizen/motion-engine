"""An original moving plate for testing edits. Project the road and lights in world space."""

import numpy as np, math, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops

W, H = 960, 540


def frame(t):
    s = 18 * t
    vx = W * 0.5 + 48 * math.sin(t * 1.2)
    vy = H * 0.48 + 5 * math.sin(3 * t)

    def project(x, y, z):
        return (
            vx + 560 * x / z + 0.006 * (z - 12) ** 2 * math.sin(t + 0.03 * z),
            vy - 560 * (y - 1.28) / z,
        )

    background = Image.new("RGB", (W, H), (21, 52, 65))
    lights = Image.new("RGB", (W, H))
    pen = ImageDraw.Draw(background)
    hot = ImageDraw.Draw(lights)

    def quad(x, y, x1, y1, z, z1, col, lit=False):
        q = [
            project(x, y, z),
            project(x1, y1, z),
            project(x1, y1, z1),
            project(x, y, z1),
        ]
        pen.polygon(q, col)
        if lit:
            hot.polygon(q, col)

    for i in range(30, -1, -1):
        z = max(0.25, i * 6 - s % 6)
        z1 = max(0.25, (i + 1) * 6 - s % 6)
        if z1 <= z:
            continue
        ix = i + int(s // 6)
        haze = 1 - math.exp(-z / 63)

        def c(r, g, b):
            return tuple(
                int(v * (1 - haze) + haze * l)
                for v, l in zip((r, g, b), (66, 127, 147))
            )

        quad(-5, 0, 5, 0, z, z1, c(10, 17, 23))
        quad(-5, 5, 5, 5, z, z1, c(4, 9, 14))
        for side in [-1, 1]:
            x = 5 * side
            quad(x, 0, x, 5, z, z1, c(16, 26, 33))
            if z1 > z + 0.24:
                quad(x, 0.3, x, 4.9, z, z + 0.24, c(4, 10, 18))
            for h in [0.18, 1.1, 3.7, 4.85]:
                quad(x, h, x, h + 0.045, z, z1, c(54, 65, 69))
            quad(x, 0.03, x, 0.11, z, z1, c(229, 53, 28), True)
            a = 1.92 * side
            quad(4.4 * side, 0, 4.48 * side, 0, z, z1, c(132, 154, 148))
            if z1 - z > 1:
                quad(a, 0, a + 0.085, 0, z, z1 - 1, c(167, 172, 164))
                quad(3.6 * side, 5, 3.75 * side, 5, z, z1 - 1, c(225, 242, 242), True)
                quad(3.5 * side, 0, 3.85 * side, 0, z, z1 - 0.8, c(32, 49, 59))
                if ix % 3 == 0:
                    quad(x, 1, x, 3.75, z, z + 0.43, c(251, 62, 26), True)
                    quad(4.6 * side, 0, 5 * side, 0, z, z + 0.63, c(140, 24, 19), True)
    # Irregular reflections from wet concrete, plus bloom from emissive geometry.
    a = np.asarray(lights).copy()
    rng = np.random.default_rng(131)
    rows = np.arange(H)
    mirror = np.clip((2 * vy - rows).astype(int), 0, H - 1)
    ref = a[
        mirror[:, None], (np.arange(W)[None, :] + rng.integers(-14, 14, (H, 1))) % W
    ]
    ref[: int(vy)] = 0
    refl = Image.fromarray((ref * rng.random((H, 1, 1)) * 0.32).astype("uint8")).filter(
        ImageFilter.GaussianBlur(2)
    )
    out = ImageChops.add(background, refl)
    for r in (4, 19):
        out = ImageChops.add(out, lights.filter(ImageFilter.GaussianBlur(r)))
    return out


if __name__ == "__main__":
    out = Path(__file__).parent / "source/drive.mp4"
    p = subprocess.Popen(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-s",
            "960x540",
            "-pix_fmt",
            "rgb24",
            "-r",
            "24",
            "-i",
            "-",
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-crf",
            "18",
            "-movflags",
            "faststart",
            str(out),
        ],
        stdin=subprocess.PIPE,
    )
    for n in range(144):
        p.stdin.write(frame(n / 24).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit(1)
