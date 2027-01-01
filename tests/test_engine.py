import json, tempfile, unittest, wave, subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from motion import audio, project, render, quality
from motion.presets import STYLES
from motion.visuals import RENDERERS


class EngineTests(unittest.TestCase):
    def test_click_tempo(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "clock.wav"
            sr = 22050
            # Diagnostic non-musical impulses at 120/min; test input only.
            y = np.zeros(sr * 8, dtype=np.float32)
            for i in range(16):
                a = int((0.10 + i * 0.5) * sr)
                n = 400
                y[a : a + n] = (
                    0.75
                    * np.exp(-np.arange(n) / 70)
                    * np.sin(np.arange(n) * 2 * np.pi * 1700 / sr)
                )
            with wave.open(str(path), "wb") as w:
                w.setparams((1, 2, sr, 0, "NONE", ""))
                w.writeframes((y * 32767).astype("<i2").tobytes())
            a = audio.analyze(path)
            self.assertIsNotNone(a["bpm_estimate"])
            self.assertLess(abs(a["bpm_estimate"] - 120), 4)
            self.assertGreater(len(a["beats"]), 12)

    def test_silent_audio(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "silent.wav"
            with wave.open(str(path), "wb") as w:
                w.setparams((1, 2, 22050, 0, "NONE", ""))
                w.writeframes(b"\0" * 44100)
            self.assertIsNone(audio.analyze(path)["bpm_estimate"])

    def test_plan_and_validation(self):
        p = project.plan(None, seconds=8)
        self.assertEqual(p["clips"][0]["start"], 0)
        self.assertEqual(p["clips"][-1]["end"], 8)
        project.validate(p)
        p["clips"][0]["style"] = "fake"
        with self.assertRaises(ValueError):
            project.validate(p)

    def test_all_styles_seed_repeat_motion(self):
        f = audio.at(None, 0)
        for s in STYLES:
            a = np.asarray(RENDERERS[s](320, 180, 0.1, 42, f))
            b = np.asarray(RENDERERS[s](320, 180, 0.1, 42, f))
            c = np.asarray(RENDERERS[s](320, 180, 1.4, 42, f))
            self.assertEqual(a.shape, (180, 320, 3))
            self.assertTrue(np.array_equal(a, b), s)
            self.assertGreater(np.mean(np.abs(a.astype(float) - c)), 0.5, s)

    def test_portrait_presets(self):
        for s, renderer in RENDERERS.items():
            a = np.asarray(renderer(180, 320, 0.8, 42, audio.at(None, 0)))
            self.assertEqual(a.shape, (320, 180, 3), s)
            self.assertGreater(a.mean(), 3, s)

    def test_camera(self):
        k = [dict(time=0, zoom=1), dict(time=2, zoom=2, pan_x=0.1)]
        self.assertAlmostEqual(render.camera_at(k, 1)["zoom"], 1.5)
        self.assertAlmostEqual(render.camera_at(k, 1)["pan_x"], 0.05)

    def test_end_to_end_composite_import_audio(self):
        with tempfile.TemporaryDirectory() as dd:
            d = Path(dd)
            p = project.plan(None, seconds=1, width=320, height=180, fps=12)
            render.render(p, d, d / "source.mp4", progress=False)
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "sine=frequency=1000:duration=1",
                    "-y",
                    str(d / "test.wav"),
                ],
                check=True,
            )
            Image.new("RGBA", (320, 180), (245, 128, 31, 100)).save(d / "overlay.png")
            q = dict(
                width=320,
                height=180,
                fps=12,
                duration=1,
                audio="test.wav",
                clips=[
                    dict(kind="video", source="source.mp4", start=0, end=1),
                    dict(
                        kind="image",
                        source="overlay.png",
                        start=0.1,
                        end=0.9,
                        layer=1,
                        fade_in=0.2,
                        fade_out=0.2,
                        opacity=0.5,
                    ),
                    dict(
                        kind="text",
                        text="MOTION TEST",
                        start=0.25,
                        end=0.9,
                        position="center",
                        layer=2,
                    ),
                    dict(
                        style="gravity-field",
                        start=0.5,
                        end=1,
                        layer=3,
                        fade_in=0.5,
                        effects=[dict(type="bloom", amount=0.3)],
                    ),
                ],
            )
            project.validate(q, d)
            render.render(q, d, d / "output.mp4", progress=False)
            r = quality.verify(d / "output.mp4")
            self.assertEqual(r["frames"], 12)
            self.assertEqual(r["audio_codec"], "aac")
            self.assertEqual(r["black_samples"], 0)


if __name__ == "__main__":
    unittest.main()
