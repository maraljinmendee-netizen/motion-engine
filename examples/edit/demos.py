from build import *
from motion import director
import resource

song = director.SOURCE / "nightshift.m4a"


def cue(t, b, text, style=None, pos="center", **kw):
    row = dict(start=t, end=b, text=text, position=pos, **kw)
    if style:
        row["typography"] = style
    return row


def film():
    beats = [
        4,
        8,
        14,
        16,
        19,
        22,
        24,
        28,
        31,
        32,
        36,
        38,
        40,
        42,
        44,
        48,
        49,
        51,
        54,
        56,
        60,
        64,
        66,
        70,
        72,
        75,
        76,
        80,
        86,
        90,
        94,
        96,
        100,
        108,
        116,
        120,
        124,
        128,
        130,
        132,
        134,
        136,
        140,
        142,
        145,
        148,
        152,
        154,
        156,
        160,
        166,
        170,
        174,
        176,
        179,
        180,
        184,
        186,
        188,
        192,
        196,
    ]
    r = dict(
        template="ub-rap",
        width=1280,
        height=720,
        beats=beats,
        bpm=100,
        order=[
            3,
            2,
            0,
            1,
            4,
            0,
            2,
            1,
            3,
            4,
            0,
            1,
            2,
            4,
            1,
            0,
            3,
            4,
            2,
            0,
            1,
            4,
            0,
            2,
            3,
            1,
            4,
            0,
            2,
            3,
            1,
            0,
            4,
            3,
            0,
            2,
            1,
            4,
            0,
            1,
            3,
            2,
            4,
            0,
            3,
            1,
            4,
            2,
            1,
            0,
            3,
            4,
            1,
            2,
            0,
            3,
            4,
            0,
            2,
            4,
            1,
            0,
        ],
        motion=["ramp", "freeze", "rewind", "boomerang"],
        effects=[],
        grades=[],
        transitions=[],
    )
    lines = [
        (1.2, 3.8, "УЛААНБААТАР  /  02:14", "terminal", "bottom"),
        (4.8, 8.4, "NIGHT SHIFT", "tracker"),
        (9.6, 11.8, "ҮҮР ЦАЙТАЛ", "impact"),
        (14.4, 17.4, "The streets are awake.", "subtitle", "bottom"),
        (19.2, 22.6, "Улаанбаатарын шөнө", "karaoke", "bottom"),
        (24, 26.3, "ӨНӨӨДӨР", "glitch-type"),
        (26.4, 28.6, "МИНИЙ ӨДӨР", "headliner"),
        (30.6, 33.5, "RUN IT BACK", "stomp"),
        (36, 38.3, "Дахиад нэг удаа", "marker", "bottom"),
        (40.8, 43.1, "ONE MORE TURN", "slice-type"),
        (45.6, 47.9, "ЗОГС", "impact"),
        (49.2, 53.6, "The tape keeps turning.", "ledger", "bottom"),
        (56.4, 59.9, "Чамайг мартсангүй", "focus", "bottom"),
        (61.2, 65.4, "I kept your voice.", "subtitle", "bottom"),
        (69.6, 73.2, "Соронзон хальсанд.", "subtitle", "bottom"),
        (74.4, 76.7, "PLAY  ▶", "terminal", "bottom"),
        (76.8, 79, "МИНИЙ МӨРӨӨДӨЛ", "echo-type"),
        (81.6, 83.9, "NO BRAKES", "headliner"),
        (85.2, 88.5, "Хэзээ ч битгий бууж өг", "karaoke", "bottom"),
        (91.2, 94.5, "DON’T LET GO", "chrome"),
        (96.6, 100.5, "Улаанбаатар  /  05:40", "terminal", "bottom"),
        (102, 105, "The first bus.", "ledger", "bottom"),
        (105.6, 107.9, "ХОТ СЭРЛЭЭ", "impact"),
        (110.4, 112.7, "DAYBREAK", "curtain"),
        (115.2, 119.6, "ҮҮР ЦАЙТАЛ", "tracker"),
    ]
    p = director.build(song, [], r, HERE, cues=[cue(*x) for x in lines])
    for i, c in enumerate(p["clips"]):
        t = c["start"]
        if c["kind"] == "text":
            if t >= 96:
                c["accent"] = "#ffb467"
            continue
        slow = t < 9.59 or 48 <= t < 76.79 or 96 <= t < 105.59 or t >= 115.19
        grade = (
            "tungsten"
            if t >= 105.59
            else "silver" if 60 <= t < 76.79 else "steel" if t < 48 else "carbon-blue"
        )
        c["effects"] = [dict(type=grade, amount=0.67)]
        length = c["end"] - t
        if slow:
            c["camera"] = [
                dict(time=0, zoom=1.04),
                dict(time=length, zoom=1.145, pan_x=0.035),
            ]
            if i % 3 == 0:
                c["effects"].append(dict(type="halation", amount=0.38))
        elif i % 3 != 0:
            c["effects"].append(
                dict(
                    type=[
                        "tear",
                        "shock",
                        "rgb-split",
                        "prism",
                        "snap",
                        "blocks",
                        "ghost",
                    ][i % 7],
                    curve=[[0, 0.92], [0.08, 0.76], [min(length, 0.39), 0, "smooth"]],
                )
            )
        if i and (slow or i % 3 == 0):
            c["transition"] = (
                "dissolve"
                if slow
                else ["glitch-cut", "tape-cut", "whip-cut", "split"][i // 3 % 4]
            )
            c["transition_time"] = min(length * 0.4, 0.56 if slow else 0.22)
            p["clips"][i - 1]["end"] += c["transition_time"]
    p["clips"].append(
        dict(
            kind="adjustment",
            start=60,
            end=72,
            layer=20,
            opacity=0.42,
            effects=[dict(type="vhs", amount=0.68)],
        )
    )
    p["clips"].append(
        dict(
            kind="image",
            source="source/still3.jpg",
            layer=21,
            start=64.8,
            end=69.6,
            opacity=0.43,
            blend="screen",
            fade_in=1,
            fade_out=1.2,
        )
    )
    project.validate(p, HERE)
    (HERE / "night-shift.json").write_text(json.dumps(p, ensure_ascii=False, indent=2))
    print(render.render(p, HERE, ROOT / "work/night-shift.mp4", crf=18), flush=True)
    print(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


def demo(k):
    i = list(director.TEMPLATES).index(k)
    lines = [
        ["УБ • 03:00", "ӨНӨӨДӨР", "МИНИЙ ӨДӨР", "ҮҮР ЦАЙТАЛ"],
        ["NO BRAKES", "CHASING LIGHT", "FALL BACK", "FULL SPEED"],
        ["Үүр цайтал", "Until dawn", "Миний мөрөөдөл", "My dream"],
        ["Last train", "Чамайг мартсангүй", "I remember you", "05:30"],
    ][i % 4]
    if i >= 4:
        lines = [
            director.TEMPLATES[k]["title"].upper(),
            mn[i % 6],
            en[i % 6],
            "УБ / 0" + str(i % 6) + ":24",
        ]
    conf = dict(
        template=k,
        offset=[24, 76.8, 9.6, 48, 38.4, 14.4, 60, 81.6, 105.6, 28.8][i % 10],
        duration=9.6,
        width=640,
        height=360,
        bpm=100,
    )
    cues = [
        cue(j * 2.4, j * 2.4 + 2.32, s, pos="center" if j % 2 == 0 else "bottom")
        for j, s in enumerate(lines)
    ]
    p = director.build(song, [], conf, HERE, cues=cues)
    dest = OUT / (k + ".mp4")
    if not dest.exists():
        render.render(p, HERE, dest, crf=21, progress=False)
    q = quality.verify(dest)
    print(k, len(p["clips"]), q, flush=True)
    cap = cv.VideoCapture(str(dest))
    frames = []
    for t in [0.9, 1.9, 3.7, 5.9, 7.8, 8.9]:
        cap.set(1, int(t * 24))
        _, im = cap.read()
        if t == 1.9:
            cv.imwrite(str(OUT / (k + ".jpg")), cv.resize(im, (480, 270)))
        frames.append(cv.resize(im, (176, 99)))
    cv.imwrite(str(ROOT / "work" / ("demo-" + k + ".jpg")), np.hstack(frames))
    cap.release()
    return dict(id=k, **q)


if __name__ == "__main__":
    if "film" in sys.argv:
        film()
    else:
        with ProcessPoolExecutor(4) as pool:
            results = list(pool.map(demo, director.TEMPLATES))
        (ROOT / "examples/qa/templates.json").write_text(json.dumps(results, indent=2))
