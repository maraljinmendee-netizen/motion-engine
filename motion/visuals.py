"""Original CPU procedural renderers: raster shaders, vector collage and projected 3D geometry."""

import math
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

TAU = math.tau


def rgb(c):
    return np.array(c, dtype=np.float32)


@lru_cache(maxsize=12)
def grid(w, h):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    unit = min(w, h) * 0.5
    return (xx - w * 0.5) / unit, (yy - h * 0.5) / unit


from .surface import noise, im


def ramp(v, stops):
    v = np.clip(v, 0, 1)
    out = np.empty((*v.shape, 3), np.float32)
    for ch in range(3):
        out[..., ch] = np.interp(
            v, np.linspace(0, 1, len(stops)), [s[ch] for s in stops]
        )
    return out


def shader_size(w, h, f):
    scale = min(1, f.get("params", {}).get("shader_limit", 960) / max(w, h))
    return max(2, int(w * scale)), max(2, int(h * scale))


def finish(a, w, h, grain=1.6, seed=0):
    h0, w0 = a.shape[:2]
    x, y = grid(w0, h0)
    a = (
        a * (1 - 0.13 * np.clip((x * x + y * y) / 2.8, 0, 1))[..., None]
        + grain * noise(w0, h0, seed)[..., None]
    )
    return im(a).resize((w, h), Image.Resampling.LANCZOS)


def chrome(w, h, t, seed, f):
    W, H = shader_size(w, h, f)
    x, y = grid(W, H)
    # Smooth distance-like field from three orbiting lobes, with material normals
    angle = t * 0.55 + (seed % 9) * 0.11
    xx = x - 0.08 * math.sin(angle)
    yy = y + 0.04 * math.cos(angle)
    # circular organic outer boundary with an aperture
    theta = np.arctan2(yy, xx)
    r = np.sqrt(xx * xx + yy * yy)
    R = (
        0.69
        + 0.105 * np.cos(3 * theta - angle * 1.7)
        + 0.045 * np.sin(5 * theta + angle)
        + 0.045 * f["bass"]
    )
    outer = 1 - (r / R) ** 2
    inner = (r / (0.17 + 0.055 * np.sin(angle) + 0.028 * f["beat"])) ** 2 - 1
    depth = np.sqrt(np.clip(np.minimum(outer, inner), 0, 1))
    mask = (outer > 0) & (inner > 0)
    gy, gx = np.gradient(depth)
    nx = -gx * H * 0.23
    ny = -gy * H * 0.23
    nz = np.ones_like(nx)
    mag = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= mag
    ny /= mag
    nz /= mag
    # environment reflection (strip lighting, hot edge light)
    rx = 2 * nz * nx
    ry = 2 * nz * ny
    rz = 2 * nz * nz - 1
    stripe = (
        0.5 + 0.5 * np.sin(9 * rx + 3 * ry + angle + 0.27 * math.sin(1.2 * t))
    ) ** 10
    soft = (0.5 + 0.5 * np.cos(3.5 * rx - 2.4 * ry)) ** 3
    hot = np.clip(-rx - ry + 0.25, 0, 1) ** 2
    fres = (1 - nz) ** 1.6
    highlight = np.clip(stripe * 0.9 + soft * 0.28 + fres * 0.3, 0, 1)
    metal = (
        rgb([14, 18, 24])
        + highlight[..., None] * rgb([214, 220, 226])
        + hot[..., None] * rgb([95, 11, 9])
    )
    metal += ((ry > 0.62) * (0.32 + rz * 0.35))[..., None] * rgb([90, 100, 112])
    bg = rgb([9, 8, 13]) + np.exp(-((x + 0.7) ** 2 + (y - 0.1) ** 2) * 2)[
        ..., None
    ] * rgb([59, 6, 9])
    ring = np.abs(np.sqrt((x * 0.8) ** 2 + (y * 1.15) ** 2) - 0.86)
    bg += np.exp(-ring * 170)[..., None] * rgb([108, 24, 22])
    floor = np.exp(-((x * 0.8) ** 2 + ((y - 0.79) * 9) ** 2) * 3)
    bg += floor[..., None] * rgb([70, 9, 12])
    arr = np.where(mask[..., None], metal, bg)
    return finish(arr, w, h, 1.45, seed)


