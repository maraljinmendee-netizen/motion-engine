"""Build an editable cut from a song, media bin, preset and optional timed copy."""

import math, json, os, subprocess, bisect
from pathlib import Path
from . import project, audio, composite, typekit, filters, edit


def style(title, intent, pace, color, fx, words, movement, cuts, grade, order):
    return dict(
        title=title,
        description=intent,
        pace=pace,
        accent="#" + color,
        effects=fx.split(),
        typography=words.split(),
        motion=movement.split(),
        transitions=cuts.split(),
        grades=grade.split(),
        order=list(map(int, order)),
    )


TEMPLATES = {
    "ub-rap": style(
        "УБ / After dark",
        "Torn frames on the pickup, Cyrillic punches on the kick. Return to a clean face between hits.",
        3,
        "e9ff32",
        "tear rgb-split blocks",
        "glitch-type impact marker",
        "shock stutter",
        "glitch-cut shred",
        "steel",
        "20413",
    ),
    "velocity": style(
        "Full throttle",
        "Accelerate into the tunnel, freeze at the apex and land on an italic headline.",
        2,
        "ff542e",
        "prism signal streak",
        "headliner stomp word-cut",
        "ramp snap freeze",
        "crash whip-cut",
        "ember",
        "41203",
    ),
    "two-voices": style(
        "Хоёр хэл / Two voices",
        "Trade a highlighted line for a quiet italic answer. Use a soft wipe to change language.",
        4,
        "47f1db",
        "halation grain-film",
        "karaoke subtitle marker",
        "drift boomerang",
        "diagonal dissolve",
        "carbon-blue",
        "02431",
    ),
    "last-train": style(
        "Last train",
        "Leave room after each line. Let shadows drift across warm, softly exposed cuts.",
        6,
        "ffd398",
        "leak halation",
        "subtitle ledger",
        "drift",
        "dissolve defocus",
        "tungsten",
        "31420",
    ),
    "drill": style(
        "Cold front",
        "Hold a stark portrait, then fracture the background with a short backward jump.",
        3,
        "86d7ff",
        "ghost edge-light tear",
        "hollow slice-type",
        "rewind handheld",
        "split tape-cut",
        "arctic",
        "14023",
    ),
    "tape-94": style(
        "Tape 94",
        "Thread a tracking fault through a date-stamped camcorder sequence.",
        4,
        "ffe796",
        "vhs crt gate",
        "terminal cue-card",
        "handheld freeze",
        "tape-cut push-up",
        "copper",
        "32401",
    ),
    "edition": style(
        "First edition",
        "A monochrome contact sheet gives way to elegant, widely spaced credits.",
        5,
        "f35338",
        "contact frame",
        "tracker ledger",
        "drift",
        "page blinds",
        "noir",
        "02314",
    ),
    "cache-miss": style(
        "Cache miss",
        "Chrome headlines skate across low-resolution blocks and colored glass.",
        3,
        "f942f4",
        "mosaic prism fisheye",
        "chrome echo-type",
        "boomerang roll",
        "tiles spin",
        "candy",
        "40132",
    ),
    "packet-loss": style(
        "Packet loss",
        "Drop visual samples around the bass. Reassemble the title on a clean hold.",
        2,
        "64ff99",
        "pixel-drift sort blocks",
        "decode glitch-type",
        "stutter echo",
        "glitch-cut tiles",
        "algae",
        "43210",
    ),
    "print-room": style(
        "Print room",
        "Treat each shot like a torn poster. Mix the halftone image with cut paper type.",
        4,
        "ff9966",
        "half-tone xerox newsprint",
        "paste-up carbon",
        "freeze snap",
        "shred page",
        "news",
        "21304",
    ),
    "quiet-gold": style(
        "Quiet gold",
        "Keep a small metallic wordmark in negative space between measured product inserts.",
        6,
        "f1cb79",
        "edge-light soft-matte",
        "tracker chrome",
        "drift",
        "iris-cut luma",
        "pearl",
        "13042",
    ),
    "night-bus": style(
        "Night bus",
        "Pull colored trails through street lights. Make the title glow on arrival.",
        4,
        "60f5ff",
        "streak neon-edge",
        "afterglow echo-type",
        "drag ramp",
        "ripple-cut clock",
        "orchid",
        "14230",
    ),
    "found-film": style(
        "Found film",
        "Use flare as a splice and let grain linger under a handwritten journal rhythm.",
        5,
        "ffbd85",
        "gate grain-film leak",
        "ledger subtitle",
        "handheld",
        "burn dissolve",
        "sunset",
        "32140",
    ),
    "grid-run": style(
        "Grid run",
        "Rapid geometric wipes divide a moving frame into alternating rhythmic cells.",
        2,
        "e3fa43",
        "mirror scan",
        "split-type pulse",
        "whip ramp",
        "diamond blinds",
        "acid",
        "42013",
    ),
    "blue-hour": style(
        "Blue hour",
        "Bloom softly into a long vocal, then let the next image bleed through.",
        6,
        "ffbacc",
        "fog double halation",
        "focus ripple",
        "drift boomerang",
        "defocus dissolve",
        "lavender",
        "04123",
    ),
    "on-stage": style(
        "On stage",
        "Alternate the wide body shot and the close-up. Break the axis at a chorus.",
        3,
        "ff5f35",
        "rgb-split poster",
        "stomp impact",
        "shock snap",
        "whip-cut push-up",
        "crush",
        "20431",
    ),
    "street-notes": style(
        "Street notes",
        "Hold on details. Use lower thirds and freeze a key gesture like an annotated record.",
        5,
        "ffca42",
        "grain-film frame",
        "cue-card bulletin",
        "handheld freeze",
        "luma diagonal",
        "mercury",
        "30421",
    ),
    "red-room": style(
        "Red room",
        "Outline the subject in hot ink and break the composition into sliding planes.",
        3,
        "ff6d52",
        "ink silhouette",
        "extrude outline-fill",
        "roll rewind",
        "split clock",
        "ruby",
        "02143",
    ),
    "liquid-memory": style(
        "Liquid memory",
        "Bend the edges, mirror a passing detail and melt into a displaced echo.",
        4,
        "dbc5ff",
        "liquify kaleido feedback",
        "ripple curtain",
        "echo rewind",
        "ripple-cut iris-cut",
        "plum",
        "41302",
    ),
    "dispatch": style(
        "Dispatch",
        "Cut between a broadsheet, a fax and a clean broadcast. Let the words carry the story.",
        3,
        "ff592a",
        "newsprint signal duo",
        "bulletin terminal carbon",
        "shutter stutter",
        "page tape-cut",
        "bleach",
        "30241",
    ),
}
SOURCE = Path(__file__).resolve().parents[1] / "examples/edit/source"
PLATES = [SOURCE / f"still{i}.jpg" for i in range(4)] + [SOURCE / "drive.mp4"]


