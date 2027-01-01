"""Rebuild actual MP4 catalog entries. Run with python examples/edit/build.py from root."""

import sys, math, subprocess, json, time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from motion import composite, filters, typekit, render, project, quality
from PIL import Image
import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = ROOT / "site/edit"
LOOKS = {
    k: f"Tone shadows {a} and highlights {b} with {sat:g}× saturation and {contrast:g}× contrast."
    for k, (a, b, sat, contrast) in filters.LOOKS.items()
}
groups = {
    "Effects": filters.FX,
    "Typography": typekit.STYLES,
    "Motion": {**filters.MOTION, **filters.TIME},
    "Transitions": filters.CUTS,
    "Grades": LOOKS,
}
assets = {k: g for g, items in groups.items() for k in items}
mn = [
    "Өнөөдөр миний өдөр",
    "Үүр цайтал",
    "Чамайг мартсангүй",
    "Миний мөрөөдөл",
    "Хэзээ ч битгий бууж өг",
    "Улаанбаатарын шөнө",
]
en = [
    "Today is my day",
    "Until dawn",
    "I remember you",
    "My dream",
    "Never give up",
    "City after dark",
]


def shot(id, a, b, zoom=1.12):
    is_video = id == 4
    return dict(
        kind="video" if is_video else "image",
        source="source/drive.mp4" if is_video else f"source/still{id}.jpg",
        start=a,
        end=b,
        camera=[dict(time=0, zoom=1.02), dict(time=b - a, zoom=zoom, pan_x=0.015)],
    )


def setup(k):
    group = assets[k]
    i = list(groups[group]).index(k)
    d = 3
    if group == "Transitions":
        c = shot(1, 1, 3, 1.25)
        c.update(transition=k, transition_time=1)
        clips = [shot(2, 0, 2, 1.26), c]
    elif group == "Typography":
        d = 4
        clips = [shot(2 if i % 2 else 4, 0, d)]
        for j, line in enumerate([mn[i % 6], en[i % 6]]):
            clips.append(
                dict(
                    kind="text",
                    text=line.upper() if i % 3 != 1 else line,
                    typography=k,
                    accent=["#ecff42", "#ff693c", "#4af6fc"][i % 3],
                    start=j * 2,
                    end=j * 2 + 2,
                    position="center",
                    layer=2,
                    fade_out=0.11,
                    seed=i,
                )
            )
    elif k in filters.TIME:
        clips = [
            shot(4, 0, 3, 1.03),
            dict(
                kind="video",
                source="source/drive.mp4",
                start=1,
                end=3,
                time_map=composite.time_map(k, 2),
                source_start=1,
                mask="wipe",
                reveal=0.23,
            ),
        ]
    else:
        dynamic = group == "Motion" or k in ("feedback", "ghost", "pixel-drift", "echo")
        base = shot(4 if dynamic else [0, 1, 0, 2, 3][i % 5], 0, d, 1.19)
        if k in (
            "half-tone",
            "xerox",
            "neon-edge",
            "silhouette",
            "newsprint",
            "chrome",
            "streak",
        ):
            base = shot(0, 0, d, 1.17)
        c = dict(
            kind="adjustment",
            start=0.58,
            end=d,
            layer=1,
            mask="wipe",
            reveal=0.62,
            feather=0.005,
            effects=[dict(type=k, amount=1)],
            seed=76,
        )
        clips = [base, c]
    return dict(width=640, height=360, duration=d, fps=24, clips=clips)


def make(k):
    dest = OUT / (k + ".mp4")
    conf = setup(k)
    start = time.perf_counter()
    if not dest.exists():
        render.render(project.validate(conf, HERE), HERE, dest, crf=20, progress=False)
    report = quality.verify(dest)
    assert (
        report["frames"] == report["sampled"] == int(conf["duration"] * 24)
        and not report["black_samples"]
    ), (k, report)
    cap = cv.VideoCapture(str(dest))
    frames = []
    for pct in [0.12, 0.37, 0.5, 0.68, 0.86]:
        cap.set(cv.CAP_PROP_POS_FRAMES, round(report["frames"] * pct))
        ok, f = cap.read()
        assert ok
        frames.append(cv.resize(f, (176, 99), interpolation=cv.INTER_AREA))
        if pct == (
            0.5
            if assets[k] == "Transitions"
            else 0.37 if assets[k] == "Typography" else 0.68
        ):
            cv.imwrite(
                str(OUT / (k + ".jpg")),
                cv.resize(f, (480, 270), interpolation=cv.INTER_AREA),
                [cv.IMWRITE_JPEG_QUALITY, 86],
            )
    cap.release()
    strip = np.hstack(frames)
    cv.imwrite(str(ROOT / "work" / ("strip-" + k + ".jpg")), strip)
    report.update(id=k, seconds_elapsed=round(time.perf_counter() - start, 3))
    print(k, report["bytes"], flush=True)
    return report


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    (ROOT / "work").mkdir(exist_ok=True)
    todo = sys.argv[1:] or list(assets)
    with ProcessPoolExecutor(4) as pool:
        results = list(pool.map(make, todo, chunksize=1))
    if not sys.argv[1:]:
        (ROOT / "examples/qa/edit-catalog.json").write_text(
            json.dumps(results, indent=2)
        )
