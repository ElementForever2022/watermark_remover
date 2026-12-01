# -*- coding: utf-8 -*-
"""Core image operations: mask building, inpainting, watermark auto-detection."""
from __future__ import annotations

import re
from typing import Iterable, Sequence

import cv2
import numpy as np

Rect = tuple  # (x, y, w, h)

ENGINES = ("telea", "ns", "lama")


def parse_rect(text: str) -> Rect:
    """Parse ``"x,y,w,h"`` into a tuple of four ints."""
    parts = re.split(r"[,\s]+", text.strip())
    if len(parts) != 4:
        raise ValueError(f"rect must be 'x,y,w,h', got {text!r}")
    x, y, w, h = (int(float(p)) for p in parts)
    if w <= 0 or h <= 0:
        raise ValueError(f"rect width/height must be positive, got {text!r}")
    return x, y, w, h


def parse_rects(values: Iterable[str] | None) -> list[Rect]:
    return [parse_rect(v) for v in (values or [])]


def clamp_rect(rect: Rect, width: int, height: int) -> Rect:
    x, y, w, h = rect
    x = max(0, min(x, width - 1))
    y = max(0, min(y, height - 1))
    w = max(1, min(w, width - x))
    h = max(1, min(h, height - y))
    return x, y, w, h


def build_mask(shape: Sequence[int], rects: Iterable[Rect], dilate: int = 3) -> np.ndarray:
    """Return a uint8 mask (255 = inpaint) covering every rectangle."""
    mask = np.zeros(shape[:2], np.uint8)
    height, width = shape[:2]
    for rect in rects:
        x, y, w, h = clamp_rect(rect, width, height)
        mask[y:y + h, x:x + w] = 255
    if dilate and dilate > 1:
        kernel = np.ones((dilate, dilate), np.uint8)
        mask = cv2.dilate(mask, kernel, iterations=1)
    return mask


def inpaint_opencv(img: np.ndarray, mask: np.ndarray, engine: str = "telea",
                   radius: int = 5) -> np.ndarray:
    flag = cv2.INPAINT_NS if engine == "ns" else cv2.INPAINT_TELEA
    return cv2.inpaint(img, mask, max(1, radius), flag)


def auto_detect(img: np.ndarray, min_contrast: int = 28, min_area: int = 120,
                x_from: float = 0.30, y_from: float = 0.50,
                max_height_ratio: float = 0.35) -> list[Rect]:
    """Heuristically find text-watermark lines in the lower right area.

    Watermark text is thin and brighter than its immediate surroundings, so a
    morphological *top-hat* isolates it far better than a plain brightness
    threshold (which happily eats bright backgrounds and pale objects).
    Characters are then joined horizontally into a line and filtered by shape.

    It is a *hint*: check ``--preview`` or the GUI before trusting it.
    """
    height, width = img.shape[:2]
    value = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[:, :, 2]

    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (11, 11))
    tophat = cv2.morphologyEx(value, cv2.MORPH_TOPHAT, kernel)
    binary = (tophat > min_contrast).astype(np.uint8) * 255

    roi = np.zeros_like(binary)
    roi[int(height * y_from):, int(width * x_from):] = 255
    binary = cv2.bitwise_and(binary, roi)

    # join characters into a text line
    join = cv2.getStructuringElement(cv2.MORPH_RECT, (31, 3))
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, join)

    count, _, stats, _ = cv2.connectedComponentsWithStats(binary, 8)
    rects: list[Rect] = []
    for i in range(1, count):
        x, y, w, h, area = (int(v) for v in stats[i])
        if area < min_area or w < 40 or h < 8:
            continue
        if h > height * max_height_ratio:       # too tall to be a text line
            continue
        if w / max(h, 1) < 1.5:                 # not a line of text
            continue
        sub = binary[y:y + h, x:x + w] > 0
        rows_with_ink = (sub.sum(axis=1) > 0).mean()
        if rows_with_ink < 0.30:                # 只有边框（纯色块），不是文字
            continue
        pad = 4
        rects.append((max(0, x - pad), max(0, y - pad),
                      min(width - x, w + 2 * pad), min(height - y, h + 2 * pad)))
    return rects


def remove(img: np.ndarray, rects: Iterable[Rect], engine: str = "telea",
           radius: int = 5, dilate: int = 3) -> np.ndarray:
    """Inpaint every rect.  Falls back to OpenCV if LaMa is unavailable."""
    rects = list(rects)
    mask = build_mask(img.shape, rects, dilate)
    if engine == "lama":
        try:
            from .lama import inpaint_lama
            return inpaint_lama(img, mask)
        except Exception as exc:  # missing model / onnxruntime / bad shapes
            print(f"[warn] LaMa unavailable ({exc}); falling back to OpenCV")
            engine = "telea"
    return inpaint_opencv(img, mask, engine, radius)


def side_by_side(before: np.ndarray, after: np.ndarray, gap: int = 12) -> np.ndarray:
    """Horizontal before/after strip for previews."""
    h = max(before.shape[0], after.shape[0])
    canvas = np.full((h, before.shape[1] + after.shape[1] + gap, 3), 255, np.uint8)
    canvas[:before.shape[0], :before.shape[1]] = before
    canvas[:after.shape[0], before.shape[1] + gap:] = after
    return canvas