def duration(path):
    return float(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "csv=p=0",
                str(path),
            ]
        )
    )


def export(p):
    def stamp(t):
        sec, ms = divmod(round(t * 1000), 1000)
        m, s = divmod(sec, 60)
        h, m = divmod(m, 60)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"

    def visit(clips, start, stop):
        for c in clips:
            a = start + c["start"]
            b = min(stop, start + c["end"])
            if c.get("kind") == "text" and b > a:
                yield a, b, c["text"]
            elif c.get("kind") == "group":
                yield from visit(c["children"], a, b)

    return "".join(
        f"{i}\n{stamp(a)} --> {stamp(b)}\n{s}\n\n"
        for i, (a, b, s) in enumerate(sorted(visit(p["clips"], 0, p["duration"])), 1)
    )


def build(song, media, recipe, root, srt=None, lyrics=None, cues=None):
    if not isinstance(recipe, dict):
        raise ValueError("Expected a JSON recipe object")
    name = recipe.get("template", "ub-rap")
    if name not in TEMPLATES:
        raise ValueError("Unknown template")
    r = {**TEMPLATES[name], **recipe}
    for k, lib in [
        ("effects", filters.FX),
        ("motion", {**filters.MOTION, **filters.TIME}),
        ("grades", filters.LOOKS),
        ("transitions", filters.CUTS),
        ("typography", typekit.STYLES),
    ]:
        if not isinstance(r[k], list) or any(m not in lib for m in r[k]):
            raise ValueError("Invalid " + k)
    off = r.get("offset", 0)
    fps = r.get("fps", 24)
    if type(fps) is not int or not 1 <= fps <= 60:
        raise ValueError("Expected fps in 1..60")
    if r.get("language", "both") not in ("mn", "en", "both", "mixed", "none"):
        raise ValueError("Unknown language direction")
    if not media and (
        not r["order"]
        or any(type(i) is not int or not 0 <= i < len(PLATES) for i in r["order"])
    ):
        raise ValueError("Invalid demo plate order")
    level = project.finite(r.get("intensity", 0.8), "intensity", 0, 1)
    a = audio.analyze(song, off, r.get("duration") or None)
    d = a["duration"]
    seed = r.get("seed", 57)

    def rel(p):
        return Path(os.path.relpath(Path(p).resolve(), root)).as_posix()

    if r.get("footage_only") and not media:
        raise ValueError("Supply user footage with --media for footage-only editing")
    bin = media or PLATES
    paths = [Path(src) for src in bin]
    videos = {
        s: duration(s)
        for s in paths
        if s.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff"}
    }
    p = dict(
        width=r.get("width", 1280),
        height=r.get("height", 720),
        fps=fps,
        duration=d,
        audio=rel(song),
        audio_offset=off,
        clips=[],
        direction=r,
        sections=a["sections"],
        timing="supplied" if srt or cues else "estimated" if lyrics else "none",
    )
    seq = []
    if not media:
        seq = r["order"]
    else:
        seq = list(range(len(bin)))
    bpm = project.finite(r.get("bpm") or a["bpm_estimate"] or 100, "tempo", 20, 350)
    pace = project.finite(r["pace"], "pace", 1, 32)

    def snap(t):
        if not r.get("bpm"):
            j = bisect.bisect_left(a["onsets"], t)
            nearest = min(
                a["onsets"][max(0, j - 1) : j + 1], key=lambda x: abs(t - x), default=t
            )
            if abs(nearest - t) < 0.14:
                t = nearest
        return round(t * fps) / fps

    points = [0]
    while points[-1] < d:
        t = points[-1]
        i = len(points) - 1
        strength = sum(audio.at(a, t + j * 0.1)["rms"] for j in range(5)) / 5
        count = max(1, round(pace * (1.27 - strength * 0.62) * [1, 0.8, 1.2, 1][i % 4]))
        target = t + count * 60 / bpm
        for section in a["sections"][1:]:
            if (
                abs(section["start"] - target) < 0.42
                and section["start"] > t + 0.42
                and not r.get("bpm")
            ):
                target = section["start"]
        nxt = max(t + 1 / fps, snap(target))
        points.append(d if d - nxt < 0.4 else nxt)
    if "beats" in r:
        points = [0] + [round(b * fps * 60 / bpm) / fps for b in r["beats"]] + [d]
        if any(b <= a for a, b in zip(points, points[1:])):
            raise ValueError("Beat markers must be increasing interior frames")
    elif len(points) < 4 and d >= 6:
        points = [0, round(d * 0.34 * fps) / fps, round(d * 0.64 * fps) / fps, d]

    def pick(key, i):
        return r[key][i % len(r[key])] if r[key] else None

    for i, (t, b) in enumerate(zip(points, points[1:])):
        src = paths[seq[i % len(seq)]]
        v = src in videos
        c = dict(
            kind="video" if v else "image",
            source=rel(src),
            start=t,
            end=b,
            seed=seed + i,
            effects=[],
        )
        if i and i % 4 != 3 and r["transitions"]:
            span = min(0.48 if pace > 4 else 0.26, (b - t) * 0.46)
            p["clips"][-1]["end"] = t + span
            c.update(
                transition=pick("transitions", i - 1 - i // 4), transition_time=span
            )
        length = b - t
        if v:
            c["source_start"] = round(
                max(0, videos[src] - length - 0.6) * ((i * 7 + seed) % 13) / 13, 4
            )
            remaps = [k for k in r["motion"] if k in filters.TIME]
            if remaps and level:
                mapping = composite.time_map(
                    remaps[sum(x["kind"] == "video" for x in p["clips"]) % len(remaps)],
                    length,
                )
                for pt in mapping:
                    pt[1] *= min(
                        1, max(0, videos[src] - c["source_start"] - 1 / fps) / length
                    )
                c["time_map"] = mapping
        zoom = 1.04 + level * (0.12 if i % 3 else 0.23)
        sign = (-1) ** i
        c["camera"] = [
            dict(time=0, zoom=zoom if i % 2 else 1.03),
            dict(time=length, zoom=1.04 if i % 2 else zoom, pan_x=sign * 0.014),
        ]
        if r["grades"]:
            c["effects"].append(dict(type=pick("grades", i), amount=0.83))
        fx = pick("effects", i)
        if fx and level:
            punch = fx in {
                "tear",
                "blocks",
                "rgb-split",
                "signal",
                "sort",
                "pixel-drift",
                "mosaic",
                "feedback",
                "streak",
                "liquify",
                "kaleido",
            }
            e = dict(type=fx, amount=level)
            if punch:
                e["curve"] = [
                    [0, level],
                    [length * 0.22, level * 0.8],
                    [length * 0.5, 0, "smooth"],
                ]
            c["effects"].append(e)
        moves = [k for k in r["motion"] if k in filters.MOTION]
        if moves and level and i % 2 == 0:
            c["effects"].append(
                dict(
                    type=moves[(i // 2) % len(moves)],
                    curve=[[0, level * 0.78], [min(length, 0.55), 0, "smooth"]],
                )
            )
        p["clips"].append(c)
    if srt:
        cues = edit.captions(srt, off, d)
    if lyrics:
        lines = [
            s.strip()
            for s in Path(lyrics).read_text(encoding="utf-8-sig").splitlines()
            if s.strip()
        ]
        if not lines:
            raise ValueError("No lyrics")
        weights = [max(2, len(s.split())) for s in lines]
        edges = (
            [0]
            + [d * sum(weights[:j]) / sum(weights) for j in range(1, len(lines))]
            + [d]
        )
        for j in range(1, len(lines)):
            t = snap(edges[j])
            if edges[j - 1] + 0.12 < t < edges[j + 1] - 0.12:
                edges[j] = t
        cues = [
            dict(text=s, start=u, end=v) for s, u, v in zip(lines, edges, edges[1:])
        ]
    if r.get("language") != "none" and r["typography"]:
        from . import type04

        recent = []
        for i, cue in enumerate(cues or []):
            length = cue["end"] - cue["start"]
            words = cue["text"].split()
            chosen = pick("typography", i)
            if r.get("typography_auto") or any(
                k in type04.REGISTRY for k in r["typography"]
            ):
                strength = audio.at(a, (cue["start"] + cue["end"]) / 2)["rms"]
                boxes = r.get("subject_boxes", [])
                box = next(
                    (q["bbox"] for q in boxes if q["start"] <= cue["start"] < q["end"]),
                    None,
                )
                chosen = (
                    type04.choose(
                        cue["text"],
                        r["typography"],
                        strength,
                        r.get("mood", "neutral"),
                        box,
                        recent[-3:],
                        r.get("genre"),
                    )
                    or chosen
                )
                recent.append(chosen)
            p["clips"].append(
                dict(
                    dict(
                        kind="text",
                        layer=90,
                        position="bottom",
                        accent=r["accent"],
                        seed=seed + i,
                        typography=chosen,
                        fade_out=min(length * 0.12, 0.16),
                        word_times=[j * length / len(words) for j in range(len(words))],
                    ),
                    **cue,
                )
            )
    matte_map = r.get("matte_sources", {})
    if matte_map:
        for shot in [c for c in p["clips"] if c.get("kind") == "video"]:
            source = (root / shot["source"]).resolve()
            match = next(
                (v for k, v in matte_map.items() if Path(k).resolve() == source), None
            )
            if match and any(
                c.get("kind") == "text"
                and type04.REGISTRY.get(c.get("typography"), {}).get("occlusion")
                and c["start"] < shot["end"]
                and c["end"] > shot["start"]
                for c in p["clips"]
            ):
                # Only use this in reviewed shots with identical source trim, timing and transforms.
                # Prefer matte compositing by hand when a crossfade has overlapping shots.
                import copy

                if shot.get("transition") or any(
                    other is not shot
                    and other.get("kind") == "video"
                    and other["start"] < shot["end"]
                    and other["end"] > shot["start"]
                    for other in p["clips"]
                ):
                    continue
                foreground = copy.deepcopy(shot)
                foreground.update(layer=95, matte_source=rel(match))
                p["clips"].append(foreground)
    return project.validate(p, root)
