"""Compact noisy clips and assemble an original bilingual 48-second sampler."""

from build import *
from motion.director import TEMPLATES


def check(k):
    src = OUT / (k + ".mp4")
    if src.stat().st_size > 2500000:
        temp = ROOT / "work" / (k + ".mp4")
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                str(src),
                "-c:v",
                "libx264",
                "-threads",
                "2",
                "-preset",
                "fast",
                "-crf",
                "26",
                "-maxrate",
                "1550k",
                "-bufsize",
                "1600k",
                "-c:a",
                "copy",
                "-movflags",
                "faststart",
                str(temp),
            ],
            check=True,
        )
        temp.replace(src)
    return dict(id=k, **quality.verify(src))


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        results = list(pool.map(check, TEMPLATES))
    (ROOT / "examples/qa/templates.json").write_text(json.dumps(results, indent=2))
    clips = []
    for j, k in enumerate(
        [
            "glitch-type",
            "tear",
            "impact",
            "rgb-split",
            "marker",
            "shred",
            "paste-up",
            "half-tone",
            "chrome",
            "feedback",
            "bulletin",
            "stutter",
            "split-type",
            "tape-cut",
            "decode",
            "whip-cut",
            "headliner",
            "leak",
            "afterglow",
            "ramp",
            "extrude",
            "blocks",
            "echo-type",
            "glitch-cut",
            "tracker",
            "luma",
            "cue-card",
            "double",
            "subtitle",
            "gate",
            "karaoke",
            "terminal",
        ]
    ):
        clips.append(
            dict(
                kind="video",
                start=j * 1.5,
                end=(j + 1) * 1.5,
                source="../../site/edit/" + k + ".mp4",
                source_start=(
                    (0.25 if j % 4 == 0 else 2.25)
                    if assets[k] == "Typography"
                    else 0.84
                ),
            )
        )
    p = dict(
        width=640,
        height=360,
        fps=24,
        duration=48,
        clips=clips,
        audio="source/nightshift.m4a",
        audio_offset=24,
    )
    (HERE / "showcase.json").write_text(json.dumps(p, indent=2))
    out = OUT / "showcase.mp4"
    render.render(project.validate(p, HERE), HERE, out, crf=25, progress=False)
    print(quality.verify(out))