def concrete(w, h, t, seed, f):
    W, H = shader_size(w, h, f)
    x, y = grid(W, H)
    sky = ramp(
        np.clip((y + 1) / 1.72, 0, 1), [(38, 47, 62), (147, 116, 94), (235, 171, 118)]
    )
    sun_x = (1.18 if W >= H else 0.54) - 0.18 * math.sin(0.33 * t)
    sun = np.exp(-((x - sun_x) ** 2 + (y + 0.32) ** 2) * 9)
    sky += sun[..., None] * rgb([40, 18, 5])
    arr = finish(sky, W, H, 0.8, seed)
    d = ImageDraw.Draw(arr)
    unit = min(W, H) * 0.5
    d.ellipse(
        (
            W * 0.5 + (sun_x - 0.21) * unit,
            H * 0.5 + (-0.32 - 0.17) * unit,
            W * 0.5 + (sun_x + 0.21) * unit,
            H * 0.5 + (-0.32 + 0.17) * unit,
        ),
        fill=(241, 201, 158),
    )
    horizon = H * 0.54
    d.rectangle((0, horizon, W, H), fill=(111, 92, 80))
    # World camera with an actual perspective projection, orbit/pan and fog.
    camera = np.array([1.8 * math.sin(t * 0.32), 2.4, -6 + 1.1 * t])
    focal = min(W, H) * 0.95
    vanish = np.array([W * 0.5, H * 0.51])

    def proj(v):
        p = np.asarray(v) - camera
        z = max(0.25, p[2])
        return (
            float(vanish[0] + focal * p[0] / z),
            float(vanish[1] - focal * p[1] / z),
        )

    # Tiles and vanishing-point lines
    for z in range(0, 39, 3):
        p, q = proj((-65, 0, z)), proj((65, 0, z))
        d.line((p, q), fill=(146, 124, 106), width=1)
    for i in range(-12, 13, 2):
        d.line((proj((i, 0, 0)), proj((i, 0, 50))), fill=(148, 124, 104), width=1)
    # Long shadows converge toward the camera, adding time-of-day and architectural scale.
    for i in range(6):
        z = 4 + i * 6.2
        for side in (-1, 1):
            px = side * 4.4 - (1.35 if side < 0 else 0)
            d.polygon(
                [
                    proj((px, 0, z)),
                    proj((px + 1.35, 0, z)),
                    proj((px - 6.3, 0, z + 5.5)),
                    proj((px - 7.65, 0, z + 5.5)),
                ],
                fill=(77, 68, 65),
            )
    faces = []

    def cube(x, y, z, sx, sy, sz, color):
        vs = np.array(
            [
                (x, y, z),
                (x + sx, y, z),
                (x + sx, y + sy, z),
                (x, y + sy, z),
                (x, y, z + sz),
                (x + sx, y, z + sz),
                (x + sx, y + sy, z + sz),
                (x, y + sy, z + sz),
            ]
        )
        for ids, shade in [
            ((0, 1, 2, 3), 0.91),
            ((0, 3, 7, 4), 0.55),
            ((1, 5, 6, 2), 1.08),
            ((3, 2, 6, 7), 1.25),
            ((4, 7, 6, 5), 0.85),
        ]:
            pts = vs[list(ids)]
            Z = pts[:, 2].mean() - camera[2]
            fog = min(0.65, max(0, Z / 60))
            c = rgb(color) * shade * (1 - fog) + rgb([182, 151, 124]) * fog
            faces.append(
                (Z, [proj(p) for p in pts], tuple(np.uint8(np.clip(c, 0, 255))))
            )

    for i in range(6):
        z = 4 + i * 6.2
        height = 6.4 + 1.4 * math.sin(i * 1.4)
        for side in (-1, 1):
            cube(
                side * 4.4 - (1.35 if side < 0 else 0),
                0,
                z,
                1.35,
                height,
                2.1,
                (162, 142, 126),
            )
        if i in (1, 3, 5):
            cube(-5.75, height - 0.7, z, 11.5, 0.95, 2.1, (169, 151, 134))
    for z, p in [(7, -10), (17, 9), (27, -15), (33, 12)]:
        cube(p, 0, z, 3, 11, 2.5, (125, 116, 109))
    for Z, poly, c in sorted(faces, key=lambda item: -item[0]):
        d.polygon(poly, fill=c)
    # Tiny anonymous human scale silhouette
    walk = -0.7 + 0.35 * t
    step = 0.12 * math.sin(5 * t)
    bx, by = proj((walk, 0, 14))
    hx, hy = proj((walk, 1.75 + 0.035 * abs(step * 8), 14))
    size = max(2, by - hy)
    d.ellipse(
        (hx - size * 0.1, hy, hx + size * 0.1, hy + size * 0.2), fill=(44, 39, 38)
    )
    d.polygon(
        [
            (hx - size * 0.11, hy + size * 0.22),
            (hx + size * 0.11, hy + size * 0.22),
            (bx + size * 0.09, by - size * 0.25),
            (bx - size * 0.09, by - size * 0.25),
        ],
        fill=(50, 43, 40),
    )
    d.line(
        (bx, by - size * 0.28, bx - size * step, by),
        fill=(45, 39, 37),
        width=max(1, int(size * 0.075)),
    )
    d.line(
        (bx, by - size * 0.28, bx + size * step, by),
        fill=(45, 39, 37),
        width=max(1, int(size * 0.075)),
    )
    return finish(np.asarray(arr).astype(float), w, h, 2.1, seed)


