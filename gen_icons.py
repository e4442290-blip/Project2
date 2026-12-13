#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智慧會計與企業財務分析儀表板 - PWA 圖示產生器
純 Python 標準函式庫實作（zlib + struct），不需要安裝 Pillow 或任何第三方套件。

用法：
    python3 gen_icons.py

會在本檔案旁的 icons/ 資料夾輸出：
    icon-72/96/128/144/152/192/384/512.png      一般圖示（圓角、透明邊角）
    maskable-192.png / maskable-512.png         Android 自適應圖示（滿版 + 安全區）
    apple-touch-icon.png (180x180)              iOS 主畫面圖示（不透明）
    favicon-32.png                              瀏覽器分頁圖示
圖案：翡翠綠底 + 珍珠奶茶杯，杯身內是三根上升的長條圖（飲料店 × 財務分析）。
"""
import math
import os
import struct
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "icons")

BG_TOP = (16, 185, 129)      # emerald-500
BG_BOT = (6, 78, 59)         # emerald-900
GLASS = (240, 253, 244)
GLASS_EDGE = (167, 243, 208)
TEA_TOP = (222, 168, 100)
TEA_BOT = (150, 92, 42)
PEARL = (38, 26, 22)
BAR = (255, 255, 255)
LID = (255, 255, 255)
LID_EDGE = (203, 213, 225)
STRAW = (251, 191, 36)
STRAW_DEEP = (217, 119, 6)

CY_C = -0.075  # 內容垂直中心（用來把整體構圖置中）


def lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def clamp01(x):
    return 0.0 if x < 0 else (1.0 if x > 1 else x)


def sd_segment(x, y, ax, ay, bx, by):
    pax, pay = x - ax, y - ay
    bax, bay = bx - ax, by - ay
    h = clamp01((pax * bax + pay * bay) / (bax * bax + bay * bay))
    return math.hypot(pax - bax * h, pay - bay * h)


def sd_round_box(x, y, cx, cy, hx, hy, r):
    qx = abs(x - cx) - (hx - r)
    qy = abs(y - cy) - (hy - r)
    return math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - r


# 杯身：上寬下窄的梯形
CUP_TOP, CUP_BOT = -0.18, 0.62
HW_TOP, HW_BOT = 0.34, 0.24
TEA_LINE = 0.02  # 茶湯液面
PEARLS = [(-0.15, 0.55), (-0.05, 0.57), (0.06, 0.56), (0.16, 0.54), (-0.10, 0.48), (0.01, 0.49), (0.11, 0.47)]
BARS = [(-0.15, 0.13), (0.0, 0.25), (0.15, 0.38)]  # (x 中心, 高度)；底線 y=0.44


def cup_half_width(y):
    return HW_TOP + (HW_BOT - HW_TOP) * clamp01((y - CUP_TOP) / (CUP_BOT - CUP_TOP))


def shade(u, v, rounded, scale):
    if rounded:
        rad = 0.44
        qx = abs(u) - (1 - rad)
        qy = abs(v) - (1 - rad)
        if qx > 0 and qy > 0 and math.hypot(qx, qy) > rad:
            return (0, 0, 0, 0.0)

    # 背景：直向漸層 + 柔光
    t = clamp01((v + 1) / 2)
    col = lerp(BG_TOP, BG_BOT, t)
    glow = clamp01(1 - math.hypot(u, v + 0.3) / 1.0) ** 2
    col = lerp(col, (167, 243, 208), glow * 0.30)

    x = u / scale
    y = v / scale + CY_C

    # 杯底陰影
    if abs(x) < 0.30 and 0.60 < y < 0.70:
        col = lerp(col, (0, 0, 0), 0.22 * (1 - abs(x) / 0.30) * (1 - (y - 0.60) / 0.10))

    # 吸管（先畫，杯蓋會蓋住下端）
    ds = sd_segment(x, y, 0.07, -0.14, 0.21, -0.74) - 0.034
    if ds <= 0:
        col = lerp(STRAW, STRAW_DEEP, clamp01((x - 0.05) / 0.2) * 0.7)

    # 杯身
    if CUP_TOP <= y <= CUP_BOT and abs(x) <= cup_half_width(y):
        edge = cup_half_width(y) - abs(x)
        col = GLASS_EDGE if (edge < 0.016 or y > CUP_BOT - 0.016) else GLASS
        # 茶湯
        if y >= TEA_LINE and edge >= 0.016 and y <= CUP_BOT - 0.016:
            col = lerp(TEA_TOP, TEA_BOT, clamp01((y - TEA_LINE) / (CUP_BOT - TEA_LINE)))
            # 長條圖
            for bx, bh in BARS:
                if abs(x - bx) <= 0.04 and 0.44 - bh <= y <= 0.44:
                    col = lerp(BAR, (209, 250, 229), clamp01((y - (0.44 - bh)) / bh))
            # 底線
            if 0.44 <= y <= 0.455 and abs(x) <= 0.22:
                col = (255, 255, 255)
            # 珍珠
            for px, py in PEARLS:
                if math.hypot(x - px, y - py) <= 0.043:
                    col = PEARL
                    if math.hypot(x - px + 0.014, y - py + 0.014) < 0.012:
                        col = (120, 100, 90)  # 小高光
        # 玻璃高光
        if edge > 0.03 and abs(x + cup_half_width(y) - 0.07) < 0.018 and CUP_TOP + 0.05 < y < TEA_LINE + 0.1:
            col = lerp(col, (255, 255, 255), 0.55)

    # 杯蓋
    dl = sd_round_box(x, y, 0.0, -0.215, 0.385, 0.045, 0.04)
    if dl <= 0:
        col = LID_EDGE if dl > -0.012 else LID
    # 杯蓋上方小圓頂
    if y < -0.255 and y > -0.30 and abs(x) < 0.22 and (x * x) / (0.22 * 0.22) + ((y + 0.255) ** 2) / (0.045 ** 2) <= 1:
        col = LID

    return (col[0], col[1], col[2], 1.0)


def render(size, rounded=True, scale=1.0, ss=2):
    rows = []
    n = ss * ss
    for py in range(size):
        row = bytearray([0])
        for px in range(size):
            ar = ag = ab = aa = 0.0
            for sy in range(ss):
                for sx in range(ss):
                    u = ((px + (sx + 0.5) / ss) / size) * 2 - 1
                    v = ((py + (sy + 0.5) / ss) / size) * 2 - 1
                    r, g, b, a = shade(u, v, rounded, scale)
                    ar += r * a
                    ag += g * a
                    ab += b * a
                    aa += a
            if aa > 0:
                row += bytes((int(ar / aa), int(ag / aa), int(ab / aa), int(255 * aa / n)))
            else:
                row += bytes((0, 0, 0, 0))
        rows.append(bytes(row))
    return b"".join(rows)


def write_png(path, size, raw):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    print(f"  ✓ {os.path.relpath(path, HERE)} ({size}x{size}, {max(1, len(png) // 1024)} KB)")


def main():
    os.makedirs(OUT, exist_ok=True)
    print("產生 PWA 圖示 ...")
    for s in (72, 96, 128, 144, 152, 192, 384, 512):
        write_png(os.path.join(OUT, f"icon-{s}.png"), s, render(s, rounded=True, scale=1.18, ss=3 if s < 200 else 2))
    # maskable：整張滿版、內容限制在中央 80% 安全圓內
    for s in (192, 512):
        write_png(os.path.join(OUT, f"maskable-{s}.png"), s, render(s, rounded=False, scale=0.95, ss=2))
    write_png(os.path.join(OUT, "apple-touch-icon.png"), 180, render(180, rounded=False, scale=1.1, ss=3))
    write_png(os.path.join(OUT, "favicon-32.png"), 32, render(32, rounded=True, scale=1.2, ss=4))
    print("完成！圖示已輸出到 icons/")


if __name__ == "__main__":
    main()
