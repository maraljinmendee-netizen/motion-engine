"""Six original scenes. Coordinates are in a 540-unit film gate."""

import math
from math import sin, cos, pi, tau
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from .surface import noise, im


class Gate:
    def __init__(self, w, h, seed, t, f, sky):
        self.w, self.h = w, h
        self.t, self.f = t, f
        self.seed = seed
        self.rng = np.random.default_rng(seed)
        self.s = min(w, h) / 540
        self.x0 = w / 2
        self.y0 = h / 2
        self.rx = w / 2 / self.s
        self.ry = h / 2 / self.s
        self.W = w
        self.H = h
        y = np.linspace(0, 1, h)
        cols = np.stack(
            [
                np.interp(y, np.linspace(0, 1, len(sky)), [c[i] for c in sky])
                for i in range(3)
            ],
            1,
        )
        self.canvas = im(np.tile(cols[:, None, :], (1, w, 1)))
        self.pen = ImageDraw.Draw(self.canvas, "RGBA")

    def pt(self, x, y):
        return (round(self.x0 + x * self.s), round(self.y0 + y * self.s))

    def poly(self, pts, c):
        self.pen.polygon([self.pt(*p) for p in pts], fill=c)

    def line(self, pts, c, width=1):
        self.pen.line(
            [self.pt(*p) for p in pts],
            fill=c,
            width=max(1, round(width * self.s)),
            joint="curve",
        )

    def rect(self, x, y, dx, dy, c):
        self.pen.rectangle([self.pt(x, y), self.pt(x + dx, y + dy)], fill=c)

    def disc(self, x, y, r, c, r2=None):
        r2 = r if r2 is None else r2
        self.pen.ellipse([self.pt(x - r, y - r2), self.pt(x + r, y + r2)], fill=c)

    def glow(self, x, y, r, c):
        # Cropped Gaussian falloff on additive-light layer.
        radius = round(r * self.s)
        if radius < 2:
            return
        a = np.arange(-radius, radius + 1, dtype=np.float32) / radius
        light = im(
            np.exp(-5 * (a[:, None] ** 2 + a[None, :] ** 2))[..., None]
            * np.array(c, dtype="f")
        )
        pos = self.pt(x - r, y - r)
        bounds = (*pos, pos[0] + light.width, pos[1] + light.height)
        self.canvas.paste(ImageChops.add(self.canvas.crop(bounds), light), pos)

    def hills(self, base, amp, col, offset, k):
        # Three scales of topography, with a faster foreground.
        points = []
        for i in range(-100, 101):
            x = i * 17 - offset % 17
            z = (x + offset) * 0.007
            y = base + amp * (
                0.63 * sin(z + k)
                + 0.3 * sin(z * 2.9 + k)
                + 0.11 * cos(z * 7 + k)
                + 0.042 * cos(z * 19)
            )
            points.append((x, y))
        self.poly(points + [(1700, self.ry + 300), (-1700, self.ry + 300)], col)

    def finish(self):
        a = np.asarray(self.canvas).astype("f")
        y, x = np.ogrid[-1 : 1 : complex(self.h), -1 : 1 : complex(self.w)]
        falloff = 1 - 0.11 * (x * x + y * y)
        gain = 1
        return im(
            a * (gain * falloff.astype("f"))[..., None]
            + noise(self.w, self.h, self.seed)[..., None] * 2.5
        )


