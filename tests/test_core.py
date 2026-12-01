# -*- coding: utf-8 -*-
"""Run with:  python -m unittest discover -s tests  (PYTHONPATH=src)"""
import os
import sys
import unittest

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from wmremover.core import (auto_detect, build_mask, parse_rect,  # noqa: E402
                            parse_rects, remove, side_by_side)


def canvas(h=200, w=300):
    return np.full((h, w, 3), 30, np.uint8)


class TestRects(unittest.TestCase):
    def test_parse_ok(self):
        self.assertEqual(parse_rect("10,20,30,40"), (10, 20, 30, 40))
        self.assertEqual(parse_rect(" 1, 2 ,3,4 "), (1, 2, 3, 4))

    def test_parse_bad(self):
        with self.assertRaises(ValueError):
            parse_rect("1,2,3")
        with self.assertRaises(ValueError):
            parse_rect("1,2,0,4")

    def test_parse_list(self):
        self.assertEqual(parse_rects(["0,0,5,5", "1,1,2,2"]), [(0, 0, 5, 5), (1, 1, 2, 2)])
        self.assertEqual(parse_rects(None), [])


class TestMask(unittest.TestCase):
    def test_covers_rect(self):
        mask = build_mask((100, 100, 3), [(10, 10, 20, 20)], dilate=0)
        self.assertEqual(mask[10:30, 10:30].min(), 255)
        self.assertEqual(mask[0:9, :].max(), 0)
        self.assertEqual(int((mask > 0).sum()), 400)

    def test_clamped(self):
        mask = build_mask((50, 50, 3), [(40, 40, 100, 100)], dilate=0)
        self.assertEqual(mask[40:50, 40:50].min(), 255)


class TestRemove(unittest.TestCase):
    def test_no_rects_is_identity(self):
        img = canvas()
        out = remove(img, [])
        self.assertTrue(np.array_equal(img, out))

    def test_patch_changes_only_region(self):
        img = canvas()
        img[80:100, 120:200] = 255                     # fake watermark
        out = remove(img, [(115, 75, 90, 30)])
        self.assertFalse(np.array_equal(img, out))
        self.assertTrue(np.array_equal(img[:50, :50], out[:50, :50]))


class TestAutoDetect(unittest.TestCase):
    def test_finds_text_line(self):
        img = canvas(400, 500)
        cv2.putText(img, "example.com", (250, 360), cv2.FONT_HERSHEY_SIMPLEX,
                    1.1, (255, 255, 255), 2, cv2.LINE_AA)
        rects = auto_detect(img)
        self.assertTrue(rects)
        x, y, w, h = rects[0]
        self.assertLess(x, 260)
        self.assertGreater(x + w, 380)
        self.assertTrue(300 < y < 380)

    def test_ignores_dark_canvas(self):
        self.assertEqual(auto_detect(canvas(400, 500)), [])

    def test_ignores_bright_flat_block(self):
        img = canvas(400, 500)
        img[300:380, 300:460] = 255          # 大块纯白，不该被当成水印
        self.assertEqual(auto_detect(img), [])


class TestPreview(unittest.TestCase):
    def test_shape(self):
        a = canvas(50, 80)
        b = canvas(50, 80)
        strip = side_by_side(a, b, gap=10)
        self.assertEqual(strip.shape[1], 80 * 2 + 10)
        self.assertEqual(strip.shape[0], 50)


if __name__ == "__main__":
    unittest.main()
