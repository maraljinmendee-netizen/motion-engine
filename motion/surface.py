from functools import lru_cache
from PIL import Image
import numpy as np


@lru_cache(maxsize=20)
def noise(w, h, seed):
    return np.random.default_rng(seed).normal(0, 1, (h, w)).astype(np.float32)


def im(a):
    return Image.fromarray(np.uint8(np.clip(a, 0, 255)), "RGB")