def express(g):
    t = g.t
    r = g.rng
    g.glow(80, -90, 218, (53, 51, 15))
    g.disc(80, -90, 69, (255, 241, 182))
    for i in range(80):
        x = (r.uniform(-700, 700) - t * 5 + 700) % 1400 - 700
        y = r.uniform(-244, -32)
        g.line(
            [(x, y), (x + r.uniform(15, 180), y - 1)],
            (255, 193, 143, 52),
            r.uniform(0.5, 3),
        )
    for i, c in enumerate([(192, 96, 114), (127, 67, 108), (75, 53, 94)]):
        g.hills(-39 + i * 41, 68 - i * 9, c, 7 * t * (i + 1), 3 + i * 2)
    # A narrow estuary below the viaduct.
    g.rect(-g.rx, 91, 2 * g.rx, g.ry, (65, 50, 91))
    for i in range(450):
        x = r.uniform(-g.rx, g.rx)
        y = r.uniform(91, g.ry)
        k = abs(x - 80 + 13 * sin(i + t)) / (24 + (y - 90) * 0.62)
        g.line(
            [(x, y), (x + r.uniform(2, 39), y)],
            (250, 144, 105, round(175 * math.exp(-k * k) + 15)),
            1.8,
        )
    ink = (24, 22, 47)
    for j in range(-13, 14):
        x = j * 116 - (t * 38) % 116
        g.rect(x, 22, 11, 300, ink)
        g.line([(x + 5, 23), (x + 58, 83), (x + 116, 23)], ink, 5)
        g.line([(x + 5, 83), (x + 58, 23), (x + 116, 83)], ink, 3)
        g.line([(x, 78), (x + 116, 78)], ink, 3)
    g.rect(-g.rx, 16, g.rx * 2, 11, ink)
    head = -190 + 78 * t
    for i in range(14):
        x = head - 113 * i
        if x < -g.rx - 10 or x > g.rx + 128:
            continue
        g.poly(
            [
                (x - 109, 14),
                (x - 109, -13),
                (x - 101, -18),
                (x - 15, -18),
                (x, -4),
                (x, 14),
            ],
            (39, 32, 57),
        )
        g.rect(x - 106, 5, 104, 3, (171, 68, 56))
        for j in range(8):
            g.rect(x - 102 + j * 11, -11, 7, 10, (255, 197 - 18 * ((i + j) % 4), 106))
        g.rect(x - 113, 3, 6, 7, ink)
        for u in [x - 94, x - 14]:
            g.disc(u, 14, 5, ink)
    g.poly([(head, 6), (head + 95, 1), (head + 110, 15)], (255, 227, 146, 54))
    g.glow(head, 6, 40, (142, 89, 33))
    g.disc(head, 6, 2.5, (255, 247, 202))
    for i in range(-6, 7):
        x = i * 260 - (t * 38) % 260
        g.line([(x, 16), (x, -74), (x + 20, -74)], ink, 3)
        g.line([(x, -53), (x + 20, -74)], ink, 1)
        g.line([(x, -67), (x + 130, -57), (x + 260, -67)], ink)
    g.hills(223, 58, (15, 16, 35), 85 * t, 2.4)