def font(sz, bold=True):
    files = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf"]
        if bold
        else ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DejaVuSans.ttf"]
    )
    for p in files:
        try:
            return ImageFont.truetype(p, int(sz))
        except OSError:
            pass
    return ImageFont.load_default(size=int(sz))


def broken(w, h, t, seed, f):
    W, H = shader_size(w, h, f)
    x, y = grid(W, H)
    rng = np.random.default_rng(seed)
    base = np.zeros((H, W, 3), np.float32) + rgb([231, 222, 193])
    base += noise(W, H, seed)[..., None] * 7
    img = im(base)
    d = ImageDraw.Draw(img)
    px = int(W * (0.50 + 0.045 * math.sin(t * 0.8)))
    d.polygon(
        [(0, H * 0.23), (W, H * 0.13), (W, H * 0.68), (0, H * 0.83)], fill=(29, 27, 25)
    )
    # Offset print circles and diagonal paper scraps.
    r = min(W, H) * 0.31
    cy = H * 0.47
    d.ellipse((px - r, cy - r, px + r, cy + r), fill=(222, 202, 73))
    for iy in range(0, H, 7):
        for ix in range(0, W, 7):
            rr = math.hypot(ix - px, iy - cy) / r
            if rr < 0.9:
                dot = 1.3 + 2.3 * (
                    0.5 + 0.5 * math.sin(ix * 0.03 + iy * 0.055 + t * 0.7)
                )
                d.ellipse((ix - dot, iy - dot, ix + dot, iy + dot), fill=(33, 31, 27))
    # Angular cutout: black shape with an off-white eye-like slit, no borrowed artwork.
    d.polygon(
        [
            (px - r * 0.55, cy - r * 0.55),
            (px + r * 0.12, cy - r * 0.83),
            (px + r * 0.48, cy - r * 0.15),
            (px + r * 0.16, cy + r * 0.77),
            (px - r * 0.42, cy + r * 0.44),
        ],
        fill=(27, 26, 25),
    )
    d.polygon(
        [
            (px - r * 0.44, cy - r * 0.08),
            (px + r * 0.30, cy - r * 0.16),
            (px + r * 0.10, cy + r * 0.03),
            (px - r * 0.34, cy + r * 0.10),
        ],
        fill=(239, 229, 204),
    )
    pupil = px + r * (0.12 * math.sin(2 * t) - 0.08)
    d.ellipse(
        (pupil - r * 0.055, cy - r * 0.108, pupil + r * 0.055, cy + r * 0.044),
        fill=(187, 46, 29),
    )
    for m in range(3):
        oy = H * (0.13 + m * 0.29) + H * 0.04 * math.sin(t * (0.6 + m * 0.1) + m)
        pts = [(0, oy)]
        for ix in range(0, W + 24, 24):
            pts.append((ix, oy + rng.uniform(-6, 6)))
        pts.extend([(W, oy + H * 0.07), (0, oy + H * 0.09)])
        if m == 2:
            d.polygon(pts, fill=(232, 222, 191))
    # Original graphic lettering in the negative spaces.
    params = f.get("params", {})
    title = params.get("title", "SIGNAL")
    subtitle = params.get("subtitle", "FRACTURE")

    def fit_label(text, maxw, sz):
        F = font(max(8, sz))
        while d.textlength(text, font=F) > maxw and sz > 9:
            sz -= 1
            F = font(sz)
        return F

    d.text(
        (W * 0.12, H * 0.10),
        title,
        font=fit_label(title, W * 0.75, min(H, W) * 0.083),
        fill=(25, 24, 23),
    )
    d.text(
        (W * 0.58, H * 0.80) if W >= H else (W * 0.87, H * 0.80),
        subtitle,
        font=fit_label(subtitle, W * 0.31 if W >= H else W * 0.75, min(H, W) * 0.075),
        fill=(26, 25, 24),
        anchor=None if W >= H else "ra",
    )
    d.line(
        (W * 0.06, H * 0.91, W * 0.47, H * 0.91),
        fill=(30, 28, 25),
        width=max(2, H // 100),
    )
    arr = np.asarray(img).copy()
    # Beat/onset controlled strip displacement; quiet previews have sparse editorial cuts.
    pulse = max(f["onset"], 0.85 if int(t * 2) % 7 == 4 and t % 0.5 < 0.08 else 0)
    if pulse > 0.2:
        for i in range(4):
            a = int((0.23 + 0.14 * i) * H)
            b = min(H, a + max(2, int(7 * pulse)))
            arr[a:b] = np.roll(arr[a:b], int((i - 1.5) * W * 0.04 * pulse), axis=1)
    return finish(arr.astype(float), w, h, 3.8, seed + 3)


def thermal(w, h, t, seed, f):
    W, H = shader_size(w, h, f)
    x, y = grid(W, H)
    xx = x - 0.19 * math.sin(t * 0.6)
    yy = y + 0.025 * math.cos(t)

    def el(cx, cy, rx, ry):
        return np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) * 1.45)

    heat = 1.45 * el(0, -0.62, 0.17, 0.21) + 1.15 * el(0, -0.16, 0.27, 0.39)
    sway = 0.09 * math.sin(1.35 * t)
    heat += 0.84 * el(-0.32 - sway, -0.13 - sway * 2, 0.125, 0.41) + 0.82 * el(
        0.32 + sway, -0.13 + sway * 2, 0.125, 0.41
    )
    heat += 0.93 * el(-0.12, 0.48, 0.13, 0.50) + 0.91 * el(0.12, 0.48, 0.13, 0.50)
    flow = 0.09 * np.sin(10 * xx + 5 * yy - t * 1.9) * np.sin(10 * yy + t * 0.65)
    aura = np.exp(-((xx * 0.95) ** 2 + (yy + 0.05) ** 2) * 2) * (
        0.16 + 0.17 * f["bass"]
    )
    val = np.clip((1 - np.exp(-heat * 1.28)) * 0.91 + flow + aura * 0.65, 0, 1)
    c = ramp(
        val,
        [
            (6, 11, 30),
            (20, 30, 105),
            (64, 43, 170),
            (164, 41, 139),
            (243, 68, 77),
            (255, 164, 69),
            (255, 237, 175),
        ],
    )
    contours = np.exp(-np.abs(np.sin(val * TAU * 6)) * 12) * np.clip(val - 0.07, 0, 0.8)
    c -= contours[..., None] * rgb([62, 49, 22])
    wave = np.exp(-abs(np.sin(yy * 13 + xx * 4 + t * 0.8)) * 20) * np.exp(
        -(xx**2 + yy**2) * 0.8
    )
    c += wave[..., None] * rgb([8, 14, 29])
    return finish(c, w, h, 2.1, seed)


