"""Draws the arcade's hit flashes and its default hitmarker.

Run: PYTHONPATH=E:/tmp/pylibs python tools/make_hitfx.py (Pillow and numpy).

  sprites/CRITA0-CRITR0.png   csh_visual_SharpBlueFlash (csh_classes/visuals.txt): 18 frames, 128x64, grAb 64,32.
                              A blue-white flash, a shock ring and a horizontal streak that thins to a line.
  sprites/BCKSA0-BCKSL0.png   csh_visual_RoundBlueRedFlash: 12 frames, 128x128, grAb 64,64. A hot spark, a
                              ragged white burst fringed magenta and cyan, then rays that fade to violet.
  graphics/HITMARKR.png       CSH_Effect_Hitmarker (csh_classes/feedback.txt): 40x40, four dark red ticks with a
                              drop shadow; a kill tints it at draw time.

Both actors draw with RenderStyle Add, so alpha carries the brightness. Seeded, so rebuilds are byte-identical.
"""
import os
import struct

import numpy as np
from PIL import Image
from PIL.PngImagePlugin import PngInfo

HERE = os.path.dirname(os.path.abspath(__file__))
SPRITES = os.path.join(HERE, "..", "sprites")
GRAPHICS = os.path.join(HERE, "..", "graphics")
RNG = np.random.default_rng(0xC417)


def save(path, rgb, alpha, grab=None):
    img = np.dstack([np.clip(rgb, 0, 1), np.clip(alpha, 0, 1)[..., None]])
    info = PngInfo()
    if grab:
        info.add(b"grAb", struct.pack(">ii", *grab))
    Image.fromarray((img * 255 + 0.5).astype(np.uint8), "RGBA").save(path, optimize=True, pnginfo=info)


def ramp(stops, t):
    """Color at t in 0..1 along (position, (r, g, b)) stops, per pixel."""
    t = np.clip(t, 0, 1)
    out = np.zeros(t.shape + (3,))
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (t >= p0) & (t <= p1)
        f = ((t - p0) / max(p1 - p0, 1e-6))[m][:, None]
        out[m] = np.array(c0) * (1 - f) + np.array(c1) * f
    return out


ICE = [(0.0, (0.05, 0.16, 0.55)), (0.45, (0.35, 0.72, 1.0)), (0.8, (0.82, 0.94, 1.0)), (1.0, (1, 1, 1))]


def crit():
    """18 frames: 0-2 the flash swells, 3-8 a ring opens around a growing streak, 9-17 the streak thins out."""
    h, w = 64, 128
    y, x = np.mgrid[0:h, 0:w].astype(float)
    dx, dy = x - 64, y - 32
    r = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    wobble = sum(RNG.normal(0, 0.25) * np.cos(k * ang + RNG.uniform(0, 6.28)) for k in range(4, 13))
    for i in range(18):
        t = i / 17.0
        core_r = 10 + 14 * np.sin(min(i / 4.0, 1.0) * np.pi / 2) - 18 * max(0.0, (i - 4) / 13.0)
        core = np.exp(-(dx ** 2 / (1.6 * max(core_r, 1.5) ** 2) + dy ** 2 / max(core_r, 1.5) ** 2)) \
            * (1.4 if i < 4 else max(0.0, 1.3 - 0.13 * i))
        ring_t = (i - 2) / 7.0
        ring = np.zeros_like(r)
        if 0 <= ring_t <= 1:
            rad = 8 + 22 * ring_t
            ring = np.exp(-((r - rad - wobble) ** 2) / (2 * (2.2 - 1.4 * ring_t) ** 2)) * (1 - ring_t) ** 1.3
        half = 22 + 40 * min(1.0, i / 7.0)
        thick = 4.2 * (1 - t) ** 1.4 + 0.6
        streak = np.exp(-(dy ** 2) / (2 * thick ** 2)) * np.clip(1 - np.abs(dx) / half, 0, 1) ** 1.6 \
            * (1.3 - 1.25 * t)
        v = np.clip(core + 0.9 * ring + streak, 0, None)
        v = v * min(1.0, 1.25 - t) if i >= 13 else v
        save(os.path.join(SPRITES, "CRIT%s0.png" % "ABCDEFGHIJKLMNOPQR"[i]),
             ramp(ICE, v), np.clip(v * 1.15, 0, 1), (64, 32))


