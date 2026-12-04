#!/usr/bin/env python3
"""Render the news-image-20261204 v1 entry: 'The World in One Picture'.

Pure standard library. Draws a newspaper front page for Friday 4 December 2026
(38 verified stories, 9 regions, 6 continents) into a 1024x1024 RGB buffer and
writes entry.png. No PIL, no network, no randomness: the output is fully
deterministic.
"""
import math
import os
import struct
import sys
import zlib

W, H = 1024, 1024

PAPER = (246, 241, 231)
INK = (20, 20, 20)
RED = (178, 34, 22)
RED_DK = (140, 22, 14)
BLUE = (29, 78, 137)
SKY = (135, 190, 220)
GRAY = (107, 107, 107)
LGRAY = (201, 194, 180)
CARD = (255, 255, 255)
GREEN = (46, 125, 50)
GOLD = (176, 141, 40)
BROWN = (122, 84, 52)
SAND = (214, 190, 150)


# ---------------------------------------------------------------- PNG output
def save_png(path, buf, w, h):
    """Encode an RGB bytearray as a PNG (filter 0, zlib level 9)."""
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw += buf[y * w * 3:(y + 1) * w * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)
        r, g, b = bg
        for i in range(0, w * h * 3, 3):
            self.buf[i] = r
            self.buf[i + 1] = g
            self.buf[i + 2] = b

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = c

    def fill(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.buf[i], self.buf[i + 1], self.buf[i + 2] = c

    def rect(self, x, y, w, h, c, t=1):
        self.fill(x, y, w, t, c)
        self.fill(x, y + h - t, w, t, c)
        self.fill(x, y, t, h, c)
        self.fill(x + w - t, y, t, h, c)

    def hline(self, x, y, w, c, t=1):
        self.fill(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.fill(x0, y0, t, t, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=True):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill:
                    if d <= r * r:
                        self.px(xx, yy, c)
                else:
                    if r * r - 2 * r <= d <= r * r:
                        self.px(xx, yy, c)

    def poly(self, pts, c):
        """Fill any simple polygon (scanline)."""
        ymin = min(y for _, y in pts)
        ymax = max(y for _, y in pts)
        n = len(pts)
        for yy in range(ymin, ymax + 1):
            xs = []
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                if ay == by:
                    continue
                if min(ay, by) <= yy < max(ay, by) or (yy == ymax and yy == max(ay, by)):
                    xs.append(ax + (yy - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa, xb = int(xs[k]), int(xs[k + 1])
                self.fill(xa, yy, xb - xa + 1, 1, c)

    def tri(self, pts, c):
        self.poly(pts, c)


# --------------------------------------------------------------------- font
# 5x7 bitmap font, one row per string, '1' = ink. Sentence case supported.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10000", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "11110", "10001", "10001", "11110", "10000", "10000"),
    "q": ("00000", "01111", "10001", "10001", "01111", "00001", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11110", "01000", "01000", "01000", "00100"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "~": ("00000", "00000", "01001", "10110", "00000", "00000", "00000"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    "\u2013": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "\u2014": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "\u2019": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "\u2022": ("00000", "00000", "01100", "01100", "00000", "00000", "00000"),
    "\u00b0": ("00100", "01010", "00100", "00000", "00000", "00000", "00000"),
}
BLANK = ("00000",) * 7


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, scale, color, align="l", bold=False):
    """Draw text; y is the top. Returns the width drawn."""
    w = text_w(s, scale)
    if align == "c":
        x -= w // 2
    elif align == "r":
        x -= w
    cx = x
    for ch in s:
        g = FONT.get(ch, BLANK)
        for r in range(7):
            row = g[r]
            for c in range(5):
                if row[c] == "1":
                    cv.fill(cx + c * scale, y + r * scale, scale, scale, color)
                    if bold and scale >= 2:
                        cv.fill(cx + c * scale + scale, y + r * scale, 1, scale, color)
        cx += 6 * scale
    return w


def wrap_text(s, max_w, scale):
    """Greedy word wrap to a pixel width; returns a list of lines."""
    words = s.split(" ")
    lines, cur = [], ""
    for wd in words:
        trial = wd if not cur else cur + " " + wd
        if text_w(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------- scenes
def scene_flood(cv, x, y, w, h):
    """Gaza floods: grey rain sky, drowned tents, rising water."""
    cv.fill(x, y, w, h, (96, 116, 130))
    for i in range(0, w, 14):
        cv.line(x + i, y + 4, x + i - 6, y + 26, SKY, 2)
    cv.fill(x, y + h - 34, w, 34, (38, 92, 130))
    for i in range(0, w, 26):
        cv.line(x + i, y + h - 30, x + i + 13, y + h - 24, (120, 180, 210), 2)
        cv.line(x + i + 4, y + h - 16, x + i + 17, y + h - 10, (120, 180, 210), 2)
    for tx in (x + 18, x + w // 2 - 10, x + w - 52):
        cv.tri([(tx, y + h - 34), (tx + 16, y + h - 62), (tx + 32, y + h - 34)],
               (196, 164, 120))
        cv.fill(tx + 4, y + h - 34, 24, 4, (120, 90, 60))
    cv.line(x + w - 70, y + 12, x + w - 70, y + 40, INK, 2)
    cv.circle(x + w - 70, y + 10, 4, INK)


def scene_money(cv, x, y, w, h):
    """Billionaires: ascending bars, gold coins, $20tn."""
    cv.fill(x, y, w, h, (24, 32, 44))
    bars = [(0.12, 0.38), (0.34, 0.55), (0.56, 0.72), (0.78, 0.9)]
    for fx, fh in bars:
        bx = x + int(w * fx)
        bw = int(w * 0.15)
        bh = int(h * fh)
        cv.fill(bx, y + h - 12 - bh, bw, bh, GOLD)
        cv.fill(bx, y + h - 12 - bh, bw, 3, (232, 200, 90))
    cv.fill(x, y + h - 12, w, 3, (200, 200, 200))
    for cx, cy in ((x + 26, y + 16), (x + w - 30, y + 22), (x + w // 2 + 8, y + 10)):
        cv.circle(cx, cy, 9, GOLD)
        cv.circle(cx, cy, 9, (232, 200, 90), fill=False)
        draw_text(cv, cx, cy - 4, "$", 1, (120, 90, 10), align="c")


def scene_climate(cv, x, y, w, h):
    """Canada climate: parliament dome, columns, red down arrow."""
    cv.fill(x, y, w, h, (214, 228, 232))
    cv.fill(x + 14, y + h - 46, w - 28, 8, (90, 90, 90))
    for i in range(5):
        cx = x + 26 + i * ((w - 52) // 4)
        cv.fill(cx, y + h - 46, 8, 34, (240, 240, 240))
        cv.fill(cx - 2, y + h - 50, 12, 4, (240, 240, 240))
    cv.fill(x + 14, y + h - 58, w - 28, 8, (200, 60, 50))
    cv.tri([(x + w // 2 - 26, y + h - 58), (x + w // 2, y + h - 84),
            (x + w // 2 + 26, y + h - 58)], (200, 60, 50))
    cv.circle(x + w // 2, y + h - 84, 5, RED_DK)
    ax = x + w - 34
    cv.line(ax, y + 8, ax, y + 52, RED, 4)
    cv.line(ax - 8, y + 40, ax, y + 56, RED, 4)
    cv.line(ax + 8, y + 40, ax, y + 56, RED, 4)


def icon(cv, x, y, kind):
    """30x30 pictogram for a small card. x, y = top-left."""
    if kind == "gavel":  # Duterte trial
        cv.fill(x + 4, y + 4, 14, 6, BROWN)
        cv.line(x + 16, y + 8, x + 26, y + 18, BROWN, 3)
        cv.fill(x + 4, y + 22, 22, 4, BROWN)
    elif kind == "elephant":  # Botswana elephants
        cv.circle(x + 14, y + 14, 9, GRAY)
        cv.circle(x + 22, y + 12, 5, GRAY)
        cv.line(x + 24, y + 14, x + 27, y + 22, GRAY, 2)
        cv.fill(x + 8, y + 21, 3, 7, GRAY)
        cv.fill(x + 16, y + 21, 3, 7, GRAY)
        cv.px(x + 24, y + 10, INK)
    elif kind == "barn":  # California ranch floods
        cv.fill(x + 5, y + 12, 20, 12, (150, 60, 40))
        cv.tri([(x + 3, y + 12), (x + 15, y + 3), (x + 27, y + 12)], (120, 45, 30))
        cv.fill(x, y + 24, 30, 6, (38, 92, 130))
        cv.line(x + 2, y + 26, x + 12, y + 26, (120, 180, 210), 1)
    elif kind == "cart":  # Woolworths fake discounts
        cv.line(x + 4, y + 6, x + 24, y + 6, INK, 2)
        cv.line(x + 6, y + 6, x + 10, y + 20, INK, 2)
        cv.line(x + 10, y + 20, x + 24, y + 20, INK, 2)
        cv.circle(x + 12, y + 25, 2, INK)
        cv.circle(x + 21, y + 25, 2, INK)
        cv.fill(x + 16, y + 9, 10, 7, RED)
        draw_text(cv, x + 21, y + 9, "%", 1, CARD, align="c")
    elif kind == "robot":  # China human-robot rules
        cv.line(x + 15, y + 2, x + 15, y + 7, INK, 2)
        cv.circle(x + 15, y + 2, 2, RED)
        cv.fill(x + 6, y + 7, 18, 14, (120, 130, 140))
        cv.fill(x + 10, y + 11, 4, 4, INK)
        cv.fill(x + 16, y + 11, 4, 4, INK)
        cv.fill(x + 10, y + 17, 10, 2, INK)
        cv.fill(x + 4, y + 22, 22, 6, (120, 130, 140))
    elif kind == "ship":  # India ports
        cv.fill(x + 5, y + 20, 20, 6, (40, 60, 90))
        cv.tri([(x + 3, y + 20), (x + 5, y + 20), (x + 7, y + 26)], (40, 60, 90))
        cv.tri([(x + 25, y + 20), (x + 27, y + 20), (x + 23, y + 26)], (40, 60, 90))
        cv.fill(x + 7, y + 10, 8, 9, RED)
        cv.fill(x + 16, y + 10, 8, 9, BLUE)
        cv.fill(x + 7, y + 4, 8, 5, GOLD)
        cv.fill(x, y + 27, 30, 2, (120, 180, 210))
    elif kind == "race":  # Abu Dhabi GP
        cv.fill(x + 3, y + 14, 24, 7, RED)
        cv.tri([(x + 8, y + 14), (x + 14, y + 8), (x + 20, y + 14)], RED)
        cv.circle(x + 9, y + 23, 4, INK)
        cv.circle(x + 21, y + 23, 4, INK)
        for i in range(3):
            for j in range(2):
                if (i + j) % 2 == 0:
                    cv.fill(x + 24 + i * 2, y + 2 + j * 2, 2, 2, INK)
    elif kind == "bike":  # NYC e-bikes
        cv.circle(x + 7, y + 20, 6, INK, fill=False)
        cv.circle(x + 23, y + 20, 6, INK, fill=False)
        cv.line(x + 7, y + 20, x + 15, y + 11, INK, 2)
        cv.line(x + 23, y + 20, x + 15, y + 11, INK, 2)
        cv.line(x + 15, y + 11, x + 21, y + 11, INK, 2)
        cv.tri([(x + 15, y + 2), (x + 11, y + 10), (x + 16, y + 10),
                (x + 13, y + 16), (x + 18, y + 8), (x + 14, y + 8)], GOLD)
    elif kind == "seal":  # Trump pardons
        cv.fill(x + 6, y + 3, 18, 20, CARD)
        cv.rect(x + 6, y + 3, 18, 20, INK)
        cv.line(x + 9, y + 8, x + 21, y + 8, INK, 1)
        cv.line(x + 9, y + 12, x + 21, y + 12, INK, 1)
        cv.line(x + 9, y + 16, x + 18, y + 16, INK, 1)
        cv.circle(x + 21, y + 22, 6, RED)
        cv.circle(x + 21, y + 22, 3, (255, 220, 200))
    elif kind == "wheel":  # NASA moon rover wheel
        cv.circle(x + 13, y + 15, 11, GRAY)
        cv.circle(x + 13, y + 15, 6, (200, 200, 200))
        cv.circle(x + 13, y + 15, 2, INK)
        for a in range(0, 360, 45):
            r0, r1 = 6, 11
            x0 = x + 13 + int(r0 * math.cos(math.radians(a)))
            y0 = y + 15 + int(r0 * math.sin(math.radians(a)))
            x1 = x + 13 + int(r1 * math.cos(math.radians(a)))
            y1 = y + 15 + int(r1 * math.sin(math.radians(a)))
            cv.line(x0, y0, x1, y1, INK, 1)
        cv.fill(x + 24, y + 4, 5, 5, GOLD)


# ---------------------------------------------------------------- world map
# Coarse equirectangular land grid, 60 cols x 18 rows, as (start, end) ranges.
MAP_ROWS = [
    [],
    [(4, 12), (17, 20)],
    [(2, 14), (29, 32)],
    [(3, 15), (28, 34), (35, 57)],
    [(4, 14), (28, 34), (35, 58)],
    [(5, 13), (29, 33), (34, 37), (40, 42), (45, 51)],
    [(4, 8), (9, 11), (28, 36), (35, 38), (40, 42), (46, 50)],
    [(7, 10), (28, 37), (41, 41), (47, 50)],
    [(28, 37)],
    [(29, 37), (48, 53)],
    [(12, 17), (30, 36), (49, 54)],
    [(12, 18), (30, 35)],
    [(12, 18), (31, 34)],
    [(13, 17), (31, 33), (50, 55)],
    [(13, 16), (49, 56)],
    [(14, 16), (50, 55)],
    [(14, 15), (57, 58)],
    [(14, 14)],
]
# (grid col, grid row) per card number.
PINS = {1: (34, 6), 2: (30, 4), 3: (8, 3), 4: (29, 4), 5: (33, 13),
        6: (5, 5), 7: (53, 14), 8: (47, 5), 9: (41, 6), 10: (36, 6),
        11: (12, 4), 12: (11, 5), 13: (10, 6)}


def draw_map(cv, x, y, cell=5):
    """World map with numbered pins matching the 13 scene cards."""
    cv.fill(x, y, 60 * cell, 18 * cell, (214, 228, 232))
    for r, ranges in enumerate(MAP_ROWS):
        for a, b in ranges:
            for c in range(a, b + 1):
                cv.fill(x + c * cell, y + r * cell, cell, cell, (150, 165, 130))
    for num, (gc, gr) in sorted(PINS.items()):
        cx, cy = x + gc * cell + cell // 2, y + gr * cell + cell // 2
        cv.circle(cx, cy, 7, RED)
        cv.circle(cx, cy, 7, CARD, fill=False)
        draw_text(cv, cx, cy - 4, str(num), 1, CARD, align="c", bold=True)


# -------------------------------------------------------------------- data
# Every story below was verified against at least one reputable source as
# dated Friday 4 December 2026 (BBC / Guardian / TechCrunch / Al Jazeera /
# Variety / ABS-CBN / India Seatrade editions of 4 Dec; Mercosur transfer
# reported 4 Dec by Particle/Clarin/EFE). Items first reported on other
# dates are listed honestly in the DATE CHECK box, never as 4 Dec news.
FONT["\u00b7"] = ("00000", "00000", "00000", "01100", "01100", "00000", "00000")

BIG = [
    dict(num=1, region="MIDDLE EAST", topic="FLOODS",
         title="Boy drowns as floods swamp Gaza shelters",
         summary="Heavy winter rain floods tents across Gaza, displacing thousands as drainage lies in ruins.",
         why="No drainage left: rain becomes a shelter crisis.",
         source="BBC", badge="CONFIRMED", scene="flood"),
    dict(num=2, region="GLOBAL", topic="WEALTH",
         title="Billionaires hit a record high",
         summary="The world's billionaires are now worth almost $20tn combined, Swiss bank UBS reports.",
         why="Wealth keeps piling at the very top.",
         source="BBC", badge="OFFICIAL", scene="money"),
    dict(num=3, region="NORTH AMERICA", topic="CLIMATE",
         title="Canada will miss its climate targets",
         summary="PM Carney admits the miss as the House passes Bill C-39, his major-projects law.",
         why="It ends years of claims the goals were in reach.",
         source="BBC", badge="OFFICIAL", scene="climate"),
]

SMALL = [
    dict(num=4, region="SE ASIA", topic="TRIAL", title="Duterte trial, Day 5",
         summary="Second witness takes the stand at The Hague.",
         source="ABS-CBN", badge="CONFIRMED", icon="gavel"),
    dict(num=5, region="AFRICA", topic="WILDLIFE", title="Elephant deaths probed",
         summary="Botswana probes deaths after a water pump failed.",
         source="BBC", badge="REPORTED", icon="elephant"),
    dict(num=6, region="N. AMERICA", topic="FLOODS", title="Floods kill 260+ animals",
         summary="Flood waters swamp a ranch in southern California.",
         source="Guardian", badge="REPORTED", icon="barn"),
    dict(num=7, region="OCEANIA", topic="RETAIL", title="Woolworths misled",
         summary="Court rules the grocer misled shoppers on prices.",
         source="BBC", badge="OFFICIAL", icon="cart"),
    dict(num=8, region="E. ASIA", topic="ROBOTS", title="Robot rules drafted",
         summary="Beijing drafts rules for how people treat robots.",
         source="BBC", badge="REPORTED", icon="robot"),
    dict(num=9, region="S. ASIA", topic="PORTS", title="Ports pass 2.5M TEUs",
         summary="Vizhinjam marks two years; Paradip rescues a ship.",
         source="India Seatrade", badge="REPORTED", icon="ship"),
    dict(num=10, region="MIDDLE EAST", topic="SPORT", title="F1 finale begins",
         summary="Friday practice opens the title-deciding weekend.",
         source="BBC", badge="CONFIRMED", icon="race"),
    dict(num=11, region="N. AMERICA", topic="BIKES", title="NYC bans fast e-bikes",
         summary="City acts after a string of fatal crashes.",
         source="BBC", badge="REPORTED", icon="bike"),
    dict(num=12, region="N. AMERICA", topic="PARDONS", title="63 pardons issued",
         summary="White House counts 63 pardons and commutations.",
         source="Al Jazeera", badge="OFFICIAL", icon="seal"),
    dict(num=13, region="N. AMERICA", topic="SPACE", title="Moon wheel stolen",
         summary="Ex-contractor tried to sell it on Facebook.",
         source="BBC", badge="REPORTED", icon="wheel"),
]

BRIEFS = [
    (14, "Warren: Huang lied to Congress, should face prosecution", "TechCrunch"),
    (15, "T. Rowe Price raises $880M for late-stage startups", "TechCrunch"),
    (16, "World's largest wildlife crossing opens in California", "BBC"),
    (17, "Trump and Melania light the National Christmas Tree", "BBC"),
    (18, "NBA Cup quarterfinals tip off 4-5 Dec; final 11 Dec in Indianapolis", "Guardian"),
    (19, "King Charles and Idris Elba to appear as double act for charity film", "BBC"),
    (20, "Russell Brand lodges appeal after rape and sexual assault convictions", "BBC"),
    (21, "Taylor Swift addresses why she has not released wedding dress photos", "BBC"),
    (22, "Sam Fender and Olivia Dean track named Radio 1's song of the year", "BBC"),
    (23, "Slayyyter: 'Worst Man in America' review - 2026's big breakout star", "Guardian"),
    (24, "Farming: how raising cows taught Belfast kids about their food", "BBC"),
    (25, "Christmas fears grow amid record flu hospitalisations in England", "Guardian"),
    (26, "Premier League: 10 things to look out for this weekend", "Guardian"),
    (27, "'Crouching Tiger, Hidden Bankers': SE Asia film incentives will lure lenders", "Variety"),
    (28, "Skydance Australia/NZ streaming chief: audiences 'more in control'", "Variety"),
    (29, "'Above the Below' review: Idris Elba directs and stars in survival thriller", "Variety"),
    (30, "Why two people can see totally different social media comments", "BBC"),
    (31, "Troy Deeney's Team of the Week: Wirtz, Fernandez, Barnes, Colwill", "BBC"),
    (32, "Hapag-Lloyd shifts MIAX service call from Mundra to Kandla", "India Seatrade"),
    (33, "ONE updates AIM service rotation with Jebel Ali and Mundra omissions", "India Seatrade"),
    (34, "S. Korean ambassador visits VOC Port; talks on mega shipyard at Thoothukudi", "India Seatrade"),
    (35, "Adani Ports appoints Shahzad Athar as CEO, International Ports", "India Seatrade"),
    (36, "Navi Mumbai International Airport gains momentum ahead of full operations", "India Seatrade"),
    (37, "Can Ghana turn its raw commodities into industrial wealth?", "Al Jazeera"),
    (38, "Milei takes Mercosur chair in Montevideo as Brazil warns over his US deal", "Particle"),
]

NUMBERS = [
    ("$20tn", "billionaire wealth, says UBS"),
    ("63", "Trump pardons and commutations"),
    ("260+", "animals die in California ranch floods"),
    ("40+", "elephants die in Botswana"),
    ("$880M", "T. Rowe Price raise for startups"),
    ("2.5M", "TEUs at Vizhinjam port in 2 years"),
]

TIMELINE = [
    ("OVERNIGHT", "Gaza floods drown a boy, displace thousands"),
    ("MORNING", "Duterte trial opens Day 5 at The Hague"),
    ("MIDDAY", "Carney concedes Canada will miss climate targets"),
    ("AFTERNOON", "Warren: Huang lied to Congress"),
    ("EVENING", "Trump lights the National Christmas Tree"),
    ("TONIGHT", "F1 finale practice under Abu Dhabi lights"),
]

DATECHECK = [
    "NOT 4 DECEMBER - kept out of the count, listed honestly:",
    "Kyiv shopping-centre strike, 4 killed (3 Dec) - IRGC tanker hits mine (3 Dec)",
    "Trump-Putin diesel deal collapses (3 Dec) - Eurozone inflation 3.7% (1 Dec)",
    "UNGA vote on Ukrainian children (3 Dec 2025) - France M51.3 test (6 Oct)",
]

HOWSURE = [
    "OFFICIAL - from the body itself  -  CONFIRMED - two or more sources agree",
    "REPORTED - one reputable source  -  CLAIM - one side says so",
    "Scenes are hand-drawn, not photographs. All 38 stories dated 4 Dec 2026.",
]


# ------------------------------------------------------------------- layout
def section_rule(cv, x, y, w):
    cv.hline(x, y, w, INK, 2)
    cv.hline(x, y + 3, w, INK, 1)


def draw_big_card(cv, x, y, w, h, c):
    cv.fill(x, y, w, h, CARD)
    cv.rect(x, y, w, h, INK, 1)
    sh = 96
    scene = {"flood": scene_flood, "money": scene_money,
             "climate": scene_climate}[c["scene"]]
    scene(cv, x + 1, y + 1, w - 2, sh - 1)
    cv.circle(x + 20, y + 20, 13, RED)
    cv.circle(x + 20, y + 20, 13, CARD, fill=False)
    draw_text(cv, x + 20, y + 13, str(c["num"]), 2, CARD, align="c", bold=True)
    hy = y + sh
    cv.fill(x, y + sh, w, 16, RED)
    draw_text(cv, x + 8, hy + 4, "%s \u00b7 %s" % (c["region"], c["topic"]), 1,
              CARD, bold=True)
    ty = hy + 20
    for i, ln in enumerate(wrap_text(c["title"], w - 16, 2)[:2]):
        draw_text(cv, x + 8, ty + i * 21, ln, 2, INK, bold=True)
    sy = ty + 40
    for i, ln in enumerate(wrap_text(c["summary"], w - 16, 1)[:2]):
        draw_text(cv, x + 8, sy + i * 10, ln, 1, INK)
    wy = sy + 24
    draw_text(cv, x + 8, wy, "WHY IT MATTERS", 1, RED, bold=True)
    for i, ln in enumerate(wrap_text(c["why"], w - 16, 1)[:1]):
        draw_text(cv, x + 8, wy + 11 + i * 10, ln, 1, INK)
    draw_text(cv, x + 8, y + h - 10, "Source: %s  -  %s" % (c["source"], c["badge"]),
              1, GRAY)


def draw_small_card(cv, x, y, w, h, c):
    cv.fill(x, y, w, h, CARD)
    cv.rect(x, y, w, h, INK, 1)
    cv.fill(x, y, w, 16, RED)
    draw_text(cv, x + 6, y + 4, "%d \u00b7 %s \u00b7 %s" % (c["num"], c["region"], c["topic"]),
              1, CARD, bold=True)
    icon(cv, x + 4, y + 20, c["icon"])
    tx = x + 38
    for i, ln in enumerate(wrap_text(c["title"], w - 44, 2)[:2]):
        draw_text(cv, tx, y + 19 + i * 19, ln, 2, INK, bold=True)
    sy = y + 55
    for i, ln in enumerate(wrap_text(c["summary"], w - 12, 1)[:2]):
        draw_text(cv, x + 6, sy + i * 10, ln, 1, INK)
    draw_text(cv, x + 6, y + h - 11, "%s \u00b7 %s" % (c["source"], c["badge"]), 1, GRAY)


def build():
    cv = Canvas(W, H, PAPER)
    mx = 16
    cw = W - 2 * mx  # 992

    # Masthead
    draw_text(cv, W // 2, 8, "THE WORLD IN ONE PICTURE", 4, INK, align="c", bold=True)
    draw_text(cv, W // 2, 44,
              "FRIDAY 4 DECEMBER 2026  \u00b7  38 STORIES  \u00b7  9 REGIONS  \u00b7  6 CONTINENTS",
              2, RED, align="c", bold=True)
    section_rule(cv, mx, 62, cw)

    # Headline + red prose lede
    draw_text(cv, W // 2, 70, "Floods in Gaza, a record $20tn", 3, INK, align="c", bold=True)
    draw_text(cv, W // 2, 95, "for billionaires, and Canada's climbdown", 3, INK,
              align="c", bold=True)
    draw_text(cv, W // 2, 122,
              "Winter rain floods Gaza's shelters, billionaires hit a record $20tn,",
              2, RED, align="c")
    draw_text(cv, W // 2, 138,
              "Canada concedes its climate targets, and the Duterte trial continues.",
              2, RED, align="c")

    # Timeline strip
    y = 158
    cellw = cw // 6
    for i, (part, txt) in enumerate(TIMELINE):
        cx = mx + i * cellw
        if i:
            cv.vline(cx - 2, y, 30, LGRAY, 1)
        draw_text(cv, cx + 4, y, part, 1, RED, bold=True)
        for j, ln in enumerate(wrap_text(txt, cellw - 10, 1)[:2]):
            draw_text(cv, cx + 4, y + 11 + j * 10, ln, 1, INK)
    section_rule(cv, mx, y + 34, cw)

    # Numbers strip
    y = 200
    for i, (val, lab) in enumerate(NUMBERS):
        cx = mx + i * cellw
        if i:
            cv.vline(cx - 2, y, 34, LGRAY, 1)
        draw_text(cv, cx + 4, y, val, 3, INK, bold=True)
        for j, ln in enumerate(wrap_text(lab, cellw - 10, 1)[:2]):
            draw_text(cv, cx + 4, y + 24 + j * 10, ln, 1, GRAY)
    section_rule(cv, mx, y + 46, cw)

    # Three big scene cards
    y = 254
    bw, gap = 322, 13
    for i, c in enumerate(BIG):
        draw_big_card(cv, mx + i * (bw + gap), y, bw, 210, c)

    # Ten small cards, two rows of five
    y = 470
    sw, sgap, sh = 192, 8, 88
    for row in range(2):
        for col in range(5):
            c = SMALL[row * 5 + col]
            draw_small_card(cv, mx + col * (sw + sgap), y + row * (sh + 6),
                            sw, sh, c)

    # Section divider
    y = 658
    draw_text(cv, mx, y, "WHERE IT HAPPENED  \u00b7  AND ALSO, THE REST OF THE DAY",
              1, RED, bold=True)
    section_rule(cv, mx, y + 12, cw)

    # Map (left) + briefs (right)
    y = 680
    draw_text(cv, mx, y, "Pins match the numbered cards above.", 1, GRAY)
    draw_map(cv, mx, y + 14)
    my = y + 14 + 18 * 5 + 8
    draw_text(cv, mx, my, "9 regions, 6 continents:", 1, INK, bold=True)
    for j, ln in enumerate([
            "N. America - Europe - Middle East",
            "E. Asia - S. Asia - SE Asia",
            "Africa - Oceania - S. America",
            "38 stories, one day."]):
        draw_text(cv, mx, my + 12 + j * 10, ln, 1, INK)
    bx = 330
    draw_text(cv, bx, y, "AND ALSO", 1, RED, bold=True)
    by = y + 14
    for num, txt, src in BRIEFS:
        line = "%d. %s - %s" % (num, txt, src)
        draw_text(cv, bx, by, line, 1, INK)
        by += 10

    # Footer: DATE CHECK + HOW SURE
    y = 950
    section_rule(cv, mx, y, cw)
    y += 8
    fw = (cw - 16) // 2
    draw_text(cv, mx, y, "DATE CHECK", 1, RED, bold=True)
    for j, ln in enumerate(DATECHECK):
        draw_text(cv, mx, y + 12 + j * 10, ln, 1, INK)
    draw_text(cv, mx + fw + 16, y, "HOW SURE", 1, RED, bold=True)
    for j, ln in enumerate(HOWSURE):
        draw_text(cv, mx + fw + 16, y + 12 + j * 10, ln, 1, INK)
    draw_text(cv, W // 2, 1012, "THE WORLD IN ONE PICTURE", 1, GRAY, align="c")
    return cv


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "entry.png"
    cv = build()
    n = save_png(out, cv.buf, W, H)
    print("wrote %s (%d bytes, %dx%d)" % (out, n, W, H))


if __name__ == "__main__":
    main()
