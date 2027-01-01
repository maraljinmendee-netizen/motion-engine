"""Reproducible footage-first preview and feature edit builder. Run from repo root."""

import argparse, json, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from motion import project, render, type04

ROOT = Path(__file__).resolve().parent
MEDIA = ROOT / "source"
# Exact original sample copy, not song lyrics or transcription.
MN = [
    "ҮҮР ЦАЙТАЛ",
    "ӨӨРИЙН ЗАМ",
    "ӨНӨӨДӨР ЭХЭЛНЭ",
    "ӨРГӨН ТЭНГЭР",
    "ӨӨР ӨНГӨ",
    "ӨНГӨРСӨН МӨЧ",
    "ҮҮЛСИЙН ЦААНА",
    "ЁСТОЙ ҮНЭН!",
    "ӨӨРИЙН ХЭМНЭЛ",
    "ҮҮР ЦАЙХАД",
]
EN = [
    "UNTIL DAWN",
    "MY OWN WAY",
    "BEGIN TODAY",
    "OPEN SKY",
    "ANOTHER COLOR",
    "A MOMENT GONE",
    "BEYOND CLOUDS",
    "TRUE SOUND",
    "MY OWN RHYTHM",
    "AT FIRST LIGHT",
]
PRIMARY = ["wall-monument", "floor-inscription", "silk-entry", "mercury", "signal-drop"]


def clip(src, layer=0, matte=False):
    c = dict(kind="video", source=f"source/{src}.mp4", start=0, end=6, layer=layer)
    if matte:
        c["matte_source"] = f"mattes/{src}.mkv"
    return c


def get_project(preset, lang="mn", demo=False):
    r = type04.REGISTRY[preset]
    i = list(type04.REGISTRY).index(preset)
    src = r["footage"]
    w, h = (960, 540) if demo else (640, 360)
    p = dict(width=w, height=h, fps=24, duration=6, clips=[clip(src)])
    if demo:
        # short restrained treatment; preserve the original grade and source pixels
        p["audio"] = "../edit/source/nightshift.m4a"
        p["audio_offset"] = 24 + i * 0.6
    a, b = (MN if lang == "mn" else EN)[i % 10], (MN if lang == "mn" else EN)[
        (i + 5) % 10
    ]
    # Phrase-specific variation without changing the spelling of the sample.
    for j, txt in enumerate([a, b]):
        start = j * 3
        end = start + 3
        c = dict(
            kind="text",
            typography=preset,
            text=txt,
            start=start,
            end=end,
            layer=20,
            word_times=[q * 0.35 for q in range(len(txt.split()))],
            seed=i,
        )
        if preset == "wall-monument":
            c.update(
                anchor=[0.5, 0.36], plate_width=0.93, plate_height=0.53, keyword_index=0
            )
        if preset == "floor-inscription":
            c.update(
                anchor=[0.77, 0.75],
                plate_width=0.31,
                plate_height=0.39,
                perspective=0.30,
                rotation=-6,
                color="#282c33",
            )
        if preset == "signal-drop":
            c.update(anchor=[0.70, 0.78], plate_width=0.52, plate_height=0.31)
        if preset in (
            "headline-column",
            "glyph-assembly",
            "street-stamp",
            "portrait-reveal",
            "brush-mark",
            "chalk-note",
            "spring-rail",
            "off-register",
            "perspective-banner",
        ):
            c["color"] = "#20252b"
        if preset == "depth-counter":
            c.update(color="#1b262c", anchor=[0.70, 0.50], plate_width=0.48)
        if preset == "perspective-banner":
            c.update(
                anchor=[0.73, 0.29],
                plate_width=0.48,
                plate_height=0.40,
                perspective=0.16,
            )
        if preset == "architectural-slice":
            c.update(anchor=[0.47, 0.33], plate_height=0.50)
        if preset == "cutout-passage":
            c.update(anchor=[0.52, 0.34], plate_height=0.54)
        if preset == "film-breath":
            c.update(anchor=[0.73, 0.68], plate_width=0.42)
        if preset == "fracture-index":
            c.update(anchor=[0.72, 0.72], plate_width=0.50, plate_height=0.38)
        if preset == "after-hours":
            c.update(anchor=[0.65, 0.83], plate_width=0.65)
        if preset == "split-poster":
            c.update(anchor=[0.48, 0.34], plate_height=0.47)
        if preset == "mercury":
            c.update(anchor=[0.76, 0.65], plate_width=0.38, plate_height=0.40)
        if preset == "silk-entry":
            c.update(anchor=[0.74, 0.46], plate_width=0.43, color="#171e27")
        if preset == "diagonal-pressure":
            c.update(anchor=[0.53, 0.32], plate_height=0.42)
        if preset == "redaction":
            c.update(anchor=[0.50, 0.30], plate_height=0.26)
        if preset in ("headline-column", "portrait-reveal"):
            c.update(anchor=[0.21, 0.52], plate_width=0.34)
        if preset == "glyph-assembly":
            c.update(anchor=[0.72, 0.51], plate_width=0.44)
        if preset == "brush-mark":
            c.update(anchor=[0.74, 0.48], plate_width=0.44)
        if preset == "spring-rail":
            c.update(anchor=[0.72, 0.79], plate_width=0.44)
        if preset == "off-register":
            c.update(anchor=[0.71, 0.33], plate_width=0.48)
        if preset == "chalk-note":
            c.update(anchor=[0.23, 0.65], plate_width=0.36)
        if preset == "street-stamp":
            c.update(anchor=[0.76, 0.53], plate_width=0.37)
        # On short demo cues, keep the typography deliberately in an architectural zone.
        p["clips"].append(c)
    if r["occlusion"]:
        p["clips"].append(clip(src, 40, True))
    return p


def make(id, lang, demo=False):
    p = get_project(id, lang, demo)
    project.validate(p, ROOT)
    proj = ROOT / (f"{id}-demo.json" if demo else f"{id}-{lang}.json")
    proj.write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n")
    out = (
        ROOT.parents[1]
        / "site"
        / "typography"
        / (id + ("-demo" if demo else "-" + lang) + ".mp4")
    )
    render.render(p, ROOT, out, crf=23 if not demo else 20, progress=False)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            "1.7",
            "-i",
            str(out),
            "-frames:v",
            "1",
            "-q:v",
            "3",
            "-y",
            str(out.with_suffix(".jpg")),
        ],
        check=True,
    )
    print(out.name, flush=True)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--demo", action="store_true")
    a.add_argument("--id")
    a.add_argument("--lang", choices=["mn", "en", "both"], default="both")
    args = a.parse_args()
    for id in ([args.id] if args.id else PRIMARY if args.demo else type04.REGISTRY):
        for lang in (
            ["mn"]
            if args.demo
            else ["mn", "en"] if args.lang == "both" else [args.lang]
        ):
            make(id, lang, args.demo)