def paper(w, h, t, seed, f):
    W, H = shader_size(w, h, f)
    x, y = grid(W, H)
    sky = ramp((y + 1) / 2, [(28, 31, 63), (64, 63, 109), (175, 112, 105)])
    img = finish(sky, W, H, 3, seed)
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed + 31)
    for a, b, r in zip(
        rng.uniform(0.03, 0.97, 100),
        rng.uniform(0.02, 0.65, 100),
        rng.uniform(0.4, 1.6, 100),
    ):
        d.ellipse((a * W - r, b * H - r, a * W + r, b * H + r), fill=(199, 182, 164))
    cx = W * (0.66 + 0.025 * math.sin(t * 0.4))
    cy = H * 0.31
    rr = min(W, H) * 0.17
    d.ellipse((cx - rr + 4, cy - rr + 5, cx + rr + 4, cy + rr + 5), fill=(56, 39, 71))
    d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(241, 187, 116))
    d.arc((cx - rr, cy - rr, cx + rr, cy + rr), 20, 170, fill=(248, 207, 145), width=3)
    d.ellipse(
        (cx - rr * 0.5, cy - rr * 0.35, cx - rr * 0.16, cy - rr * 0.01),
        fill=(215, 154, 104),
    )
    d.ellipse(
        (cx + rr * 0.2, cy + rr * 0.2, cx + rr * 0.44, cy + rr * 0.44),
        fill=(219, 157, 104),
    )
    # layered cut-paper silhouettes, parallax, edge highlights and shadows
    colors = [(120, 110, 145), (85, 80, 126), (65, 69, 113), (48, 60, 95), (30, 47, 68)]
    for j, c in enumerate(colors):
        phase = t * (0.22 + j * 0.07) + j * 1.8
        xs = np.linspace(-0.2, 1.2, 17)
        ys = (
            0.50
            + j * 0.105
            + 0.08 * np.sin(xs * TAU * (1.2 + j * 0.18) + phase)
            + 0.045 * np.sin(xs * TAU * 3.7 + phase * 0.7)
        )
        pts = [(float(a * W), float(b * H)) for a, b in zip(xs, ys)]
        shadow = [(a, b + 5) for a, b in pts]
        d.polygon(shadow + [(W, H), (0, H)], fill=tuple(int(v * 0.67) for v in c))
        d.polygon(pts + [(W, H), (0, H)], fill=c)
        d.line(pts, fill=tuple(min(255, int(v * 1.18)) for v in c), width=2)
    # Small folded paper vessel near foreground, with a sail.
    bx = W * (0.24 + 0.043 * t)
    by = H * (0.69 + 0.021 * math.sin(2 * t))
    scale = min(W, H) / 360

    def fold(pts, c):
        d.polygon(
            [
                (bx + (px + 0.08 * math.sin(t) * py) * scale, by + py * scale)
                for px, py in pts
            ],
            fill=c,
        )

    fold([(-27, 0), (33, 0), (18, 12), (-17, 12)], (229, 176, 116))
    fold([(0, -34), (0, -3), (-20, -3)], (247, 222, 175))
    fold([(3, -24), (23, -3), (3, -3)], (190, 125, 110))
    fold([(33, 0), (18, 12), (4, 12)], (157, 95, 92))
    return finish(np.asarray(img).astype(float), w, h, 3.3, seed + 4)


