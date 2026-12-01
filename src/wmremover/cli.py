# -*- coding: utf-8 -*-
"""Command line interface: ``wm-remove``."""
from __future__ import annotations

import argparse
import glob
import os
import sys

import cv2
import numpy as np

from .core import ENGINES, auto_detect, parse_rects, remove, side_by_side

__version__ = "0.1.0"


def imread(path: str) -> np.ndarray:
    """Read an image, tolerating non-ASCII paths on Windows."""
    data = np.fromfile(path, dtype=np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if img is None:
        raise SystemExit(f"cannot read image: {path}")
    return img


def imwrite(path: str, img: np.ndarray) -> None:
    ext = os.path.splitext(path)[1] or ".png"
    ok, buf = cv2.imencode(ext, img)
    if not ok:
        raise SystemExit(f"cannot encode image: {path}")
    buf.tofile(path)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="wm-remove",
        description="擦掉图片上的文字水印：框选区域后用 OpenCV（或 LaMa）修补。",
    )
    p.add_argument("-i", "--input", help="输入图片")
    p.add_argument("-o", "--output", help="输出图片（默认 <输入>_clean.png）")
    p.add_argument("--rect", action="append", default=[], metavar="x,y,w,h",
                   help="水印矩形，可重复")
    p.add_argument("--auto", action="store_true", help="自动探测水印区域（启发式）")
    p.add_argument("--engine", default="telea", choices=list(ENGINES),
                   help="修补算法，默认 telea")
    p.add_argument("--radius", type=int, default=5, help="修补半径，默认 5")
    p.add_argument("--dilate", type=int, default=3, help="掩膜膨胀核大小，默认 3")
    p.add_argument("--batch", metavar="DIR", help="批量处理整个目录")
    p.add_argument("--pattern", default="*.{png,jpg,jpeg,webp,bmp}",
                   help="批量模式的文件通配符")
    p.add_argument("--preview", action="store_true", help="另存一张左右对比图")
    p.add_argument("--gui", action="store_true", help="打开图形界面")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def run_one(src: str, dst: str, rects, args) -> int:
    img = imread(src)
    rects = list(rects)
    if args.auto:
        rects += auto_detect(img)
    if not rects:
        print(f"[skip] {os.path.basename(src)}: 没有指定区域，也没探测到水印")
        return 1

    out = remove(img, rects, engine=args.engine, radius=args.radius, dilate=args.dilate)
    imwrite(dst, out)
    print(f"[ok] {os.path.basename(src)} -> {os.path.basename(dst)}（{len(rects)} 块）")

    if args.preview:
        stem, ext = os.path.splitext(dst)
        imwrite(f"{stem}_compare{ext or '.png'}", side_by_side(img, out))
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.gui:
        from .gui import run
        run()
        return 0

    if args.batch:
        if not os.path.isdir(args.batch):
            raise SystemExit(f"not a directory: {args.batch}")
        pattern = args.pattern.replace("{", "").replace("}", "").split(",")
        files: list[str] = []
        for pat in pattern:
            files += glob.glob(os.path.join(args.batch, pat.strip()))
        files = sorted(set(files))
        if not files:
            raise SystemExit(f"no images matched {args.pattern!r} in {args.batch}")
        failed = 0
        for src in files:
            stem, ext = os.path.splitext(os.path.basename(src))
            dst = os.path.join(args.batch, f"{stem}_clean{ext or '.png'}")
            failed += run_one(src, dst, parse_rects(args.rect), args)
        return 0 if failed == 0 else 1

    if not args.input:
        build_parser().print_help()
        return 2

    dst = args.output or f"{os.path.splitext(args.input)[0]}_clean.png"
    return run_one(args.input, dst, parse_rects(args.rect), args)


if __name__ == "__main__":
    sys.exit(main())