def platform(g):
    t = g.t
    r = g.rng
    g.glow(0, -66, 314, (20, 76, 72))
    for j in range(2):
        for i in range(-20, 21):
            x = i * 48 - t * (2 + 4 * j)
            y = r.uniform(-202 + j * 67, -30 + j * 28)
            g.rect(x, y, 47, 286, (23 - j * 11, 60 - j * 23, 79 - j * 28))
            if i % 3 == 0:
                g.line([(x + 13, y), (x + 13, y - 30)], (29, 45, 68), 2)
            for a in range(3):
                for b in range(8):
                    if r.random() > 0.54:
                        g.rect(
                            x + 6 + 12 * a,
                            y + 7 + 12 * b,
                            6,
                            3,
                            (132, 215, 210, int(r.uniform(40, 165))),
                        )
    g.rect(-g.rx, 24, 2 * g.rx, g.ry, (10, 28, 45))
    for i in range(260):
        x = r.uniform(-g.rx, g.rx)
        y = r.uniform(24, g.ry)
        g.line(
            [(x, y), (x + r.uniform(2, 68), y)],
            (76, 160, 181, int(r.uniform(10, 85))),
            1.3,
        )
    for j in range(-4, 5):
        x = j * 254 + 113
        g.rect(x - 6, -247, 14, 310, (8, 21, 35))
        g.line([(x, -121), (x - 96, -206)], (8, 21, 35), 11)
        g.disc(x, 64, 39, (3, 13, 26, 155), 4)
        g.glow(x - 42, -107, 80, (89, 51, 22))
        g.rect(x - 56, -123, 27, 37, (233, 73, 46))
        g.rect(x - 52, -119, 19, 29, (255, 158, 68))
        g.line([(x - 42, -124), (x - 42, -190)], (7, 27, 50), 2)
        for i in range(33):
            y = 70 + i * 6
            u = x - 42 + r.uniform(-5, 5) + 3 * sin(i + t)
            g.line(
                [(u - 9, y), (u + 8, y)], (237, 118, 56, round(118 * (1 - i / 33))), 3
            )
    g.rect(-g.rx, -g.ry, 2 * g.rx, g.ry - 195, (7, 17, 36))
    for i in range(6):
        g.rect(-g.rx, -194 + i * 8, g.rx * 2, 4, (12, 34, 46))
    g.line([(-g.rx, 96), (g.rx, 96)], (184, 135, 89), 3)
    for i in range(-50, 51):
        g.line([(i * 24, 102), (i * 24 + 14, 102)], (172, 134, 90), 2)
    # One articulated traveler in profile. Garment and hair follow the passing train.
    x = -38 + math.sin(t) * 2
    y = 68 - 1.5 * sin(t * 3)
    g.disc(x, 71, 57, (2, 10, 19, 220), 7)
    for k in [-1, 1]:
        g.line(
            [
                (x + 6 * k, y - 44),
                (x + 10 * k, y - 22),
                (x + 12 * k, 66),
                (x + 12 * k + 9, 67),
            ],
            (6, 15, 32),
            8,
        )
    g.poly(
        [(x - 13, y - 81), (x + 9, y - 84), (x + 20, y - 36), (x - 27, y - 29)],
        (13, 20, 39),
    )
    g.line([(x + 9, y - 81), (x + 20, y - 36)], (211, 99, 59), 2)
    g.disc(x, y - 93, 14, (7, 15, 33), 17)
    g.poly([(x + 8, y - 101), (x + 16, y - 90), (x + 10, y - 87)], (247, 161, 90))
    path = [
        (x - v, y - 80 + sin(v * 0.081 + t * 5) * v * 0.092 - v * 0.09)
        for v in range(0, 89, 3)
    ]
    g.line(path, (248, 67, 34), 7)
    g.rect(x - 14, y - 84, 27, 7, (255, 92, 46))
    # umbrella ribs
    g.line([(x + 16, y - 52), (x + 16, y - 147)], (148, 111, 85), 2)
    g.poly(
        [
            (x - 53, y - 109),
            (x - 25, y - 134),
            (x + 13, y - 144),
            (x + 54, y - 132),
            (x + 81, y - 109),
        ],
        (192, 50, 48),
    )
    g.line([(x - 53, y - 109), (x + 13, y - 144), (x + 81, y - 109)], (244, 99, 59), 2)
    for i in range(530):
        u = r.uniform(-g.rx, g.rx)
        v = (r.uniform(0, 2 * g.ry) + t * r.uniform(160, 330)) % (2 * g.ry) - g.ry
        g.line([(u, v), (u - 3, v + 10)], (153, 210, 224, 49))


def prism(g):
    t = g.t
    x0 = 50 * sin(0.8 * t)
    y0 = 19 * cos(t)
    g.glow(x0, y0, 250, (17, 65, 72))

    def ring(radius, angle):
        return [
            (
                x0 + radius * cos(angle + i * pi / 4),
                y0 + radius * sin(angle + i * pi / 4),
            )
            for i in range(8)
        ]

    for i in range(8):
        a = i * pi / 4 + 0.08 * t
        g.line([(x0, y0), *ring(1800, a)[:1]], (27, 59, 66), 2)
    for i in range(14):
        z = (i - t * 1.2) % 14
        rad = 980 / (z + 0.55)
        pts = ring(rad, 0.08 * t + 0.11 * sin(z * 0.33))
        g.line(
            pts + [pts[0]], (57, 200, 187, int(112 + 100 * cos(i * 2))), 1 + rad * 0.006
        )
        if i % 3 == 0:
            g.line(pts[:3], (250, 164, 82), 3)
            g.line(pts[4:7], (255, 175, 75), 3)
    # Perspective-projected triangular faces, sorted back to front.
    a = t * 0.74
    b = 0.28 + 0.39 * sin(t * 0.74)
    c = cos(a)
    s = sin(a)
    v = np.array(
        [[0, -148, 0], [0, 148, 0]]
        + [[104 * cos(i * pi / 3), 0, 104 * sin(i * pi / 3)] for i in range(6)]
    )
    v = (
        v
        @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        @ np.array([[1, 0, 0], [0, cos(b), sin(b)], [0, -sin(b), cos(b)]])
    )
    v *= 1 + 0.09 * g.f["bass"]
    p = v[:, :2] * (620 / (620 + v[:, 2:])) + [x0, y0]
    fs = [(k, 2 + j, 2 + (j + 1) % 6) for k in [0, 1] for j in range(6)]
    for face in sorted(fs, key=lambda f: -v[list(f), 2].mean()):
        A, B, C = v[list(face)]
        normal = np.cross(B - A, C - A)
        normal /= np.linalg.norm(normal)
        light = abs(normal @ [-0.54, -0.53, 0.65])
        points = p[list(face)].tolist()
        col = tuple(
            int(c) for c in np.array([6, 15, 32]) + light**3 * np.array([98, 201, 194])
        )
        g.poly(points, col)
        g.line(points + [points[0]], (166, 250, 244, 172), 1.4)
        if light > 0.94:
            g.line(points[:2], (255, 219, 151), 3)
    for i in (0, 1):
        g.glow(*p[i], 60, (92, 69, 29))


