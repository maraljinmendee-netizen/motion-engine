import json, tempfile, unittest, shutil
from pathlib import Path
import numpy as np
from motion import audio, project, quality, edit, render
from PIL import Image


class Production(unittest.TestCase):
    song = Path(__file__).resolve().parents[1] / "examples/demo/original-score.wav"

    def test_envelope_and_section_coverage(self):
        with tempfile.TemporaryDirectory() as d:
            a = audio.write_analysis(self.song, Path(d) / "fresh/a.json")
            self.assertEqual(len(a["waveform"]), 361)
            self.assertTrue(0.3 < a["peak"] < 1)
            self.assertEqual(a["sections"][0]["start"], 0)
            self.assertEqual(a["sections"][-1]["end"], 18)
            self.assertGreater(len(a["beats"]), 30)
            self.assertAlmostEqual(audio.at(a, a["beats"][1])["beat"], 1)

    def test_pacing_and_multiple_styles(self):
        a = audio.analyze(self.song)
        walk = project.plan(a, genre="ambient")
        run = project.plan(a, genre="rock", mood="dark", also=["umbra-gate"])
        self.assertLess(len(walk["clips"]), len(run["clips"]))
        self.assertEqual(run["clips"][-1]["style"], "umbra-gate")
        self.assertLess(run["clips"][0]["params"]["light"], 1)
        for c, d in zip(run["clips"], run["clips"][1:]):
            self.assertEqual(c["end"], d["start"])

    def test_subtitle_trim_safe_area(self):
        with tempfile.TemporaryDirectory() as d:
            s = Path(d) / "sample.srt"
            s.write_text(
                "1\n00:00:00,500 --> 00:00:01,400\nNight falls\n\n2\n00:00:03,000 --> 00:00:04,000\nExcluded\n"
            )
            cues = edit.captions(s, 1, 1)
            self.assertEqual(len(cues), 1)
            self.assertAlmostEqual(cues[0]["end"], 0.4)
            bounds = render.text_img(360, 640, cues[0]).getbbox()
            self.assertGreaterEqual(bounds[0], 18)
            self.assertLessEqual(bounds[2], 342)
            with self.assertRaises(ValueError):
                render.text_img(180, 320, dict(text="Y" * 100))

    def test_mix_relocate_mask_and_blur(self):
        with tempfile.TemporaryDirectory() as dd:
            d = Path(dd)
            shutil.copyfile(self.song, d / "a.wav")
            Image.new("RGB", (80, 80), "red").save(d / "a.png")
            p = dict(
                width=160,
                height=160,
                fps=12,
                duration=1,
                samples=2,
                audio="a.wav",
                audio_tracks=[
                    dict(
                        source="a.wav",
                        source_start=1,
                        start=0.1,
                        end=0.9,
                        fade_out=0.2,
                        fade_in=0.1,
                        gain=0.3,
                    )
                ],
                clips=[
                    dict(style="night-platform", start=0, end=1),
                    dict(
                        start=0,
                        end=1,
                        kind="image",
                        source="a.png",
                        mask="iris",
                        reveal=0.5,
                    ),
                ],
            )
            (d / "p.json").write_text(json.dumps(p))
            path = edit.bundle(d / "p.json", d / "portable")
            self.assertEqual(len(list((d / "portable/media").iterdir())), 2)
            (d / "a.wav").unlink()
            bundle, base = project.read(path)
            render.render(bundle, base, d / "out.mp4", progress=False)
            q = quality.verify(d / "out.mp4")
            self.assertEqual(q["frames"], 12)
            self.assertEqual(q["audio_rate"], 48000)
            self.assertGreater(q["audio_peak"], 0.05)
            self.assertEqual(q["full_scale_samples"], 0)
            self.assertLess(abs(q["av_duration_delta_ms"]), 42)

    def test_keyframe_curves_and_invalid(self):
        for method, t in [("in", 1.25), ("out", 1.75), ("linear", 1.5), ("hold", 1)]:
            keys = [dict(time=0), dict(time=1, ease=method, zoom=2)]
            self.assertEqual(render.camera_at(keys, 0.5)["zoom"], t)
        p = project.plan(None, seconds=1)
        p["clips"][0]["mask"] = "oops"
        with self.assertRaises(ValueError):
            project.validate(p)

    def test_square_presets(self):
        from motion.visuals import RENDERERS

        for k, r in RENDERERS.items():
            a = np.asarray(r(192, 192, 1, 20, audio.at(None, 1)))
            self.assertGreater(a.std(), 9, k)
            self.assertEqual(a.shape, (192, 192, 3))
