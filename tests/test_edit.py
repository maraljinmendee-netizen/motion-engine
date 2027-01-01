import json, unittest, tempfile, subprocess
from pathlib import Path
from PIL import Image
import numpy as np
import cv2 as cv
from motion import (
    director as dr,
    composite as co,
    filters,
    typekit as tk,
    render,
    quality,
    project,
    edit,
)

root = Path(__file__).resolve().parents[1]
sample = "Өнөөдөр миний өдөр|Үүр цайтал|Чамайг мартсангүй|Миний мөрөөдөл|Хэзээ ч битгий бууж өг|Улаанбаатарын шөнө|Ёстой cool!\nӨө Үү Ёё".split(
    "|"
)


class Editing(unittest.TestCase):
    def test_text_bounds(self):
        for w, h in [(480, 270), (270, 480), (360, 360)]:
            for name in tk.STYLES:
                for j, line in enumerate(sample):
                    c = dict(
                        typography=name,
                        start=0,
                        end=1,
                        text=line,
                        align=["left", "center", "right"][j % 3],
                        tracking=0.01,
                    )
                    im = tk.draw_type(w, h, c, 0.85, {"beat": 0.5})
                    self.assertIsNotNone(im.getbbox(), (name, line))
                    x, y, r, b = im.getbbox()
                    self.assertTrue(
                        x >= 0.05 * w
                        and y >= 0.05 * h
                        and r <= 0.95 * w
                        and b <= 0.95 * h,
                        (name, line, im.getbbox()),
                    )

    def test_fonts(self):
        alphabet = "АБВГДЕЁЖЗИЙКЛМНОӨПРСТУҮФХЦЧШЩЪЫЬЭЮЯ"
        for face, key in tk.FACES.items():
            self.assertIn(key + ".ttf", tk.path_for(face, alphabet + alphabet.lower()))
        self.assertTrue(tk.path_for("missing", "ӨҮ"))
        with self.assertRaises(ValueError):
            tk.path_for("bold", "\U0010ffff")
        c = dict(typography="marker", text="Е\u0308", start=0, end=1)
        self.assertEqual(
            tk.draw_type(480, 270, c, 0.8, {}).tobytes(),
            tk.draw_type(480, 270, dict(c, text="Ё"), 0.8, {}).tobytes(),
        )

    def test_operators(self):
        rng = np.random.default_rng(123)
        frames = [
            Image.fromarray(
                rng.integers(0, 256, (144, 256, 3), dtype=np.uint8)
            ).convert("RGBA")
            for i in range(3)
        ]
        for k in [*filters.FX, *filters.LOOKS, *filters.MOTION]:

            def trace(amount):
                state = {}
                return [
                    filters.process(
                        img, k, 0.28 + i * 0.07, amount, 27, state, i, 1
                    ).tobytes()
                    for i, img in enumerate(frames)
                ]

            x = trace(1)
            self.assertEqual(x, trace(1), k)
            self.assertNotEqual(x, trace(0.1), k)

    def test_cuts(self):
        a = Image.open(dr.PLATES[0]).resize((192, 108)).convert("RGBA")
        b = Image.open(dr.PLATES[1]).resize(a.size).convert("RGBA")
        for k in filters.CUTS:
            f = lambda x: filters.transition(a, b, k, x, 20).tobytes()
            self.assertEqual(f(0), a.tobytes(), k)
            self.assertEqual(f(1), b.tobytes(), k)
            self.assertTrue(f(0.5) not in (a.tobytes(), b.tobytes()), k)

    def test_temporal(self):
        self.assertEqual(co.value_at(co.time_map("rewind", 3), 1), 2)
        self.assertEqual(co.value_at(co.time_map("freeze", 4), 3), 2)
        self.assertEqual(co.value_at([[0, 0], [1, 1, "hold"]], 0.9), 0)
        self.assertEqual(co.value_at([[0, 0], [1, 1, "smooth"]], 0.25), 0.15625)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "frames.mp4"
            frames = np.repeat(np.arange(60, dtype="u1") * 4, 128 * 72 * 3)
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "rgb24",
                    "-s",
                    "128x72",
                    "-r",
                    "12",
                    "-i",
                    "-",
                    "-pix_fmt",
                    "yuv420p",
                    str(path),
                ],
                input=frames.tobytes(),
                check=True,
            )
            v = render.VideoReader({"time_map": [[0, 4], [4, 0]]}, path, 128, 72, 12)
            try:
                for j in [50, 49, 32, 6, 0, 0, 41]:
                    self.assertLess(abs(np.asarray(v.get(j)).mean() - 4 * j), 4)
            finally:
                v.close()

    def test_nested(self):
        child = dict(kind="image", source=str(dr.PLATES[0]), start=0, end=1)
        group = dict(
            kind="group",
            children=[child],
            start=0,
            end=1,
            blend="screen",
            mask="circle",
            feather=0.06,
        )
        p = dict(
            width=256,
            height=144,
            fps=12,
            duration=1,
            clips=[
                group,
                dict(kind="adjustment", start=0, end=1, stack="A", opacity=0.54),
            ],
            stacks={"A": [dict(type="rgb-split", curve=[[0, 0], [1, 1]])]},
        )
        project.validate(p, root)
        c = render.prepare(p, root, None)
        self.assertNotEqual(
            render.frame(p, 0.3, None, c).tobytes(),
            render.frame(p, 0.7, None, c).tobytes(),
        )
        render.close_cache(c)
        with self.assertRaises(ValueError):
            project.validate(dict(p, stacks={}))

    def test_tracking(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "move.avi"
            v = cv.VideoWriter(
                str(path), cv.VideoWriter_fourcc(*"MJPG"), 24, (320, 180)
            )
            for i in range(24):
                img = np.zeros((180, 320, 3), "u1")
                cv.rectangle(
                    img, (80 + 2 * i, 90), (120 + 2 * i, 135), (255, 255, 255), -1
                )
                v.write(img)
            v.release()
            keys = co.track(path, 0.25, 0.5, 1)
            self.assertAlmostEqual(keys[-1]["x"], 122 / 320, places=2)

    def test_edit_and_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            txt = d / "cues.txt"
            txt.write_text("Өглөө ирлээ\nHello world")
            r = dict(
                template="velocity", duration=2, width=240, height=240, fps=12, pace=1
            )
            p = dr.build(
                dr.SOURCE / "nightshift.m4a",
                [dr.PLATES[-1], dr.PLATES[0]],
                r,
                d,
                lyrics=txt,
            )
            self.assertEqual(p["timing"], "estimated")
            sub = d / "test.srt"
            sub.write_text(dr.export(p))
            self.assertEqual(
                [c["text"] for c in edit.captions(sub, 0, 2)],
                txt.read_text().splitlines(),
            )
            orig = d / "project.json"
            orig.write_text(json.dumps(p))
            path = edit.bundle(orig, d / "portable")
            p, base = project.read(path)
            for i in range(2):
                render.render(p, base, d / f"{i}.mp4", progress=False)
            q = quality.verify(d / "0.mp4")
            self.assertEqual(q["sampled"], 24)
            self.assertFalse(q["black_samples"] or q["full_scale_samples"])
            self.assertEqual((d / "0.mp4").read_bytes(), (d / "1.mp4").read_bytes())

    def test_recipe(self):
        s = dr.SOURCE / "nightshift.m4a"
        for name in dr.TEMPLATES:
            p = dr.build(s, [], dict(template=name, duration=7.5), root)
            self.assertTrue(any("transition" in c for c in p["clips"]))
            self.assertFalse(any(c["kind"] == "text" for c in p["clips"]))
        with self.assertRaises(ValueError):
            dr.build(s, [], dict(effects=["typo"]), root)

        for r in [
            dict(fps=0),
            dict(fps=-1),
            dict(order=[]),
            dict(language="invalid"),
            dict(beats=[2, 1], duration=3),
        ]:
            with self.assertRaises(ValueError):
                dr.build(s, [], r, root)

    def test_word_times(self):
        c = dict(
            kind="text",
            typography="marker",
            text="Өө Hi",
            start=0,
            end=2,
            word_times=[0, 0.88],
        )
        self.assertEqual(tk.words_at(c, 0.87)[0], 0)
        self.assertEqual(tk.words_at(c, 0.88)[0], 1)
        with self.assertRaises(ValueError):
            project.validate(
                dict(
                    width=1280,
                    height=720,
                    duration=2,
                    fps=24,
                    clips=[dict(c, word_times=[0.88, 0.1])],
                )
            )