def tide(g):
    t = g.t
    r = g.rng
    g.disc(72, -94, 94, (219, 56, 34))
    for i in range(27):
        x = r.uniform(-600, 500)
        y = r.uniform(-217, -35)
        g.line([(x - t * 4, y), (x + 86 - t * 4, y)], (121, 68, 45, 40), 1)
    for j in range(2):
        g.hills(
            20 + j * 19, 40, (138 - 35 * j, 144 - 22 * j, 122 - 5 * j), t * 3, j + 4
        )
    for i in range(9):
        x = -180 + i * 26 + 15 * t
        y = -105 - 43 * sin(0.43 * i) + 6 * sin(t * 2 + i)
        k = 8 * sin(t * 3 + i)
        g.line([(x - 8, y - k), (x, y), (x + 10, y - k * 0.7)], (29, 45, 42), 1.6)
    for i in range(14):
        base = 16 + i * 23
        xs = np.linspace(-g.rx - 4, g.rx + 4, 201)
        z = xs * 0.013 + t * (0.55 + 0.07 * i) + i * 1.8
        ys = base + np.sin(z) * 17 + np.sin(2 * z + 0.75) * 9 + np.sin(z * 6) * 2
        pts = list(zip(xs, ys))
        if i == 3:
            x = -135 + t * 30
            y = base + 6 * sin(t * 1.9)
            g.poly(
                [(x - 71, y - 14), (x + 62, y - 17), (x + 39, y + 8), (x - 38, y + 11)],
                (40, 38, 44),
            )
            g.line([(x, y - 9), (x, y - 142)], (21, 43, 50), 3)
            g.poly(
                [(x - 4, y - 137), (x - 61, y - 28), (x - 4, y - 25)], (248, 229, 187)
            )
            g.poly([(x + 4, y - 116), (x + 56, y - 34), (x + 4, y - 28)], (169, 47, 30))
            for a in range(4):
                g.line(
                    [(x - 4, y - 39 - a * 20), (x - 53 + 10 * a, y - 40 - a * 20)],
                    (180, 129, 88),
                    1.6,
                )
        g.poly(
            pts + [(g.rx + 4, g.ry + 340), (-g.rx - 4, g.ry + 340)],
            (13, 77 - i * 3, 88 - i * 3),
        )
        g.line(pts, (225, 203, 153), 2.3)
        for j in range(3):
            g.line(list(zip(xs, ys + 4 + j * 4)), (136, 174, 142, 150 - 30 * j), 1)
        for j in range(3):
            k = (j * 73 + i * 31) % 190
            g.disc(xs[k], ys[k] - 4, 1.8, (251, 227, 176))


