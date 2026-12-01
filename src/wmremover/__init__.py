# -*- coding: utf-8 -*-
"""去掉图片上的文字水印。

    wm-remove -i photo.jpg --auto              # 自动探测后修补
    wm-remove -i photo.jpg --rect 900,620,260,60
    wm-remove --gui                            # 图形界面
    wm-remove --batch ./photos --auto
"""
from .cli import main
from .core import auto_detect, build_mask, parse_rect, remove, side_by_side

__version__ = "0.1.0"
__all__ = ["main", "auto_detect", "build_mask", "parse_rect", "remove",
           "side_by_side", "__version__"]
