# -*- coding: utf-8 -*-
"""Optional LaMa (ONNX) inpainting backend.

Put a LaMa ONNX export at ``models/lama.onnx`` (project root) or point
``WM_LAMA_MODEL`` at it.  ``pip install "watermark-remover[lama]"`` provides
onnxruntime.  Any failure falls back to the OpenCV backend in ``core``.
"""
from __future__ import annotations

import os
from functools import lru_cache

import cv2
import numpy as np

DEFAULT_MODEL = os.path.join(os.path.dirname(__file__), "..", "..", "models", "lama.onnx")
SIZE = 512


def model_path() -> str:
    return os.environ.get("WM_LAMA_MODEL") or os.path.abspath(DEFAULT_MODEL)


@lru_cache(maxsize=1)
def _session(path: str):
    import onnxruntime as ort  # imported lazily: optional dependency

    return ort.InferenceSession(path, providers=["CPUExecutionProvider"])


def inpaint_lama(img: np.ndarray, mask: np.ndarray, path: str | None = None) -> np.ndarray:
    """Inpaint ``img`` (BGR uint8) inside ``mask`` (uint8, 255 = hole)."""
    path = path or model_path()
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"LaMa model not found: {path}\n"
            "Download a LaMa ONNX export and set WM_LAMA_MODEL, "
            "or use --engine telea / ns."
        )

    sess = _session(path)
    height, width = img.shape[:2]
    small = cv2.resize(img, (SIZE, SIZE))[:, :, ::-1].astype(np.float32) / 255.0
    hole = (cv2.resize(mask, (SIZE, SIZE)) > 127).astype(np.float32)

    inp = np.concatenate([small.transpose(2, 0, 1)[None], hole[None, None]], axis=1)
    out = sess.run(None, {sess.get_inputs()[0].name: inp})[0][0]
    out = np.clip(out.transpose(1, 2, 0), 0, 1)[:, :, ::-1]
    out = cv2.resize((out * 255.0).astype(np.uint8), (width, height))

    result = img.copy()
    filled = mask > 127
    result[filled] = out[filled]
    return result
