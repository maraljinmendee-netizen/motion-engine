"""Decode all frames and audio. Low-resolution visual metrics are triage cues."""

from pathlib import Path
import json, subprocess
import numpy as np


def probe(path):
    d = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_format",
                "-show_streams",
                "-of",
                "json",
                str(path),
            ]
        )
    )
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    data = dict(
        width=v["width"],
        height=v["height"],
        fps=v["avg_frame_rate"],
        frames=int(v.get("nb_frames", 0)),
        duration=float(d["format"]["duration"]),
        video_codec=v["codec_name"],
        pixel_format=v["pix_fmt"],
        audio_codec=a["codec_name"] if a else None,
        bytes=Path(path).stat().st_size,
    )
    if a:
        data.update(audio_rate=int(a["sample_rate"]), channels=a["channels"])
        for k in ("duration", "start_time"):
            if k in a and k in v:
                data["av_" + k + "_delta_ms"] = round(
                    1000 * (float(a[k]) - float(v[k])), 2
                )
    return data


def samples(path, options, size, dtype):
    cmd = (
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-threads",
            "2",
            "-i",
            str(path),
        ]
        + options
        + ["pipe:1"]
    )
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        while raw := proc.stdout.read(size):
            yield np.frombuffer(raw, dtype=dtype)
        if proc.wait():
            raise ValueError("Decode failed")


def verify(path):
    report = probe(path)
    means = []
    changes = []
    prev = None
    for buf in samples(
        path,
        [
            "-filter_threads",
            "1",
            "-vf",
            "scale=96:54",
            "-an",
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray",
        ],
        96 * 54,
        "u1",
    ):
        if len(buf) != 96 * 54:
            raise ValueError("Partial frame")
        cur = buf.astype("f")
        means.append(float(cur.mean()))
        if prev is not None:
            changes.append(float(np.mean(abs(prev - cur))))
        prev = cur
    if not means or report["frames"] not in (0, len(means)):
        raise ValueError("Incorrect number of frames")
    report.update(
        decoded=True,
        sampled=len(means),
        min_luma=round(min(means), 2),
        black_samples=int(np.sum(np.array(means) < 3)),
        avg_frame_change=round(float(np.mean(changes)), 4) if changes else 0,
        static_samples=int(np.sum(np.asarray(changes) < 0.15)),
        large_changes=[i + 1 for i, n in enumerate(changes) if n > 35][:100],
    )
    if report["audio_codec"]:
        peak = total = n = clips = 0
        for y in samples(path, ["-vn", "-f", "f32le"], 65536, "<f4"):
            peak = max(peak, float(np.max(abs(y))))
            clips += int(np.count_nonzero(abs(y) >= 1))
            total += float(np.sum(y * y))
            n += len(y)
        if n == 0:
            raise ValueError("No audio decoded")
        report.update(
            audio_peak=round(peak, 5),
            audio_rms=round((total / n) ** 0.5, 6),
            full_scale_samples=clips,
        )
    return report