def bloom(g):
    t = g.t
    petal = Image.new("RGB", g.canvas.size)
    opening = 0.62 + 0.27 * math.sin(t * 0.83 - 1.1) + g.f["rms"] * 0.12
    # Translucent overlapping surfaces, curved vein fans, anthers.
    g.glow(0, 0, 330, (47, 4, 28))
    for j in range(4):
        count = 11 - j * 2
        layer = Image.new("RGB", g.canvas.size)
        p = ImageDraw.Draw(layer)
        for i in range(count):
            angle = i * tau / count + j * 0.7 + t * 0.11 * (1 if j % 2 == 0 else -1)
            length = (
                (273 - 49 * j) * opening * (0.96 + 0.075 * sin(i * 6.3 + t * 1.2 + j))
            )
            C, S = cos(angle), sin(angle)
            u = np.linspace(0, 1, 44)
            for n in range(38):
                k = n / 18.5 - 1
                x = length * (u - 0.12 * k * k * u**3)
                y = length * (
                    0.32 * k * np.sin(pi * u) ** 0.65 + 0.17 * u**2 * sin(angle + t + j)
                )
                val = 0.35 + 0.35 * abs(k) + 0.27 * (n % 4 == 0)
                col = tuple(
                    int(v * val)
                    for v in [
                        (255, 46, 99),
                        (247, 94, 54),
                        (241, 144, 63),
                        (255, 171, 98),
                    ][j]
                )
                pts = [g.pt(a, b) for a, b in zip(x * C - y * S, x * S + y * C)]
                p.line(
                    pts,
                    fill=col,
                    width=max(1, round(g.s * (1.55 if n in (0, 37) else 0.8))),
                )
        petal = ImageChops.add(petal, layer)
    g.canvas = ImageChops.add(g.canvas, petal)
    g.canvas = ImageChops.add(
        g.canvas, petal.filter(ImageFilter.GaussianBlur(max(1, g.s * 4))), scale=1.24
    )
    g.pen = ImageDraw.Draw(g.canvas, "RGBA")
    for j in range(104):
        a = j * 2.39996 + t * 0.24
        z = (4 + j**0.5 * 3.5) * (1 + 0.15 * sin(a * 5 + t))
        g.disc(cos(a) * z, sin(a) * z, 1.4 + (j % 4) * 0.35, (251, 186 + j % 61, 119))
    g.glow(0, 0, 90, (98, 33, 5))


def gate(g):
    t = g.t
    g.glow(0, -47, 288, (79, 50, 23))
    g.disc(0, -47, 128, (236, 132, 70))
    g.disc(0, -47, 115, (61, 44, 61))
    for j in range(3):
        g.hills(
            53 + 22 * j,
            55,
            (156 - j * 34, 70 - j * 8, 65 - j * 4),
            t * (7 + j * 6),
            9 + j,
        )
    g.rect(-g.rx, 113, 2 * g.rx, g.ry, (56, 31, 51))
    # A suspended basalt gateway and its reflection.
    y = -128 + 6 * sin(t * 1.6)
    for d in (-1, 1):
        g.poly(
            [
                (d * 87, y - 28),
                (d * 112, y - 14),
                (d * 112, y + 198),
                (d * 87, y + 218),
            ],
            (38, 26, 46),
        )
        g.poly(
            [(d * 87, y - 28), (d * 10, y - 11), (d * 10, y + 206), (d * 87, y + 218)],
            (20, 19, 33),
        )
        g.line([(d * 10, y - 11), (d * 10, y + 206)], (255, 169, 78), 3)
        for i in range(5):
            u = d * (31 + i * 11)
            g.line([(u, y + 30), (u, y + 164)], (79, 52, 59), 1)
    g.rect(-8, y - 11, 16, 217, (255, 224, 136))
    g.glow(0, 46, 123, (105, 58, 17))
    for i in range(40):
        k = ((i + t * 3) % 40) / 40
        top = 85 + k**2 * 350
        half = 18 + k**2 * 270
        g.rect(-half, top, 2 * half, 2 + 17 * k, (32, 21, 36))
        g.line([(-half, top), (half, top)], (230, 129, 78), 1.6)
    for i in range(65):
        x, y = g.rng.uniform(-305, 305), g.rng.uniform(-215, 150)
        g.disc(
            x + 5 * cos(i + t),
            y - 19 * sin(0.6 * t + i),
            g.rng.uniform(0.5, 2.4),
            (255, 193, 103, 165),
        )


STUDIES = {
    "afterlight-express": (
        express,
        [(55, 37, 91), (212, 78, 107), (250, 147, 85), (248, 171, 113), (44, 35, 85)],
    ),
    "night-platform": (
        platform,
        [(6, 20, 46), (20, 80, 107), (42, 132, 137), (12, 46, 58)],
    ),
    "prism-engine": (prism, [(2, 11, 20), (8, 26, 31), (3, 9, 17)]),
    "tidal-archive": (tide, [(215, 177, 123), (242, 221, 178), (180, 167, 129)]),
    "velvet-bloom": (bloom, [(12, 9, 34), (31, 8, 28), (4, 8, 25)]),
    "umbra-gate": (gate, [(42, 33, 69), (186, 67, 62), (255, 139, 53), (81, 37, 52)]),
}


def scene(key):
    draw, sky = STUDIES[key]

    def render(w, h, t, seed, f):
        g = Gate(w, h, seed, t, f, sky)
        draw(g)
        return g.finish()

    return render
