# 去水印工具 · watermark-remover

用 OpenCV 的修补算法（Telea / Navier-Stokes）擦掉图片上的文字水印，可选接 LaMa 修复模型。
既能命令行批量跑，也有一个拖框就能用的图形界面。

- **命令行**：`wm-remove -i in.png --auto`
- **图形界面**：`wm-remove --gui`，在图上拖框选中水印，点“去水印”
- **批量**：`wm-remove --batch ./photos --auto --preview`

> ⚠️ 仅用于处理你自己拥有版权的图片，或已获授权的素材。去掉他人作品上的署名/水印并二次发布，通常侵犯著作权。

---

## 安装

### 用 uv（推荐，快）

```bash
git clone https://github.com/your-name/watermark-remover.git
cd watermark-remover
uv venv
uv pip install -e ".[dev]"
```

### 用 pip

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux
pip install -e ".[dev]"
```

### 直接用（不安装）

```bash
PYTHONPATH=src python -m wmremover --gui
```

依赖：`numpy`、`opencv-python-headless`、`pillow`。
图形界面用的是 Python 自带的 `tkinter`；Linux 上如果缺，装 `sudo apt install python3-tk`。

---

## 用法

### 命令行

```bash
# 1. 手动给框（最稳）：x,y,w,h，可重复
wm-remove -i photo.jpg -o clean.png --rect 900,620,260,60 --rect 40,40,180,40

# 2. 自动探测（适合右下角半透明白字）
wm-remove -i photo.jpg --auto

# 3. 自动 + 手动兜底，并输出左右对比图 clean_compare.png
wm-remove -i photo.jpg --auto --rect 12,700,300,50 --preview

# 4. 整个文件夹
wm-remove --batch ./photos --pattern "*.png,*.jpg" --auto

# 5. 换个算法
wm-remove -i photo.jpg --rect 0,0,100,30 --engine ns --radius 7
```

参数一览：

| 参数 | 说明 |
| --- | --- |
| `-i, --input` | 输入图片 |
| `-o, --output` | 输出路径，默认 `<输入>_clean.png` |
| `--rect x,y,w,h` | 水印矩形，可重复 |
| `--auto` | 自动探测候选区域 |
| `--engine` | `telea`（默认）/ `ns` / `lama` |
| `--radius` | 修补半径，默认 5 |
| `--dilate` | 掩膜膨胀核，默认 3 |
| `--batch DIR` | 批量处理目录 |
| `--preview` | 额外保存左右对比图 |
| `--gui` | 打开图形界面 |

### 图形界面

```bash
wm-remove --gui
```

1. “打开图片”
2. 在图上按住左键拖出方框，框住水印（可以框多次）
3. 点“去水印”，不满意按 `Ctrl+Z` 撤销
4. “另存为”

`Ctrl+O` 打开、`Ctrl+S` 保存、`Ctrl+Z` 撤销。
“自动找水印”只是给个初始建议，**一定要肉眼看一眼框对不对**。

---

## 自动探测靠不靠谱？

`--auto` 用的是形态学**顶帽（top-hat）**：先用 11×11 的结构元素把大块背景减掉，
只留下“比周围亮一圈的细笔画”，再把字横向连成行，最后按长宽比和行内墨迹密度筛一遍。
相比“直接找接近白色的像素”，它不容易把浅色背景、纯色色块当成水印。

仍然会出问题的地方：

- 深色水印、彩色水印、描边很粗的水印，顶帽响应弱，会漏；
- Logo、图标类水印不是“文字行”，基本只能手动框；
- 文字压在高对比纹理（树叶、栅栏）上时可能被切碎。

所以推荐流程是 `--auto` 之后先看 `--preview` 的对比图，不对就补 `--rect`。

---

## 可选的 LaMa 模型

OpenCV 的修补适合“细笔画、背景简单”的水印；背景复杂（草地、人脸、纹理）时
会糊成一片，这时可以用 LaMa。

```bash
pip install -e ".[lama]"          # 装上 onnxruntime
# 把 LaMa 的 ONNX 导出放到 models/lama.onnx，或设置环境变量
set WM_LAMA_MODEL=D:\models\lama.onnx     # Windows
```

然后 `--engine lama`。模型缺失或推理失败时会自动回退到 `telea`，不会中断流程。

---

## 当库用

```python
import cv2
from wmremover import remove, auto_detect

img = cv2.imread("photo.jpg")
rects = auto_detect(img) + [(900, 620, 260, 60)]
out = remove(img, rects, engine="telea", radius=5, dilate=3)
cv2.imwrite("clean.png", out)
```

---

## 开发

```bash
pytest                    # 或 python -m unittest discover -s tests
python -m build           # 打 wheel / sdist 到 dist/
```

代码结构：

```
src/wmremover/
├── core.py     # 掩膜、修补、自动探测
├── lama.py     # 可选 ONNX 后端
├── cli.py      # 命令行入口
├── gui.py      # tkinter 界面
└── __main__.py # python -m wmremover
```

---

## 发布到 GitHub

```bash
cd watermark-remover
git init
git add .
git commit -m "feat: watermark remover with CLI and GUI"
git branch -M main
git remote add origin git@github.com:your-name/watermark-remover.git
git push -u origin main
```

发布 PyPI（可选）：

```bash
python -m build
twine upload dist/*
```

---

## License

MIT，见 [LICENSE](LICENSE)。
