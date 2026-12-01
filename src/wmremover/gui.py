# -*- coding: utf-8 -*-
"""Tkinter GUI: drag boxes over the watermark, press 去水印."""
from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox

import cv2
import numpy as np
from PIL import Image, ImageTk

from .core import ENGINES, auto_detect, remove

BG = "#232323"
ACCENT = "#2f6fb3"


class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("去水印工具 · 拖框选水印区域")
        self.root.geometry("1100x780")

        self.image: Image.Image | None = None
        self.history: list[Image.Image] = []
        self.rects: list[tuple[int, int, int, int]] = []
        self.scale = 1.0
        self.origin = (0, 0)
        self._drag_start = None
        self._tk_image = None

        bar = tk.Frame(root)
        bar.pack(side=tk.TOP, fill=tk.X, padx=8, pady=6)
        self.canvas = tk.Canvas(root, bg=BG, highlightthickness=0)
        self.canvas.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=8, pady=(0, 4))

        self.status = tk.StringVar(value="打开一张图片，然后在图上拖出方框")
        tk.Label(root, textvariable=self.status, anchor="w").pack(
            side=tk.BOTTOM, fill=tk.X, padx=10, pady=4)

        tk.Button(bar, text="打开图片", command=self.open_file).pack(side=tk.LEFT, padx=3)
        tk.Button(bar, text="自动找水印", command=self.auto_pick).pack(side=tk.LEFT, padx=3)
        tk.Button(bar, text="清除选区", command=self.clear_rects).pack(side=tk.LEFT, padx=3)
        tk.Button(bar, text="撤销", command=self.undo).pack(side=tk.LEFT, padx=3)

        tk.Label(bar, text="  引擎：").pack(side=tk.LEFT)
        self.engine = tk.StringVar(value="telea")
        tk.OptionMenu(bar, self.engine, *ENGINES).pack(side=tk.LEFT)

        tk.Button(bar, text="去水印", bg=ACCENT, fg="white",
                  command=self.apply).pack(side=tk.LEFT, padx=12)
        tk.Button(bar, text="另存为", command=self.save).pack(side=tk.LEFT)

        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<Release-1>", self.on_release)
        self.canvas.bind("<Configure>", lambda _e: self.redraw())

        root.bind("<Control-o>", lambda _e: self.open_file())
        root.bind("<Control-s>", lambda _e: self.save())
        root.bind("<Control-z>", lambda _e: self.undo())

    # ---------------------------------------------------------------- drawing
    def redraw(self) -> None:
        self.canvas.delete("all")
        if self.image is None:
            return
        cw = max(self.canvas.winfo_width(), 200)
        ch = max(self.canvas.winfo_height(), 200)
        self.scale = min(cw / self.image.width, ch / self.image.height, 1.0)
        w = int(self.image.width * self.scale)
        h = int(self.image.height * self.scale)
        self._tk_image = ImageTk.PhotoImage(self.image.resize((w, h), Image.LANCZOS))
        self.canvas.create_image(cw // 2, ch // 2, image=self._tk_image, anchor="center")
        self.origin = ((cw - w) // 2, (ch - h) // 2)

        for x, y, rw, rh in self.rects:
            ox, oy = self.origin
            s = self.scale
            self.canvas.create_rectangle(ox + x * s, oy + y * s,
                                         ox + (x + rw) * s, oy + (y + rh) * s,
                                         outline="#ffcc00", width=2)

    def to_image_coords(self, event) -> tuple[float, float]:
        ox, oy = self.origin
        return (event.x - ox) / self.scale, (event.y - oy) / self.scale

    # ---------------------------------------------------------------- actions
    def open_file(self) -> None:
        path = filedialog.askopenfilename(
            filetypes=[("图片", "*.png *.jpg *.jpeg *.webp *.bmp"), ("全部", "*.*")])
        if not path:
            return
        self.image = Image.open(path).convert("RGB")
        self.history.clear()
        self.rects.clear()
        self.status.set(f"{path}（{self.image.width}×{self.image.height}）")
        self.redraw()

    def auto_pick(self) -> None:
        if self.image is None:
            return
        bgr = cv2.cvtColor(np.array(self.image), cv2.COLOR_RGB2BGR)
        found = auto_detect(bgr)
        self.rects += found
        self.status.set(f"自动找到 {len(found)} 块候选区域，确认无误后点“去水印”")
        self.redraw()

    def clear_rects(self) -> None:
        self.rects.clear()
        self.redraw()

    def undo(self) -> None:
        if self.history:
            self.image = self.history.pop()
            self.rects.clear()
            self.redraw()

    def apply(self) -> None:
        if self.image is None:
            return
        if not self.rects:
            messagebox.showinfo("提示", "请先在图片上框选水印区域")
            return
        self.history.append(self.image.copy())
        bgr = cv2.cvtColor(np.array(self.image), cv2.COLOR_RGB2BGR)
        out = remove(bgr, self.rects, engine=self.engine.get())
        self.image = Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB))
        self.rects.clear()
        self.status.set("已修补，可以继续框选或另存为")
        self.redraw()

    def save(self) -> None:
        if self.image is None:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg")])
        if path:
            self.image.save(path)
            self.status.set(f"已保存 {path}")

    # ---------------------------------------------------------------- mouse
    def on_press(self, event) -> None:
        if self.image is not None:
            self._drag_start = self.to_image_coords(event)

    def on_release(self, event) -> None:
        if not self._drag_start:
            return
        x0, y0 = self._drag_start
        x1, y1 = self.to_image_coords(event)
        self._drag_start = None
        x, y = int(min(x0, x1)), int(min(y0, y1))
        w, h = int(abs(x1 - x0)), int(abs(y1 - y0))
        if w > 4 and h > 4:
            self.rects.append((x, y, w, h))
            self.status.set(f"已选 {len(self.rects)} 块区域")
            self.redraw()


def run() -> None:
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    run()
