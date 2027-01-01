"""CPU person segmentation, soft edges and motion-compensated matte stabilization.
Run with the separate optional environment described in docs/EDIT04.md.
No generative editing or background replacement of the source pixels.
"""

import argparse, subprocess, json
from contextlib import contextmanager
from pathlib import Path
import cv2 as cv
import numpy as np


def guided(gray, p, radius=4, eps=0.002):
    k = (radius * 2 + 1,) * 2
    box = lambda x: cv.boxFilter(x, -1, k, normalize=True)
    x, y = box(gray), box(p)
    a = (box(gray * p) - x * y) / (box(gray * gray) - x * x + eps)
    return np.clip(box(a) * gray + box(y - a * x), 0, 1)


@contextmanager
def backend(width, height, model_path):
    if model_path:
        import onnxruntime as ort

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 3
        opts.inter_op_num_threads = 1
        session = ort.InferenceSession(
            str(model_path), sess_options=opts, providers=["CPUExecutionProvider"]
        )
        state = [np.zeros((1, 1, 1, 1), np.float32) for _ in range(4)]
        ratio = np.array([min(1, 256 / max(width, height))], np.float32)

        def predict(img):
            nonlocal state
            inp = np.ascontiguousarray(
                img.transpose(2, 0, 1)[None].astype(np.float32) / 255
            )
            _, alpha, *state = session.run(
                None,
                dict(
                    src=inp,
                    downsample_ratio=ratio,
                    **{f"r{i+1}i": v for i, v in enumerate(state)},
                ),
            )
            return alpha[0, 0]

        yield predict
    else:
        import mediapipe as mp

        with mp.solutions.selfie_segmentation.SelfieSegmentation(
            model_selection=1 if width >= height else 0
        ) as model:
            yield lambda img: model.process(img).segmentation_mask.astype(np.float32)


def process(source, out, width, height, fps, seconds, strength=0.28, model_path=None):
    if not (
        0 <= strength <= 0.6
        and width % 2 == 0
        and height % 2 == 0
        and 1 <= fps <= 60
        and seconds > 0
    ):
        raise ValueError("Invalid matte settings")
    cv.setNumThreads(2)
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-threads",
        "2",
        "-i",
        str(source),
        "-an",
        "-vf",
        f"fps={fps},scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}",
        "-t",
        str(seconds),
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "pipe:1",
    ]
    enc = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "gray",
        "-s",
        f"{width}x{height}",
        "-r",
        str(fps),
        "-i",
        "pipe:0",
        "-c:v",
        "ffv1",
        "-threads",
        "2",
        str(out),
    ]
    dec = subprocess.Popen(command, stdout=subprocess.PIPE)
    writer = subprocess.Popen(enc, stdin=subprocess.PIPE)
    prev = None
    last = None
    n = 0
    report = []
    sh = (max(32, width // 3), max(32, height // 3))
    X, Y = np.meshgrid(
        np.arange(sh[0], dtype=np.float32), np.arange(sh[1], dtype=np.float32)
    )
    try:
        with backend(width, height, model_path) as predict:
            while raw := dec.stdout.read(width * height * 3):
                if len(raw) != width * height * 3:
                    raise RuntimeError("Incomplete input frame")
                img = np.frombuffer(raw, np.uint8).reshape(height, width, 3)
                grey = cv.cvtColor(img, cv.COLOR_RGB2GRAY).astype(np.float32) / 255
                p = predict(img)
                if not model_path:
                    p = guided(grey, p)
                    p = np.clip((p - 0.12) / 0.76, 0, 1)
                small = cv.resize(grey, sh)
                if last is not None:
                    flow = cv.calcOpticalFlowFarneback(
                        (small * 255).astype("uint8"),
                        (last * 255).astype("uint8"),
                        None,
                        0.5,
                        3,
                        15,
                        2,
                        5,
                        1.1,
                        0,
                    )
                    prior = cv.remap(
                        prev,
                        X + flow[:, :, 0],
                        Y + flow[:, :, 1],
                        cv.INTER_LINEAR,
                        borderMode=cv.BORDER_REPLICATE,
                    )
                    warped = cv.remap(
                        last, X + flow[:, :, 0], Y + flow[:, :, 1], cv.INTER_LINEAR
                    )
                    good = cv.resize(np.exp(-10 * abs(small - warped)), (width, height))
                    prior = cv.resize(prior, (width, height))
                    p = (1 - strength * good) * p + strength * good * prior
                prev = cv.resize(p, sh)
                last = small
                writer.stdin.write(np.round(255 * p).astype(np.uint8).tobytes())
                ys, xs = np.where(p > 0.55)
                report.append(
                    dict(
                        time=n / fps,
                        area=float((p > 0.55).mean()),
                        bbox=(
                            [
                                float(xs.min() / width),
                                float(ys.min() / height),
                                float(xs.max() / width),
                                float(ys.max() / height),
                            ]
                            if xs.size
                            else None
                        ),
                        soft=float(((p > 0.1) & (p < 0.9)).mean()),
                    )
                )
                n += 1
    finally:
        dec.stdout.close()
        writer.stdin.close()
        if dec.wait() or writer.wait() or not n:
            raise RuntimeError("Matte render failed")
    Path(str(out) + ".json").write_text(
        json.dumps(
            {
                "backend": (
                    "RVM ONNX recurrent alpha"
                    if model_path
                    else "mediapipe selfie segmentation + guided refinement + optical flow"
                ),
                "frames": n,
                "fps": fps,
                "width": width,
                "height": height,
                "samples": report,
            },
            indent=2,
        )
    )
    print(f"{out}: {n} frames")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source")
    p.add_argument("out")
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--height", type=int, default=540)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--seconds", type=float, default=6)
    p.add_argument("--stabilize", type=float, default=0.28)
    p.add_argument(
        "--rvm-onnx", type=Path, help="Local official RVM FP32 ONNX weights; optional"
    )
    a = p.parse_args()
    process(
        a.source, a.out, a.width, a.height, a.fps, a.seconds, a.stabilize, a.rvm_onnx
    )
