#!/usr/bin/env python3
"""
main.py -- entrypoint for the make.fun bounty news-image-20261126.

Renders entry.png: one 1024x1024 newspaper front page summing up
Thursday 26 November 2026 in 36 verified stories. Everything on the
page -- the masthead, the date, the stat strip, the regional bar, the
weather strip, the three large story scenes, the ten mini card
scenes, the dotted world map and the briefs -- is drawn here in code
with the Python standard library only. No Pillow, no external
packages, no external assets.

Rendering pieces, all written for this entry:
  * a tiny 5x7 bitmap font, scaled up for headlines;
  * a flat RGB pixel buffer with rect / ellipse / line / polygon
    painters and a scanline polygon fill;
  * a hand-rolled PNG writer (zlib + struct + binascii), so two runs
    produce byte-identical output.

The program writes entry.png next to itself and also into the
directory named by MAKEFUN_OUTPUT_DIR (default /output).
"""

import binascii
import os
import struct
import sys
import zlib

PAGE_W = 1024
PAGE_H = 1024
EDGE = 12
INNER_W = PAGE_W - 2 * EDGE

CREAM = (246, 242, 231)
PAPER = (250, 248, 240)
INK = (22, 22, 22)
NAVY = (17, 33, 57)
RED = (178, 33, 38)
GREY = (96, 92, 84)
RULE = (178, 170, 152)
SOFT = (52, 50, 46)
GOLD = (232, 205, 120)

REGION_COLOURS = {
    "NA": (94, 122, 54),       # North America -- olive
    "SA": (64, 140, 110),      # South America -- teal
    "EU": (58, 104, 158),      # Europe -- steel blue
    "ME": (168, 44, 40),       # Middle East -- brick red
    "NAF": (196, 138, 44),     # North Africa -- ochre
    "SSA": (150, 96, 44),      # Sub-Saharan Africa -- brown
    "SAS": (122, 78, 140),     # South Asia -- purple
    "EA": (196, 84, 120),      # East Asia -- rose
    "SEA": (44, 128, 150),     # South-East Asia -- cyan
}
REGION_NAMES = {
    "NA": "N AMER", "SA": "S AMER", "EU": "EUROPE", "ME": "M EAST",
    "NAF": "N AFR", "SSA": "S AFR", "SAS": "S ASIA", "EA": "E ASIA",
    "SEA": "SE ASIA",
}

# ---------------------------------------------------------------- 5x7 font
# Each glyph is seven rows of five bits, most significant bit first.

