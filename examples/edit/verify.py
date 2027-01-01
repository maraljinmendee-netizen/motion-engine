"""Signal, cut-grid and integrity checks for the demonstration films."""

from build import *
from motion import audio

p = json.loads((HERE / "night-shift.json").read_text())
ref = audio.decode(HERE / "source/nightshift.m4a")
rows = []
for file in (ROOT / "work/night-shift.mp4", OUT / "night-shift.mp4"):
    if not file.is_file():
        continue
    x = audio.decode(file)
    n = min(len(x), len(ref))
    corr = float(np.corrcoef(x[:n], ref[:n])[0, 1])
    assert corr > 0.97
    rows.append(dict(file=str(file.relative_to(ROOT)), samples=n, corr=round(corr, 6)))
delta = [
    abs(c["start"] - round(c["start"] / 0.6) * 0.6)
    for c in p["clips"]
    if c.get("layer", 0) == 0
]
for name in ["edit-catalog", "templates"]:
    clips = json.loads((ROOT / f"examples/qa/{name}.json").read_text())
    for c in clips:
        assert (OUT / (c["id"] + ".mp4")).stat().st_size == c["bytes"]
        assert (
            c["frames"] == c["sampled"]
            and not c["black_samples"]
            and not c.get("full_scale_samples")
        )
    print(name, len(clips), sum(c["frames"] for c in clips))
result = dict(
    audio=rows,
    base_shots=len(delta),
    max_grid_error_ms=round(max(delta) * 1000, 4),
    text_cues=sum(c["kind"] == "text" for c in p["clips"]),
)
print(result)
(ROOT / "examples/qa/sync.json").write_text(json.dumps(result, indent=2))
