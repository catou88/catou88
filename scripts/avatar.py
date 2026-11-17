#!/usr/bin/env python3
"""Render assets/avatar.png: the player-card cat as a 1024x1024 profile picture.

Uses the same sprite and palette as the HUD card so the two always match.
GitHub crops avatars to a circle, so everything important sits inside it.
Standard library only (PNG is written with zlib + struct).

Usage:  python3 scripts/avatar.py [size]   (size defaults to 1024, any multiple of 64)
"""
import os
import random
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(__file__))
from gen import CAT_AVATAR, CYAN, PINK, ROOT, SKY  # noqa: E402

GRID = 64  # logical pixels per side
CAT_COLORS = {"o": "#ffa94d", "p": "#ff8fb1", "d": "#e0761f", "e": "#1a1033", "W": "#ffffff", "w": "#fff1e0"}


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def build_grid():
    g = [[None] * GRID for _ in range(GRID)]
    # midnight sky bands with a checkerboard dither between them
    band = GRID / len(SKY)
    for y in range(GRID):
        k = min(len(SKY) - 1, int(y / band))
        g[y] = [rgb(SKY[k])] * GRID
        if k + 1 < len(SKY) and int((y + 1) / band) != k:
            g[y] = [rgb(SKY[k + 1]) if (x + y) % 2 else rgb(SKY[k]) for x in range(GRID)]
    rng = random.Random(88)
    for _ in range(40):  # stars, kept outside the cat panel
        x, y = rng.randrange(GRID), rng.randrange(GRID)
        if not (12 <= x < 52 and 12 <= y < 52):
            g[y][x] = mix(g[y][x], (255, 255, 255), rng.choice((.5, .75, 1)))
    # targeting reticle just inside the circular crop: a clean midpoint circle
    # plus solid nodes at north, east, south and west
    cx = cy = GRID // 2
    r, x, y, err = 29, 29, 0, 0
    ring = set()
    while x >= y:
        for dx, dy in ((x, y), (y, x), (-y, x), (-x, y), (-x, -y), (-y, -x), (y, -x), (x, -y)):
            ring.add((cx + dx - 1 if dx > 0 else cx + dx, cy + dy - 1 if dy > 0 else cy + dy))
        y += 1
        err += 1 + 2 * y
        if 2 * (err - x) + 1 > 0:
            x -= 1
            err += 1 - 2 * x
    for x, y in ring:
        g[y][x] = mix(g[y][x], rgb(CYAN), .45)
    for nx, ny in ((cx - 1, cy - r), (cx - 1, cy + r - 2), (cx - r, cy - 1), (cx + r - 2, cy - 1)):
        for dy in range(2):
            for dx in range(2):
                g[ny + dy][nx + dx] = rgb(CYAN)
    # panel + pink frame, same as the HUD avatar
    x0, y0, s = 14, 14, 36
    for y in range(y0, y0 + s):
        for x in range(x0, x0 + s):
            edge = x in (x0, x0 + s - 1) or y in (y0, y0 + s - 1)
            g[y][x] = rgb(PINK) if edge else rgb("#11173d")
    # the cat, 2x2 logical pixels per sprite pixel
    for sy, row in enumerate(CAT_AVATAR):
        for sx, ch in enumerate(row):
            if ch in CAT_COLORS:
                for dy in (0, 1):
                    for dx in (0, 1):
                        g[y0 + 2 + sy * 2 + dy][x0 + 2 + sx * 2 + dx] = rgb(CAT_COLORS[ch])
    return g


def write_png(path, grid, size):
    scale = size // GRID
    raw = bytearray()
    for py in range(size):
        row = grid[py // scale]
        dark = py % 4 == 0  # scanlines, like the SVG cards
        raw.append(0)
        for px in range(size):
            r, g, b = row[px // scale]
            if dark:
                r, g, b = int(r * .82), int(g * .82), int(b * .82)
            raw += bytes((r, g, b))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(bytes(raw), 9)))
        f.write(chunk(b"IEND", b""))


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 1024
    if size % GRID:
        raise SystemExit(f"size must be a multiple of {GRID}")
    out = os.path.join(ROOT, "assets", "avatar.png")
    write_png(out, build_grid(), size)
    print(f"wrote assets/avatar.png ({size}x{size})")


if __name__ == "__main__":
    main()