_FONT_ROWS = {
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
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "10110", "11001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10000", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01101", "10011", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "10110", "11001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "10110", "11001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "00000", "10110", "11001", "10001", "11110", "10000"),
    "q": ("00000", "00000", "01101", "10011", "10001", "01111", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11100", "01000", "01000", "01001", "00110"),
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
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    "\\": ("10000", "01000", "01000", "00100", "00010", "00010", "00001"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "~": ("00000", "00000", "01001", "10110", "00000", "00000", "00000"),
    "^": ("00100", "01010", "10001", "00000", "00000", "00000", "00000"),
    "°": ("00110", "01010", "00110", "00000", "00000", "00000", "00000"),
    "•": ("00000", "00000", "01100", "01100", "00000", "00000", "00000"),
}

FONT = {ch: tuple(int(row, 2) for row in rows)
        for ch, rows in _FONT_ROWS.items()}

# Characters the font lacks are drawn as a plain hyphen-ish fallback.
_DRAW_MAP = {
    "–": "-", "—": "-", "‘": "'", "’": "'", "“": '"', "”": '"',
    "€": "E", "£": "L", "×": "x", "·": ".", "…": ".", "‑": "-",
}


def text_width(s, scale):
    """Advance width in pixels of s at the given scale."""
    return len(s) * 6 * scale


def _draw_glyph(page, x, y, ch, scale, colour):
    rows = FONT.get(ch)
    if rows is None:
        return
    for r in range(7):
        bits = rows[r]
        for c in range(5):
            if bits & (1 << (4 - c)):
                page.rect(x + c * scale, y + r * scale, scale, scale, colour)


# ---------------------------------------------------------------- canvas

class Page:
    """A flat RGB pixel buffer with small drawing primitives."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)
        self.rect(0, 0, w, h, bg)

    def _clip(self, x0, y0, x1, y1):
        return (max(0, x0), max(0, y0), min(self.w, x1), min(self.h, y1))

    def set(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i:i + 3] = bytes(colour)

    def rect(self, x, y, w, h, colour):
        x, y, w, h = int(x), int(y), int(w), int(h)
        x0, y0, x1, y1 = self._clip(x, y, x + w, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(colour) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.buf[i:i + len(row)] = row

    def hline(self, x0, x1, y, colour):
        if x1 < x0:
            x0, x1 = x1, x0
        self.rect(x0, y, x1 - x0 + 1, 1, colour)

    def vline(self, x, y0, y1, colour):
        if y1 < y0:
            y0, y1 = y1, y0
        self.rect(x, y0, 1, y1 - y0 + 1, colour)

    def line(self, x0, y0, x1, y1, colour, width=1):
        """Bresenham line; width thickens it downwards/rightwards."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.rect(x0, y0, width, width, colour)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def ellipse(self, x, y, w, h, colour, outline=None):
        """Filled ellipse in the box (x, y, w, h)."""
        x, y, w, h = int(x), int(y), int(w), int(h)
        cx = x + w / 2.0
        cy = y + h / 2.0
        rx = w / 2.0
        ry = h / 2.0
        for yy in range(y, y + h):
            t = (yy + 0.5 - cy) / ry
            if abs(t) > 1.0:
                continue
            half = rx * (1.0 - t * t) ** 0.5
            x0 = int(cx - half)
            x1 = int(cx + half)
            self.hline(x0, x1, yy, colour)
            if outline is not None:
                self.set(x0, yy, outline)
                self.set(x1, yy, outline)

    def circle(self, cx, cy, r, colour, outline=None):
        self.ellipse(cx - r, cy - r, 2 * r, 2 * r, colour, outline)

    def polygon(self, pts, colour):
        """Scanline fill of a simple polygon."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xi = x0 + (yy - y0) * (x1 - x0) / (y1 - y0)
                    nodes.append(xi)
            nodes.sort()
            for k in range(0, len(nodes) - 1, 2):
                self.hline(int(nodes[k]), int(nodes[k + 1]), yy, colour)

    def arc(self, cx, cy, r, a0, a1, colour):
        """Rough arc: plot points along the angle range (degrees)."""
        import math
        steps = max(8, int(abs(a1 - a0) / 3))
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            self.set(int(cx + r * math.cos(a)), int(cy + r * math.sin(a)),
                     colour)

    # -- text ------------------------------------------------------
    def text(self, x, y, s, scale, colour):
        """Draw s left-aligned; returns the x just past the text."""
        cx = x
        for ch in s:
            ch = _DRAW_MAP.get(ch, ch)
            _draw_glyph(self, cx, y, ch, scale, colour)
            cx += 6 * scale
        return cx

    def text_centred(self, cx, y, s, scale, colour):
        self.text(cx - text_width(s, scale) // 2, y, s, scale, colour)

    def text_right(self, x, y, s, scale, colour):
        self.text(x - text_width(s, scale), y, s, scale, colour)

    def wrap(self, s, scale, max_w):
        """Greedy word wrap; returns lines that fit max_w pixels."""
        lines = []
        cur = ""
        for word in s.split():
            trial = word if not cur else cur + " " + word
            if text_width(trial, scale) <= max_w:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines

    def wrapped(self, x, y, s, scale, colour, max_w, line_h, max_lines=None):
        lines = self.wrap(s, scale, max_w)
        if max_lines is not None:
            lines = lines[:max_lines]
        cy = y
        for line in lines:
            self.text(x, cy, line, scale, colour)
            cy += line_h
        return cy


# ---------------------------------------------------------------- PNG writer

def _chunk(kind, payload):
    out = struct.pack(">I", len(payload)) + kind + payload
    out += struct.pack(">I", binascii.crc32(kind + payload) & 0xFFFFFFFF)
    return out


def encode_png(page):
    """Encode the page as a deterministic PNG (filter 0, level 9)."""
    raw = bytearray()
    stride = page.w * 3
    for y in range(page.h):
        raw.append(0)
        raw += page.buf[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", page.w, page.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    return png


# ---------------------------------------------------------------- scenes
# Every scene is painted with the canvas primitives above, in flat
# colours, inside its own box. No stock art, no external assets.

def _flame(p, cx, base, h, palette=((232, 110, 30), (244, 164, 40),
                                    (250, 214, 90))):
    """Teardrop flame: three stacked pointed ovals."""
    for i, colour in enumerate(palette):
        hh = h * (1.0 - 0.26 * i)
        ww = h * 0.30 * (1.0 - 0.20 * i)
        p.polygon([(cx - ww, base), (cx, base - hh), (cx + ww, base)],
                  colour)
        p.ellipse(cx - ww * 0.7, base - hh * 0.45, ww * 1.4, hh * 0.45,
                  colour)


def _smoke(p, cx, cy, r, colour=(120, 118, 116)):
    p.ellipse(cx - r, cy - r * 0.6, 2 * r, r * 1.2, colour)
    p.ellipse(cx - r * 0.4, cy - r, r * 1.5, r * 1.2, colour)


def _figure(p, cx, base, h, shirt, skin=(222, 184, 150)):
    head = h * 0.16
    p.circle(cx, base - h + head, head, skin)
    p.rect(cx - h * 0.20, base - h + 2 * head, h * 0.40, h - 2 * head, shirt)


def _kicker(p, x, y, label, sub=None):
    w = text_width(label, 1) + 12
    p.rect(x, y, w, 17, RED)
    p.text(x + 6, y + 5, label, 1, (255, 255, 255))
    if sub:
        w2 = text_width(sub, 1) + 10
        p.rect(x, y + 17, w2, 14, INK)
        p.text(x + 5, y + 21, sub, 1, (255, 255, 255))


def _chip(p, x, y, s, right=False, dark=False):
    w = text_width(s, 1) + 10
    if right:
        x = x - w
    bg = INK if dark else PAPER
    fg = PAPER if dark else INK
    p.rect(x, y, w, 16, bg)
    p.text(x + 5, y + 4, s, 1, fg)


def _foot(p, x, y_bottom, s):
    w = text_width(s, 1) + 10
    p.rect(x, y_bottom - 14, w, 14, INK)
    p.text(x + 5, y_bottom - 11, s, 1, (240, 238, 230))


def scene_parade(p, x, y, w, h):
    """New York: a giant balloon floats above the parade route."""
    p.rect(x, y, w, h, (168, 196, 214))
    p.rect(x, y + int(h * 0.72), w, h - int(h * 0.72), (96, 96, 100))
    # buildings
    for bx, bh, bw in [(0, 52, 44), (52, 68, 36), (w - 48, 58, 48)]:
        p.rect(x + bx, y + int(h * 0.72) - bh, bw, bh, (58, 62, 78))
        for wy in range(y + int(h * 0.72) - bh + 6,
                        y + int(h * 0.72) - 4, 10):
            for wx in range(x + bx + 5, x + bx + bw - 5, 10):
                p.rect(wx, wy, 4, 5, (240, 200, 110))
    # balloon: big red ellipse with a face band
    bx, by = x + w // 2, y + 34
    p.ellipse(bx - 74, by - 26, 148, 52, (178, 33, 38))
    p.ellipse(bx - 74, by - 26, 148, 14, (196, 64, 52))
    p.circle(bx - 40, by - 4, 5, INK)
    p.circle(bx + 40, by - 4, 5, INK)
    p.arc(bx, by + 2, 22, 20, 160, INK)
    # ropes down to the handlers
    for rx in (-58, -20, 20, 58):
        p.line(bx + rx, by + 22, bx + rx // 2, y + h - 18, (240, 238, 230), 2)
    for i, shirt in enumerate([(70, 90, 140), (150, 60, 60), (60, 110, 80),
                               (120, 100, 40)]):
        _figure(p, x + 52 + i * 72, y + h - 6, 20, shirt)
    # storm cloud corner
    _smoke(p, x + w - 26, y + 12, 14, (110, 112, 120))
    _smoke(p, x + 24, y + 10, 11, (120, 122, 130))
    _kicker(p, x + 6, y + 6, "PARADE POSTPONED", "100TH YEAR")
    _chip(p, x + w - 6, y + 6, "to Sat 28 Nov", right=True)
    _foot(p, x + 6, y + h - 4, "Balloon crews wait out the storm")


def scene_mumbai(p, x, y, w, h):
    """Mumbai: candles before the Gateway arch, lit in tricolour."""
    p.rect(x, y, w, h, (24, 28, 52))
    # tricolour glow bands across the sky
    p.rect(x, y + 8, w, 8, (255, 153, 51))
    p.rect(x, y + 16, w, 8, (240, 238, 230))
    p.rect(x, y + 24, w, 8, (19, 136, 8))
    # Gateway arch: two pillars and a round top
    ax = x + w // 2
    p.rect(ax - 66, y + 44, 22, h - 44, (196, 178, 148))
    p.rect(ax + 44, y + 44, 22, h - 44, (196, 178, 148))
    p.ellipse(ax - 66, y + 22, 132, 40, (196, 178, 148))
    p.ellipse(ax - 38, y + 40, 76, 26, (24, 28, 52))
    p.rect(ax - 66, y + 40, 132, 6, (150, 132, 104))
    # row of candles with flames along the base
    for i in range(9):
        cx = x + 26 + i * 34
        p.rect(cx - 3, y + h - 22, 6, 16, (240, 238, 230))
        _flame(p, cx, y + h - 22, 12)
    _kicker(p, x + 6, y + 6, "26/11: 18 YEARS ON", "MUMBAI REMEMBERS")
    _chip(p, x + w - 6, y + 6, "166 lives", right=True)
    _foot(p, x + 6, y + h - 4, "Gateway of India, candle vigil")


def scene_chess(p, x, y, w, h):
    """Geneva: a chessboard mid-game, two kings facing off."""
    p.rect(x, y, w, h, (196, 186, 158))
    # board, left
    bs = 84
    bx, by = x + 14, y + 18
    for r in range(8):
        for c in range(8):
            col = PAPER if (r + c) % 2 == 0 else (52, 44, 38)
            p.rect(bx + c * bs // 8, by + r * bs // 8, bs // 8 + 1,
                   bs // 8 + 1, col)
    # white king and black king on the board
    p.rect(bx + 30, by + 30, 12, 22, (250, 248, 240))
    p.rect(bx + 32, by + 24, 8, 8, (250, 248, 240))
    p.rect(bx + 56, by + 56, 12, 22, INK)
    p.rect(bx + 58, by + 50, 8, 8, INK)
    # clock, right
    cx, cy, cr = x + w - 52, y + 52, 30
    p.circle(cx, cy, cr, PAPER, outline=INK)
    p.line(cx, cy, cx, cy - 18, INK, 3)
    p.line(cx, cy, cx + 14, cy + 6, RED, 3)
    p.circle(cx, cy, 3, INK)
    p.text(x + w - 96, y + 92, "1-1", 2, INK)
    _kicker(p, x + 6, y + 6, "WORLD CHESS: GAME 3", "GENEVA")
    _chip(p, x + w - 6, y + 6, "Berlin again", right=True)
    _foot(p, x + 6, y + h - 4, "Fondation Martin Bodmer")


def scene_tariffs(p, x, y, w, h):
    """Washington: rising tariff bars under a red arrow."""
    p.rect(x, y, w, h, (238, 240, 242))
    bars = [14, 22, 30, 40]
    bw = 26
    for i, bh in enumerate(bars):
        bx = x + 16 + i * (bw + 12)
        p.rect(bx, y + h - 8 - bh, bw, bh, (58, 104, 158) if i < 3 else RED)
    p.line(x + 12, y + 12, x + w - 12, y + h - 34, RED, 3)
    p.polygon([(x + w - 12, y + h - 34), (x + w - 26, y + h - 34),
               (x + w - 14, y + h - 20)], RED)


def scene_ship(p, x, y, w, h):
    """Odesa: a grain ship on the Black Sea, smoke on the horizon."""
    p.rect(x, y, w, h, (38, 58, 84))
    p.rect(x, y + h - 12, w, 12, (26, 44, 62))
    p.polygon([(x + 14, y + h - 22), (x + w - 20, y + h - 22),
               (x + w - 34, y + h - 12), (x + 24, y + h - 12)],
              (24, 24, 28))
    for i, c in enumerate([(168, 52, 44), (52, 96, 150), (70, 130, 80)]):
        p.rect(x + 44 + i * 30, y + h - 36, 24, 14, c)
    _smoke(p, x + w - 40, y + 12, 10, (110, 106, 102))
    _flame(p, x + w - 40, y + 16, 14)


def scene_refinery(p, x, y, w, h):
    """Krasnodar: storage tanks burning under a night sky."""
    p.rect(x, y, w, h, (52, 48, 58))
    p.rect(x, y + h - 8, w, 8, (40, 36, 34))
    for tx in (16, 56, 96):
        p.rect(x + tx, y + h - 32, 30, 24, (96, 92, 88))
        p.ellipse(x + tx, y + h - 38, 30, 10, (120, 116, 110))
    _smoke(p, x + 60, y + 8, 12, (96, 90, 88))
    _flame(p, x + 32, y + h - 30, 22)
    _flame(p, x + 74, y + h - 30, 28)
    _flame(p, x + 112, y + h - 30, 18)


def scene_opec(p, x, y, w, h):
    """Vienna: an oil derrick and a barrel, split in two colours."""
    p.rect(x, y, w, h, (214, 200, 160))
    p.polygon([(x + 30, y + h - 6), (x + 60, y + 8), (x + 90, y + h - 6)],
              (90, 70, 50))
    p.line(x + 60, y + 8, x + 60, y + h - 6, (60, 46, 32), 3)
    p.rect(x + w - 62, y + h - 26, 30, 20, (168, 44, 40))
    p.rect(x + w - 62, y + h - 20, 30, 3, (140, 24, 28))
    p.rect(x, y + h - 6, w, 6, (120, 104, 76))


def scene_gaza(p, x, y, w, h):
    """Gaza: blocks under a burst of fire and drifting smoke."""
    p.rect(x, y, w, h, (104, 92, 78))
    for bx, bh, bw in [(6, 26, 34), (46, 36, 30), (120, 28, 34)]:
        p.rect(x + bx, y + h - bh, bw, bh, (16, 16, 22))
        for wy in range(y + h - bh + 5, y + h - 6, 9):
            for wx in range(x + bx + 4, x + bx + bw - 4, 9):
                if (wx + wy) % 3 == 0:
                    p.rect(wx, wy, 3, 4, (240, 200, 110))
    for i in range(7):
        import math
        a = math.radians(200 + i * 22)
        p.line(x + 92, y + 12, int(x + 92 + 13 * math.cos(a)),
               int(y + 12 + 13 * math.sin(a)), (246, 178, 70), 2)
    p.circle(x + 92, y + 12, 6, (250, 214, 110))
    _smoke(p, x + 118, y + 10, 8, (96, 90, 86))


def scene_tanker(p, x, y, w, h):
    """Cairo: a fuel tanker jackknifed on the ring road."""
    p.rect(x, y, w, h, (150, 140, 120))
    p.rect(x, y + h - 12, w, 12, (70, 60, 50))
    p.rect(x + 26, y + h - 34, 78, 20, (232, 228, 218))
    p.rect(x + 104, y + h - 28, 24, 14, (70, 96, 130))
    p.circle(x + 44, y + h - 8, 7, INK)
    p.circle(x + 116, y + h - 8, 7, INK)
    _flame(p, x + 66, y + h - 32, 26)
    _smoke(p, x + 66, y + 10, 11, (96, 90, 88))


def scene_niger(p, x, y, w, h):
    """Niger State: village huts, one burning."""
    p.rect(x, y, w, h, (196, 178, 140))
    for hx in (18, 74, 130):
        p.rect(x + hx, y + h - 24, 34, 18, (140, 104, 66))
        p.polygon([(x + hx - 3, y + h - 24), (x + hx + 37, y + h - 24),
                   (x + hx + 17, y + h - 36)], (110, 74, 44))
    _flame(p, x + 91, y + h - 22, 24)
    _smoke(p, x + 91, y + 10, 10, (104, 100, 98))


def scene_court(p, x, y, w, h):
    """Cape Town: a courthouse front with tall columns."""
    p.rect(x, y, w, h, (214, 208, 188))
    p.polygon([(x + 10, y + 12), (x + w // 2, y + 2), (x + w - 10, y + 12)],
              (120, 104, 76))
    for cx in (30, 74, 118, 162):
        p.rect(x + cx - 6, y + 14, 12, h - 26, (240, 236, 226))
    p.rect(x + 10, y + h - 12, w - 20, 6, (120, 104, 76))


def scene_scales(p, x, y, w, h):
    """Jerusalem: the scales of justice, tipped."""
    p.rect(x, y, w, h, (238, 240, 242))
    p.line(x + w // 2, y + 8, x + w // 2, y + h - 10, INK, 3)
    p.line(x + 22, y + 16, x + w - 22, y + 12, INK, 3)
    p.polygon([(x + 22, y + 16), (x + 40, y + 16), (x + 31, y + 30)], RED)
    p.polygon([(x + w - 40, y + 12), (x + w - 22, y + 12),
               (x + w - 31, y + 26)], (58, 104, 158))
    p.rect(x + w // 2 - 14, y + h - 10, 28, 4, INK)


def scene_plane(p, x, y, w, h):
    """Oslo: a grounded airliner under flat grey cloud."""
    p.rect(x, y, w, h, (168, 178, 190))
    _smoke(p, x + 30, y + 8, 12, (140, 144, 150))
    _smoke(p, x + w - 40, y + 12, 10, (140, 144, 150))
    p.ellipse(x + 30, y + 22, 120, 14, (240, 240, 244))
    p.polygon([(x + 150, y + 26), (x + w - 8, y + 20), (x + w - 8, y + 32)],
              (200, 200, 206))
    p.polygon([(x + 44, y + 22), (x + 60, y + 10), (x + 74, y + 22)],
              (200, 200, 206))
    for wx in (48, 66, 84, 102, 120):
        p.rect(x + wx, y + 26, 6, 4, (58, 104, 158))
    p.rect(x, y + h - 8, w, 8, (96, 100, 108))


# ---------------------------------------------------------------- story data
# Headlines, cities and sources match STORIES.md exactly.

STORIES = [
    (1, "New York", "Macy's 100th parade postponed to Saturday", "AP"),
    (2, "Mumbai", "India marks 18 years since 26/11 attacks", "ANI"),
    (3, "Geneva", "Gukesh–Sindarov Game 3 begins, match 1–1", "Chess.com"),
    (4, "Washington", "US proposes new tariffs on 14 partners", "Reuters"),
    (5, "Odesa", "Russia hits two grain ships near Odesa", "Reuters"),
    (6, "Krasnodar", "Drone strike sets refinery ablaze", "Reuters"),
    (7, "Vienna", "OPEC blames EU for COP31 collapse", "Reuters"),
    (8, "Gaza", "Israeli strikes kill 9 in Gaza overnight", "Reuters"),
    (9, "Cairo", "Egypt arrests man over tanker fire, 31 dead", "Reuters"),
    (10, "Niger State", "Militants kill 30, burn homes", "Reuters"),
    (11, "Cape Town", "Court clears Ramaphosa over Phala Phala", "Reuters"),
    (12, "Jerusalem", "Judges urge drop of Netanyahu bribery charge", "Reuters"),
    (13, "Oslo", "Norse Atlantic grounds all flights", "Reuters"),
    (14, "Washington", "Second judge blocks birthright order", "Reuters"),
    (15, "Washington", "Judge blocks FCC move on ABC licences", "Reuters"),
    (16, "Pyongyang", "Kim calls for wider tactical nuclear use", "Reuters"),
    (17, "Seoul", "Bank of Korea raises rate to 3.25%", "Reuters"),
    (18, "Bangkok", "Bangchak shuts refinery after fire", "Reuters"),
    (19, "Jakarta", "Rain hampers rescue of 13 trapped miners", "Reuters"),
    (20, "Dhaka", "Garment wage hike sparks fresh protests", "Reuters"),
    (21, "Washington", "Nvidia faces Senate antitrust questions", "Reuters"),
    (22, "Hormuz", "Iran claims mine strikes on ships", "Reuters"),
    (23, "Beirut", "Lebanon to open second airport", "Reuters"),
    (24, "Murmansk", "Governor held in pre-trial detention", "Reuters"),
    (25, "Quito", "Ecuador: US talks focus on operations", "Reuters"),
    (26, "Nairobi", "Kenyan cult leader convicted again", "Reuters"),
    (27, "Tehran", "Khamenei urges Basij to broaden reach", "Reuters"),
    (28, "Islamabad", "Pakistan, Saudi, Turkey defence talks", "Reuters"),
    (29, "Paris", "Bardella faces fresh antisemitism claims", "Reuters"),
    (30, "Jerusalem", "Eisenkot settles dispute with left faction", "Reuters"),
    (31, "Hong Kong", "Residents mark year since Wang Fui fire", "Reuters"),
    (32, "Benghazi", "Libya threatens reply after sea-drone deaths", "Reuters"),
    (33, "Cartagena", "Colombia rescues last hostages", "Reuters"),
    (34, "Naypyidaw", "Myanmar rejects parts of ICJ ruling", "Reuters"),
    (35, "Kinshasa", "Ebola cases pass 12,000 in DR Congo", "Reuters"),
    (36, "Brussels", "EU split over €45bn Ukraine loan", "Reuters"),
]

TOP3 = [
    dict(num=1, region="NA", loc="NEW YORK · THANKSGIVING",
         headline="Macy's 100th parade postponed to Saturday",
         summary="A nor'easter with gusts to 65 mph grounds the balloons; "
                 "the centennial march moves to Saturday, 8:30 a.m. (AP)",
         scene=scene_parade),
    dict(num=2, region="SAS", loc="MUMBAI, INDIA · REMEMBRANCE",
         headline="India marks 18 years since 26/11 attacks",
         summary="Candles and a tricolour light up the Gateway of India as "
                 "the city honours the 166 killed in 2008. (ANI)",
         scene=scene_mumbai),
    dict(num=3, region="EU", loc="GENEVA, SWITZERLAND · CHESS",
         headline="Gukesh-Sindarov Game 3 begins, match 1-1",
         summary="Sindarov has White in the third game of the 14-game "
                 "match in Cologny; the first two games were drawn. "
                 "(Chess.com)",
         scene=scene_chess),
]

CARDS = [
    dict(num=4, region="NA", loc="WASHINGTON", kicker="TARIFFS +20%",
         headline="US proposes new tariffs on 14 partners",
         summary="China faces +20%; the EU, Japan and Korea 15% caps. "
                 "(Reuters)",
         scene=scene_tariffs),
    dict(num=5, region="EU", loc="ODESA", kicker="100,000T GRAIN",
         headline="Russia hits two grain ships near Odesa",
         summary="Two foreign cargo ships carrying 100,000+ tonnes are "
                 "hit. (Reuters)",
         scene=scene_ship),
    dict(num=6, region="EU", loc="KRASNODAR", kicker="REFINERY ABLAZE",
         headline="Drone strike sets refinery ablaze",
         summary="Fire breaks out at the Slavyansk ECO plant after a "
                 "drone hit. (Reuters)",
         scene=scene_refinery),
    dict(num=7, region="EU", loc="VIENNA", kicker="BLAME GAME",
         headline="OPEC blames EU for COP31 collapse",
         summary="Al Ghais says producers acted in good faith; the EU "
                 "killed the deal. (Reuters)",
         scene=scene_opec),
    dict(num=8, region="ME", loc="GAZA", kicker="9 KILLED",
         headline="Israeli strikes kill 9 in Gaza overnight",
         summary="Medics say nine die, including a Hamas deputy minister. "
                 "(Reuters)",
         scene=scene_gaza),
    dict(num=9, region="NAF", loc="CAIRO", kicker="31 DEAD",
         headline="Egypt arrests man over tanker fire, 31 dead",
         summary="Police hold a man blamed for the Ring Road inferno. "
                 "(Reuters)",
         scene=scene_tanker),
    dict(num=10, region="SSA", loc="NIGER STATE", kicker="30+ KILLED",
         headline="Militants kill 30, burn homes",
         summary="Residents call it reprisal for Fulani herder killings. "
                 "(Reuters)",
         scene=scene_niger),
    dict(num=11, region="SSA", loc="CAPE TOWN", kicker="CLEARED",
         headline="Court clears Ramaphosa over Phala Phala",
         summary="The court sets aside the panel report on the farm "
                 "theft. (Reuters)",
         scene=scene_court),
    dict(num=12, region="ME", loc="JERUSALEM", kicker="CASE 4000",
         headline="Judges urge drop of Netanyahu bribery charge",
         summary="Judges say a conviction in the bribery case is "
                 "unlikely. (Reuters)",
         scene=scene_scales),
    dict(num=13, region="EU", loc="OSLO", kicker="GROUNDED",
         headline="Norse Atlantic grounds all flights",
         summary="The budget carrier warns it may file for bankruptcy. "
                 "(Reuters)",
         scene=scene_plane),
]

# One-line briefs for stories 14-36; each fits its column at scale 1.
BRIEFS = [
    "14 Washington: birthright order blocked (Reuters)",
    "15 Washington: FCC move on ABC blocked (Reuters)",
    "16 Pyongyang: Kim seeks more tactical nukes (Reuters)",
    "17 Seoul: Korea lifts rate to 3.25% (Reuters)",
    "18 Bangkok: Bangchak refinery shut in fire (Reuters)",
    "19 Jakarta: rain slows rescue of 13 miners (Reuters)",
    "20 Dhaka: garment wage hike spurs protests (Reuters)",
    "21 Washington: Nvidia faces Senate probe (Reuters)",
    "22 Hormuz: Iran claims mine strikes (Reuters)",
    "23 Beirut: Lebanon to open second airport (Reuters)",
    "24 Murmansk: governor held on graft rap (Reuters)",
    "25 Quito: US talks focus on operations (Reuters)",
    "26 Nairobi: cult leader convicted again (Reuters)",
    "27 Tehran: Khamenei urges Basij to grow (Reuters)",
    "28 Islamabad: defence talks with Saudis (Reuters)",
    "29 Paris: Bardella faces fresh claims (Reuters)",
    "30 Jerusalem: Eisenkot settles faction row (Reuters)",
    "31 Hong Kong: year since Wang Fui fire (Reuters)",
    "32 Benghazi: Libya vows reply after deaths (Reuters)",
    "33 Cartagena: last hostages rescued (Reuters)",
    "34 Naypyidaw: Myanmar rejects ICJ ruling (Reuters)",
    "35 Kinshasa: Ebola cases pass 12,000 (Reuters)",
    "36 Brussels: EU split over 45bn-euro loan (Reuters)",
]

STATS = [
    ("100th", "Macy's parade, a century on"),
    ("18", "years since the 26/11 attacks"),
    ("1-1", "Gukesh-Sindarov after Game 2"),
    ("14", "partners face new US tariffs"),
    ("100,000t", "grain on ships hit off Odesa"),
    ("31", "killed in the Cairo tanker fire"),
]

# (region key, story count) in bar order; sums to 36.
REGION_COUNTS = [
    ("NA", 5), ("SA", 2), ("EU", 8), ("ME", 6), ("NAF", 2),
    ("SSA", 4), ("SAS", 3), ("EA", 4), ("SEA", 2),
]

# Hong Kong Observatory bulletin, 22:00 HKT 26 Nov 2026.
WEATHER = [
    ("NEW YORK", "rain", "8/16"),
    ("MUMBAI", "sun", "22/34"),
    ("GENEVA", "cloud", "1/5"),
    ("WASHINGTON", "rain", "7/16"),
    ("CAIRO", "sun", "16/25"),
    ("MOSCOW", "snow", "-4/-2"),
]

# (story number, lon, lat, region) for the map pins.
PINS = [
    (1, -74.0, 40.7, "NA"), (2, 72.9, 19.1, "SAS"), (3, 6.1, 46.2, "EU"),
    (4, -77.0, 38.9, "NA"), (5, 30.7, 46.5, "EU"), (6, 39.0, 45.0, "EU"),
    (7, 16.4, 48.2, "EU"), (8, 34.5, 31.5, "ME"), (9, 31.2, 30.0, "NAF"),
    (10, 5.5, 10.0, "SSA"), (11, 18.4, -33.9, "SSA"),
    (12, 35.2, 31.8, "ME"), (13, 10.7, 59.9, "EU"),
]

# ---------------------------------------------------------------- weather icons

def _icon_sun(p, x, y, s=18, colour=(232, 164, 32)):
    import math
    cx, cy, r = x + s / 2, y + s / 2, s * 0.26
    for a in range(0, 360, 45):
        rad = math.radians(a)
        p.line(int(cx + (r + 2) * math.cos(rad)),
               int(cy + (r + 2) * math.sin(rad)),
               int(cx + (r + 5) * math.cos(rad)),
               int(cy + (r + 5) * math.sin(rad)), colour, 2)
    p.circle(cx, cy, r, colour)


def _icon_cloud(p, x, y, s=18, colour=(120, 128, 138)):
    p.ellipse(x + 1, y + s * 0.38, s * 0.54, s * 0.44, colour)
    p.ellipse(x + s * 0.32, y + s * 0.18, s * 0.53, s * 0.64, colour)
    p.rect(x + 1, y + s * 0.62, s * 0.84, s * 0.22, colour)


def _icon_rain(p, x, y, s=18):
    _icon_cloud(p, x, y, s)
    for dx in (3, 9, 15):
        p.line(x + dx, y + s - 2, x + dx - 2, y + s + 3, (70, 110, 170), 2)


def _icon_snow(p, x, y, s=18):
    _icon_cloud(p, x, y, s, (110, 120, 140))
    for dx in (3, 9, 15):
        p.text(x + dx - 1, y + s - 1, "*", 1, (90, 120, 170))


WEATHER_ICONS = {"sun": _icon_sun, "cloud": _icon_cloud,
                 "rain": _icon_rain, "snow": _icon_snow}

# ---------------------------------------------------------------- world map

LAND_BLOBS = [
    (-100, 49, 36, 15), (-88, 37, 20, 9), (-152, 64, 13, 5.5),
    (-96, 60, 20, 7), (-84, 16, 9, 4.5), (-42, 73, 11, 5.5),
    (-118, 33, 10, 6), (-75, 45, 10, 7), (-105, 24, 8, 6),
    (-61, -10, 11, 13), (-69, -24, 6.5, 13), (-52, -5, 8, 6),
    (14, 50, 17, 8), (16, 62, 11, 6), (-4, 40.5, 6.5, 3.5),
    (-2, 53.5, 2.8, 3.5), (28, 55, 10, 6), (13, 42.5, 3, 5),
    (22, 46, 9, 5),
    (17, 7, 18, 17), (21, -17, 12, 11), (47, -19, 2.8, 5.5),
    (8, 10, 12, 8),
    (60, 52, 32, 11), (105, 50, 38, 12), (140, 55, 25, 10),
    (78, 21, 8.5, 9), (45, 24.5, 9.5, 6.5), (102, 14, 7, 8),
    (108, 32, 15, 9.5), (127, 37, 4, 4), (138, 37, 4.5, 4.5),
    (113, -1.5, 13, 2.8), (100, 7, 3, 5), (90, 24, 8, 6),
    (134, -25, 12.5, 7.5), (146, -28, 7, 6), (172, -42, 2.5, 4),
    (141, -13, 5, 3),
]

MAP_LON = (-180.0, 180.0)
MAP_LAT = (82.0, -58.0)


def _is_land(lon, lat):
    for cx, cy, rx, ry in LAND_BLOBS:
        if ((lon - cx) / rx) ** 2 + ((lat - cy) / ry) ** 2 <= 1.0:
            return True
    return False


def _draw_map(p, mx, my, mw, mh, pins):
    step = 5.4
    cols = int(mw / step)
    rows = int(mh / step)
    for r in range(rows):
        for c in range(cols):
            px = mx + c * step + step / 2
            py = my + r * step + step / 2
            lon = MAP_LON[0] + (px - mx) / mw * (MAP_LON[1] - MAP_LON[0])
            lat = MAP_LAT[0] - (py - my) / mh * (MAP_LAT[0] - MAP_LAT[1])
            if _is_land(lon, lat):
                p.circle(px, py, 1.5, (168, 152, 116))
    for num, lon, lat, region in pins:
        px = mx + (lon - MAP_LON[0]) / (MAP_LON[1] - MAP_LON[0]) * mw
        py = my + (MAP_LAT[0] - lat) / (MAP_LAT[0] - MAP_LAT[1]) * mh
        colour = REGION_COLOURS[region]
        rad = 8 if num >= 10 else 7
        p.circle(px, py, rad, colour, outline=PAPER)
        label = str(num)
        p.text(px - text_width(label, 1) // 2, py - 4, label, 1,
               (255, 255, 255))


# ---------------------------------------------------------------- page assembly

def _draw_top_panel(p, x, y, w, story):
    story["scene"](p, x, y, w, 130)
    ty = y + 136
    p.text(x, ty, str(story["num"]), 1, RED)
    p.text(x + 14, ty + 1, story["loc"], 1, RED)
    p.wrapped(x, ty + 12, story["headline"], 2, INK, w, 16, max_lines=3)
    p.wrapped(x, ty + 62, story["summary"], 1, SOFT, w, 9, max_lines=3)


def _draw_card(p, x, y, w, story):
    story["scene"](p, x, y, w, 54)
    _kicker(p, x + 4, y + 4, story["kicker"])
    num = str(story["num"])
    nw = text_width(num, 1) + 9
    p.rect(x + w - nw - 3, y + 3, nw, 16, PAPER)
    p.text(x + w - nw + 1, y + 6, num, 1, INK)
    ty = y + 58
    p.text(x, ty, story["loc"], 1, RED)
    p.wrapped(x, ty + 11, story["headline"], 2, INK, w, 16, max_lines=2)
    p.wrapped(x, ty + 44, story["summary"], 1, SOFT, w, 9, max_lines=2)


def build_page():
    p = Page(PAGE_W, PAGE_H, CREAM)

    # masthead band
    p.rect(0, 0, PAGE_W, 26, NAVY)
    p.text(EDGE, 9, "THE WORLD IN ONE DAY", 1, PAPER)
    right = "36 STORIES - 9 REGIONS - EVERY ONE DATED THURSDAY 26 NOVEMBER 2026"
    p.text_right(PAGE_W - EDGE, 9, right, 1, GOLD)

    # giant date + red sub-headline
    p.text(EDGE, 34, "Thursday 26 November 2026", 6, INK)
    p.text(EDGE, 86,
           "Macy's 100th parade postponed - India marks 18 years since "
           "26/11 - Chess Game 3",
           2, RED)

    # stat strip
    p.hline(EDGE, PAGE_W - EDGE, 108, RULE)
    col_w = INNER_W / 6
    for i, (big, label) in enumerate(STATS):
        cx = EDGE + i * col_w
        p.text(cx + 2, 114, big, 3, RED)
        p.wrapped(cx + 2, 142, label, 1, SOFT, col_w - 10, 9, max_lines=2)
        if i:
            p.vline(cx, 114, 164, RULE)
    p.hline(EDGE, PAGE_W - EDGE, 168, RULE)

    # regional count bar (widths proportional to story counts)
    bx = EDGE
    by = 174
    for key, n in REGION_COUNTS:
        seg_w = INNER_W * n / 36.0
        p.rect(bx, by, seg_w, 21, REGION_COLOURS[key])
        label = "%s %d" % (REGION_NAMES[key], n)
        if text_width(label, 1) < seg_w - 4:
            p.text(bx + (seg_w - text_width(label, 1)) / 2, by + 7, label,
                   1, (255, 255, 255))
        bx += seg_w

    # weather strip
    wy = 201
    p.rect(EDGE, wy, INNER_W, 30, PAPER)
    p.hline(EDGE, PAGE_W - EDGE, wy, RULE)
    p.hline(EDGE, PAGE_W - EDGE, wy + 29, RULE)
    p.vline(EDGE, wy, wy + 29, RULE)
    p.vline(PAGE_W - EDGE, wy, wy + 29, RULE)
    p.text(EDGE + 8, wy + 5, "THURSDAY WEATHER", 1, RED)
    p.text(EDGE + 8, wy + 17, "Forecast, high/low", 1, GREY)
    wx = EDGE + 118
    cell = (INNER_W - 118) / len(WEATHER)
    for i, (city, icon, temps) in enumerate(WEATHER):
        cx = wx + i * cell
        WEATHER_ICONS[icon](p, int(cx + 2), wy + 6, 18)
        p.text(cx + 24, wy + 5, city, 1, INK)
        p.text(cx + 24, wy + 17, temps + " C", 1, SOFT)

    # top three stories
    gap = 8
    pw = (INNER_W - 2 * gap) / 3
    for i, story in enumerate(TOP3):
        _draw_top_panel(p, int(EDGE + i * (pw + gap)), 244, int(pw), story)

    # cards 4-13, five across, two rows
    cgap = 6
    cw = (INNER_W - 4 * cgap) / 5
    for i, story in enumerate(CARDS):
        row, col = divmod(i, 5)
        _draw_card(p, int(EDGE + col * (cw + cgap)), 478 + row * 126,
                   int(cw), story)

    # bottom section: map left, briefs right
    p.hline(EDGE, PAGE_W - EDGE, 730, RULE)
    p.text(EDGE, 736, "WHERE IT HAPPENED", 1, INK)
    p.text(EDGE + 128, 738, "pins match story numbers", 1, GREY)
    _draw_map(p, EDGE, 754, 336, 170, PINS)
    bx = 372
    p.text(bx, 736, "ALSO ON THURSDAY 26 NOVEMBER - 23 MORE STORIES", 1, INK)
    left = BRIEFS[:12]
    right = BRIEFS[12:]
    cy = 754
    for line in left:
        p.text(bx, cy, line, 1, SOFT)
        cy += 13
    cy = 754
    for line in right:
        p.text(bx + 328, cy, line, 1, SOFT)
        cy += 13

    # date check box
    p.rect(EDGE, 934, INNER_W, 2, RED)
    p.rect(EDGE, 974, INNER_W, 2, RED)
    p.rect(EDGE, 934, 2, 42, RED)
    p.rect(PAGE_W - EDGE - 2, 934, 2, 42, RED)
    p.text(EDGE + 8, 940, "DATE CHECK", 1, RED)
    check = ("Wires read up to 07:30 UTC, Friday 27 November 2026; every story "
             "was reported or still developing on 26 November in at least one "
             "time zone. Left out as other days' news: COP31 talks (22 Nov), "
             "Peru quake (20 Nov), Shenzhen summit (19 Nov), Shenzhou-24 (25 Nov).")
    p.wrapped(EDGE + 8, 954, check, 1, SOFT, INNER_W - 16, 9, max_lines=2)

    # footer
    p.text(EDGE, 982,
           "Sources: Reuters, AP, ANI, Chess.com, Hong Kong Observatory. "
           "Every story names its outlet. Pictures and map: original, drawn "
           "in code.",
           1, GREY)
    p.text(EDGE, 996, "THE WORLD IN ONE DAY", 1, INK)
    tail = "THURSDAY 26 NOVEMBER 2026 - ONE PAGE"
    p.text_right(PAGE_W - EDGE, 996, tail, 1, INK)
    return p


def main():
    page = build_page()
    blob = encode_png(page)
    if len(blob) > 1024 * 1024:
        print("main.py: entry.png is %d bytes, over the 1 MiB limit"
              % len(blob), file=sys.stderr)
        return 1

    here = os.path.dirname(os.path.abspath(__file__))
    local = os.path.join(here, "entry.png")
    with open(local, "wb") as handle:
        handle.write(blob)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "entry.png"), "wb") as handle:
            handle.write(blob)
    except OSError as problem:
        print("main.py: could not write %s: %s" % (out_dir, problem),
              file=sys.stderr)
        return 1

    print("main.py: entry.png rendered (1024x1024, %d bytes, %d stories)"
          % (len(blob), len(STORIES)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
