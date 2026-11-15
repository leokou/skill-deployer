"""Skill Deployer 应用图标生成器（多分辨率 ICO）。

设计（方案 2 · 一拖三分发）：
    浅色瓦片 + 左侧蓝色主节点（中央 Skill 库）
    + 总线分支到右侧三个目标节点（多个 Agent / 项目 skills 目录）。
    语义 = 一键把库里的 skill 分发到多个目标；蓝色取界面 CTA `--cta: #0066CC`。

用法：
    python make_icon.py

产物：
    icon.ico   16/20/24/32/40/48/64/96/128/256 十帧（逐尺寸独立渲染）
    ico.png    256×256 预览
"""
from __future__ import annotations

import io
import struct
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
OUT_ICO = ROOT / "icon.ico"
OUT_PNG = ROOT / "ico.png"

SIZES = [16, 20, 24, 32, 40, 48, 64, 96, 128, 256]

BLUE_HI = (110, 188, 255)
BLUE_MID = (10, 122, 230)
BLUE_LO = (0, 78, 175)
TILE_HI = (255, 255, 255)
TILE_LO = (219, 230, 243)


def _vgrad(n: int, top, bottom) -> Image.Image:
    g = Image.new("RGBA", (n, n))
    d = ImageDraw.Draw(g)
    for y in range(n):
        t = y / max(1, n - 1)
        d.line([(0, y), (n, y)], fill=tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3)) + (255,))
    return g


def _paint(mask: Image.Image, top, bottom) -> Image.Image:
    out = Image.new("RGBA", mask.size, (0, 0, 0, 0))
    out.paste(_vgrad(mask.size[0], top, bottom), (0, 0), mask)
    return out


def _tile(n: int, detail: str, radius: float = 0.058) -> Image.Image:
    pad = max(1, round(n * 0.03))
    box = (pad, pad, n - pad, n - pad)
    img = _vgrad(n, TILE_HI, TILE_LO)

    # 极淡的蓝色氛围光，避免浅底发灰
    glow = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse(
        [n * 0.14, n * 0.02, n * 0.86, n * 0.80], fill=BLUE_MID + (16 if detail == "full" else 10,)
    )
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(n / 8)))

    mask = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mask).rounded_rectangle(box, radius=int(n * radius), fill=255)
    out = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)

    bd = ImageDraw.Draw(out)
    bd.rounded_rectangle(
        box,
        radius=int(n * radius),
        outline=(20, 32, 48, 42 if detail in ("full", "medium") else 30),
        width=max(1, n // 320),
    )
    return out


def _mark(n: int, detail: str) -> Image.Image:
    m = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(m)

    if detail == "tiny":
        # 16/20px：只保留「一大三小」的位置关系，连线会糊掉故省略
        d.rounded_rectangle([0.10 * n, 0.34 * n, 0.42 * n, 0.66 * n], radius=0.06 * n, fill=255)
        for cy in (0.16, 0.50, 0.84):
            d.rounded_rectangle([0.64 * n, (cy - 0.13) * n, 0.90 * n, (cy + 0.13) * n],
                                radius=0.05 * n, fill=255)
        return _paint(m, BLUE_MID, BLUE_LO)

    if detail == "small":
        # 24–40px：保留短连接线，去掉总线竖干
        w = int(0.055 * n)
        d.rounded_rectangle([0.10 * n, 0.35 * n, 0.40 * n, 0.65 * n], radius=0.06 * n, fill=255)
        d.line([(0.40 * n, 0.50 * n), (0.515 * n, 0.50 * n)], fill=255, width=w)
        d.line([(0.515 * n, 0.16 * n), (0.515 * n, 0.84 * n)], fill=255, width=w)
        for cy in (0.16, 0.50, 0.84):
            d.line([(0.515 * n, cy * n), (0.63 * n, cy * n)], fill=255, width=w)
            d.rounded_rectangle([0.63 * n, (cy - 0.115) * n, 0.90 * n, (cy + 0.115) * n],
                                radius=0.045 * n, fill=255)
        return _paint(m, BLUE_MID, BLUE_LO)

    # full / medium：完整总线
    bus_x = 0.50
    nodes_x, nodes_w = 0.645, 0.215
    w = int((0.048 if detail == "full" else 0.056) * n)
    cy = (0.17, 0.50, 0.83)
    d.rounded_rectangle([0.09 * n, 0.37 * n, 0.35 * n, 0.63 * n], radius=0.06 * n, fill=255)
    d.line([(0.35 * n, 0.50 * n), (bus_x * n, 0.50 * n)], fill=255, width=w)
    d.line([(bus_x * n, cy[0] * n), (bus_x * n, cy[2] * n)], fill=255, width=w)
    for y in cy:
        d.line([(bus_x * n, y * n), (nodes_x * n, y * n)], fill=255, width=w)
        d.rounded_rectangle(
            [nodes_x * n, (y - 0.10) * n, (nodes_x + nodes_w) * n, (y + 0.10) * n],
            radius=0.045 * n,
            fill=255,
        )
    return _paint(m, BLUE_MID, BLUE_LO)


def _compose(n: int, detail: str) -> Image.Image:
    img = _tile(n, detail)
    mark = _mark(n, detail)
    if detail in ("full", "medium"):
        img = Image.alpha_composite(img, mark.filter(ImageFilter.GaussianBlur(n / 40)))
    return Image.alpha_composite(img, mark)


_SS = {"tiny": 32, "small": 20, "medium": 12, "full": 8}


def render(size: int) -> Image.Image:
    if size <= 20:
        detail = "tiny"
    elif size <= 40:
        detail = "small"
    elif size <= 64:
        detail = "medium"
    else:
        detail = "full"
    hi = size * _SS[detail]
    return _compose(hi, detail).resize((size, size), Image.LANCZOS)


def write_ico(path: Path, frames: list[Image.Image]) -> None:
    """手写 ICO 容器（PNG 帧），保留逐尺寸渲染结果。"""
    blobs = []
    for f in frames:
        buf = io.BytesIO()
        f.save(buf, format="PNG", optimize=True)
        blobs.append(buf.getvalue())

    header = struct.pack("<HHH", 0, 1, len(frames))
    offset = len(header) + 16 * len(frames)
    entries, data = b"", b""
    for f, blob in zip(frames, blobs):
        w = 0 if f.size[0] >= 256 else f.size[0]
        h = 0 if f.size[1] >= 256 else f.size[1]
        entries += struct.pack("<BBBBHHII", w, h, 0, 0, 1, 32, len(blob), offset)
        data += blob
        offset += len(blob)
    path.write_bytes(header + entries + data)


def main() -> None:
    frames = [render(s) for s in SIZES]
    write_ico(OUT_ICO, frames)
    render(256).save(OUT_PNG)
    print("saved:", OUT_ICO, SIZES)
    print("saved:", OUT_PNG)


if __name__ == "__main__":
    main()