def bcks():
    """12 frames: 0 a hot spark, 1-4 a ragged burst with a cyan-magenta fringe, 5-11 rays fading to violet."""
    n = 128
    y, x = np.mgrid[0:n, 0:n].astype(float)
    dx, dy = x - 64, y - 64
    r = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    edge = sum(RNG.normal(0, 1) * np.cos(k * ang + RNG.uniform(0, 6.28)) / k ** 0.6 for k in range(5, 23))
    rays = [(RNG.uniform(-np.pi, np.pi), RNG.uniform(0.55, 1.0), RNG.uniform(0.02, 0.05), k % 3)
            for k in range(30)]
    tints = [np.array((0.45, 0.95, 1.0)), np.array((1.0, 0.45, 0.95)), np.array((0.62, 0.5, 1.0))]
    for i in range(12):
        rgb = np.zeros((n, n, 3))
        if i == 0:
            v = np.exp(-(r ** 2) / (2 * 7.0 ** 2)) * 1.4
            rgb = ramp([(0, (0.5, 0.12, 0.0)), (0.6, (1.0, 0.55, 0.1)), (1, (1, 0.95, 0.7))], v)
            save(os.path.join(SPRITES, "BCKSA0.png"), rgb, v, (64, 64))
            continue
        burst_t = min(1.0, i / 4.0)
        rad = 12 + 20 * burst_t + edge * (1.5 + 2.5 * burst_t)
        fade = 1.0 if i <= 4 else max(0.0, 1 - (i - 4) / 6.0)
        # Blue reaches past the core everywhere, red and green take turns around the rim: magenta, then cyan.
        swap = 2.2 * np.cos(3 * ang + 0.7)
        for c, shift in enumerate((swap, -swap, 2.2)):
            rgb[..., c] = 1 / (1 + np.exp((r - rad - shift) / 1.6)) * fade ** 1.6 * (1.0 if i <= 5 else 0.6)
        if i >= 4:
            reach = 26 + 34 * min(1.0, (i - 4) / 5.0)
            for a, length, width, tint in rays:
                d = np.angle(np.exp(1j * (ang - a)))
                beam = np.exp(-(d ** 2) / (2 * width ** 2)) * np.clip(1 - r / (reach * length), 0, 1) \
                    * np.clip(r / 10.0, 0, 1)
                rgb += beam[..., None] * tints[tint] * max(0.0, 1.1 - (i - 4) / 7.0)
        v = rgb.max(axis=2)
        save(os.path.join(SPRITES, "BCKS%s0.png" % "ABCDEFGHIJKL"[i]),
             np.clip(rgb / np.maximum(v, 1e-6)[..., None] * np.clip(v, 0, 1)[..., None] ** 0.8, 0, 1),
             np.clip(v * 1.1, 0, 1), (64, 64))


def hitmarker():
    """Four ticks on the diagonals, 5 to 22 px from the center, 3 px wide, over a shadow 1 px down-right."""
    ss, size = 4, 40
    y, x = (np.mgrid[0:size * ss, 0:size * ss].astype(float) + 0.5) / ss - size / 2

    def ticks(ox, oy):
        u, v = (x - ox + y - oy) / np.sqrt(2), (x - ox - (y - oy)) / np.sqrt(2)
        out = np.zeros_like(x)
        for a, b in ((u, v), (v, u)):
            seg = (np.abs(a) >= 5) & (np.abs(a) <= 22) & (np.abs(b) <= 1.5)
            out = np.maximum(out, seg.astype(float))
        return out

    def down(a):
        return a.reshape(size, ss, size, ss).mean(axis=(1, 3))

    tick, shadow = down(ticks(0, 0)), down(ticks(1, 1))
    alpha = np.clip(tick + shadow * 0.7 * (1 - tick), 0, 1)
    red = np.where(alpha > 0, tick / np.maximum(alpha, 1e-6), 0) * 0.5
    rgb = np.dstack([red, np.zeros_like(red), np.zeros_like(red)])
    save(os.path.join(GRAPHICS, "HITMARKR.png"), rgb, alpha)


if __name__ == "__main__":
    crit()
    bcks()
    hitmarker()
    print("CRIT 18, BCKS 12 and HITMARKR written")
