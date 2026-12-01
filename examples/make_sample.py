# -*- coding: utf-8 -*-
"""生成一张带水印的示例图，用来试工具：python examples/make_sample.py"""
import os

import cv2
import numpy as np

out = os.path.join(os.path.dirname(__file__), "sample.jpg")
height, width = 600, 900

# 渐变底色 + 一些“纹理”，比纯色更能看出修补痕迹
x = np.linspace(0, 1, width)[None, :, None]
y = np.linspace(0, 1, height)[:, None, None]
img = (np.array([120, 90, 60]) * x + np.array([40, 90, 130]) * y + 40).astype(np.uint8)
img = np.repeat(img, 3, axis=2) if img.shape[2] == 1 else img
noise = np.random.default_rng(0).integers(-12, 12, img.shape, dtype=np.int16)
img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)

cv2.circle(img, (250, 230), 110, (200, 200, 210), -1)
cv2.rectangle(img, (560, 380), (800, 520), (90, 160, 90), -1)

# 右下角的“水印”
cv2.putText(img, "example.com", (520, 560), cv2.FONT_HERSHEY_SIMPLEX, 1.4,
            (255, 255, 255), 2, cv2.LINE_AA)
cv2.putText(img, "@demo", (700, 590), cv2.FONT_HERSHEY_SIMPLEX, 0.9,
            (255, 255, 255), 2, cv2.LINE_AA)

cv2.imwrite(out, img)
print(f"wrote {out} ({width}x{height})")