def gravity(w, h, t, seed, f):
    W, H = shader_size(w, h, f)
    x, y = grid(W, H)
    r = np.hypot(x, y)
    bg = rgb([5, 10, 20]) + np.exp(-r * r * 1.3)[..., None] * rgb([10, 38, 51])
    halo = np.exp(-(((r - 0.30) * 12) ** 2))
    bg += halo[..., None] * rgb([16, 35, 42])
    img = finish(bg, W, H, 1.5, seed)
    glow = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    gd = ImageDraw.Draw(glow)
    rng = np.random.default_rng(seed)
    # Each stream is a tilted 3-D ellipse, perspective-projected to the image.
    for orbit in range(11):
        rad = 0.37 + orbit * 0.068
        inclination = 0.11 + orbit * 0.16 + 0.18 * math.sin(0.7 * t)
        angle = t * 0.13 + (orbit * 0.32)
        a = np.linspace(0, TAU, 190)
        X = rad * np.cos(a)
        Y = rad * np.sin(a) * math.cos(inclination)
        Z = rad * np.sin(a) * math.sin(inclination)
        xx = X * math.cos(angle) - Y * math.sin(angle)
        yy = X * math.sin(angle) + Y * math.cos(angle)
        perspective = 1 / (1 + 0.28 * Z)
        pts = [
            (
                W * 0.5 + float(v) * min(W, H) * 0.48,
                H * 0.5 + float(b) * min(W, H) * 0.48,
            )
            for v, b in zip(xx * perspective, yy * perspective)
        ]
        col = (
            (18 + orbit * 4, 81 + orbit * 7, 91 + orbit * 6)
            if orbit % 3
            else (145, 103, 55)
        )
        d.line(pts, fill=col, width=1)
        gd.line(pts, fill=col, width=2)
        for j in range(16):
            z = float((j / 16 + orbit * 0.173 + t * (0.07 + orbit * 0.002)) % 1)
            k = int(z * (len(pts) - 1))
            px, py = pts[k]
            rr = (
                (0.8 + 1.8 * (j % 5 == 0) + 1.2 * f["beat"])
                * perspective[k]
                * min(W, H)
                / 360
            )
            color = (216, 247, 226) if orbit % 3 else (255, 207, 117)
            d.ellipse((px - rr, py - rr, px + rr, py + rr), fill=color)
            gd.ellipse((px - rr * 2, py - rr * 2, px + rr * 2, py + rr * 2), fill=color)
    for j in range(115):
        px = rng.uniform(0, W)
        py = rng.uniform(0, H)
        if math.hypot(px - W / 2, py - H / 2) > H * 0.19:
            d.point((px, py), fill=(80, 115, 121))
    core = min(W, H) * 0.128
    d.ellipse(
        (W / 2 - core, H / 2 - core, W / 2 + core, H / 2 + core),
        fill=(7, 14, 22),
        outline=(129, 212, 199),
        width=2,
    )
    gd.ellipse(
        (W / 2 - core, H / 2 - core, W / 2 + core, H / 2 + core),
        outline=(78, 179, 176),
        width=3,
    )
    arr = (
        np.asarray(img).astype(float)
        + np.asarray(glow.filter(ImageFilter.GaussianBlur(4))).astype(float) * 0.66
    )
    return finish(arr, w, h, 1.7, seed)


RENDERERS = dict(
    zip(
        [
            "liquid-chrome",
            "concrete-dreams",
            "broken-signal",
            "thermal-ghost",
            "paper-universe",
            "gravity-field",
        ],
        [chrome, concrete, broken, thermal, paper, gravity],
    )
)

from .studies import STUDIES, scene

RENDERERS.update({k: scene(k) for k in STUDIES})
