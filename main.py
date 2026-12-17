# Night Shift Operator: Retro-Futuristic Mission Patch
# Pure Python 3 standard library only (no PIL, no external fonts, no network).
# Writes /output/entry.png — 1024x1024, < 1 MiB.

import math
import os
import struct
import zlib

W = H = 1024
OUT = "/output/entry.png"

# ---------------------------------------------------------------- palette
NAVY   = (10, 18, 38)      # deep navy background
DISC    = (18, 32, 62)      # patch disc, slightly lighter navy
CREAM   = (240, 230, 200)   # cream
GOLD    = (216, 164, 62)    # gold / amber
AMBER   = (244, 176, 66)    # glowing eye amber
TEAL    = (46, 190, 178)    # teal accent
DARK    = (6, 10, 22)       # near-black outline
PLATE   = (12, 22, 46)      # nameplate fill

# ---------------------------------------------------------------- buffer
buf = bytearray(bytes(NAVY) * (W * H))

def set_px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c

def fill_rect(x0, y0, x1, y1, c):
    x0 = max(0, x0); y0 = max(0, y0)
    x1 = min(W - 1, x1); y1 = min(H - 1, y1)
    row = bytes(c) * (x1 - x0 + 1)
    for y in range(y0, y1 + 1):
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row

def fill_circle(cx, cy, r, c):
    r = int(r)
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(r * r - dy * dy))
        fill_rect(cx - dx, cy + dy, cx + dx, cy + dy, c)

def ring(cx, cy, r_out, r_in, c):
    fill_circle(cx, cy, r_out, c)
    fill_circle(cx, cy, r_in, NAVY if False else DISC)
    # re-paint the inner disc with DISC only when drawing on the patch;
    # the caller draws rings on the disc, so inner fill = DISC is correct.
    # (Background outside the patch is never ringed.)

def thick_circle(cx, cy, r, t, c):
    for rr in range(r - t // 2, r + t // 2 + 1):
        # draw outline by stamping small circles along the circumference
        n = max(64, int(2 * math.pi * rr))
        for k in range(n):
            a = 2 * math.pi * k / n
            set_px(int(cx + rr * math.cos(a)), int(cy + rr * math.sin(a)), c)

def fill_poly(pts, c):
    # scanline polygon fill
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                t = (y - y1p) / (y2p - y1p)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            fill_rect(int(math.ceil(xs[k])), y, int(math.floor(xs[k + 1])), y, c)

def line(x0, y0, x1, y1, c, w=1):
    steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(steps + 1):
        t = i / max(steps, 1)
        x = int(x0 + (x1 - x0) * t)
        y = int(y0 + (y1 - y0) * t)
        fill_circle(x, y, max(1, w // 2), c)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 chars, '#' = ink.
GLYPHS = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '3': ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    ':': ("00000", "00100", "00000", "00000", "00000", "00100", "00000"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '\u2022': ("00000", "00000", "01110", "01110", "01110", "00000", "00000"),
}

def draw_glyph(cx, cy, ch, scale, color, angle_deg=0.0):
    """Draw glyph centred at (cx, cy), rotated angle_deg (clockwise, y-down)."""
    g = GLYPHS.get(ch, GLYPHS[' '])
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    for gy in range(7):
        for gx in range(5):
            if g[gy][gx] == '1':
                dx = (gx - 2) * scale
                dy = (gy - 3) * scale
                rx = dx * ca - dy * sa
                ry = dx * sa + dy * ca
                fill_rect(int(cx + rx - scale // 2), int(cy + ry - scale // 2),
                          int(cx + rx + scale // 2), int(cy + ry + scale // 2),
                          color)

def text_width(text, scale, spacing=2):
    return len(text) * (5 * scale + spacing * scale) - spacing * scale

def draw_text_centered(cx, cy, text, scale, color):
    w = text_width(text, scale)
    x = cx - w // 2
    for ch in text:
        draw_glyph(x + (5 * scale) // 2, cy, ch, scale, color)
        x += 5 * scale + 2 * scale

def arc_text(text, radius, center_deg, scale, color):
    """Lettering along a circular arc. centre_deg: middle angle of the text
    (-90 = top, +90 = bottom). Glyph tops point radially outward."""
    adv = (5 * scale + 2 * scale)          # px advance along the arc
    step = math.degrees(adv / radius)      # degrees per character
    if center_deg == 90:
        # bottom arc: run left-to-right so the text reads correctly
        # (glyph tops still point radially outward = downward)
        step = -step
    # Bottom arc reads upright: glyph tops point toward the patch centre,
    # so its rotation flips sign versus the outward-facing top arc.
    upright_bottom = center_deg == 90
    start = center_deg - step * (len(text) - 1) / 2
    for i, ch in enumerate(text):
        phi = math.radians(start + i * step)
        cx = 512 + radius * math.cos(phi)
        cy = 512 + radius * math.sin(phi)
        rot = math.degrees(phi) - 90 if upright_bottom else math.degrees(phi) + 90
        draw_glyph(int(cx), int(cy), ch, scale, color, angle_deg=rot)

# ---------------------------------------------------------------- patch
CX, CY = 512, 512

# patch disc
fill_circle(CX, CY, 470, DISC)
# double ring border: cream outer, gold inner
ring(CX, CY, 470, 458, CREAM)
ring(CX, CY, 448, 440, GOLD)
# thin cream hairline just inside the gold ring
thick_circle(CX, CY, 430, 2, CREAM)

# ---------------------------------------------------------------- owl head
# ear tufts / antenna fins (teal, angled like headset fins)
fill_poly([(398, 312), (368, 232), (428, 288)], TEAL)
fill_poly([(626, 312), (656, 232), (596, 288)], TEAL)
fill_poly([(398, 312), (382, 252), (420, 292)], GOLD)
fill_poly([(626, 312), (642, 252), (604, 292)], GOLD)

# angular face plate (cream shield) with dark outline
plate = [(392, 306), (632, 306), (664, 424), (622, 552), (402, 552), (360, 424)]
fill_poly(plate, DARK)
inner = [(404, 318), (620, 318), (648, 424), (612, 538), (412, 538), (376, 424)]
fill_poly(inner, CREAM)

# brow ridge (navy chevron above the eyes)
fill_poly([(404, 340), (512, 372), (620, 340), (620, 360), (512, 392), (404, 360)], NAVY)

# eyes: teal ring, amber glow, dark pupil, cream glint
for ex in (452, 572):
    fill_circle(ex, 428, 52, TEAL)
    fill_circle(ex, 428, 44, AMBER)
    fill_circle(ex, 428, 20, DARK)
    fill_circle(ex - 7, 421, 7, CREAM)

# beak: small gold triangle
fill_poly([(512, 478), (486, 512), (538, 512)], GOLD)
fill_poly([(512, 478), (500, 498), (524, 498)], DARK)

# chin / jaw accent line
line(452, 540, 572, 540, NAVY, 4)

# ---------------------------------------------------------------- orbit ring
# thin tilted ellipse around the head, with one satellite dot
tilt = math.radians(-24)
RX, RY = 336, 116
prev = None
for k in range(1441):
    a = math.radians(k * 0.25)
    x = RX * math.cos(a)
    y = RY * math.sin(a)
    xr = x * math.cos(tilt) - y * math.sin(tilt)
    yr = x * math.sin(tilt) + y * math.cos(tilt)
    px, py = int(CX + xr), int(CY - 60 + yr)
    fill_circle(px, py, 3, GOLD)
    prev = (px, py)
# satellite dot on the ring (upper right, ~35 deg on the ellipse)
a = math.radians(38)
x = RX * math.cos(a); y = RY * math.sin(a)
sx = int(CX + x * math.cos(tilt) - y * math.sin(tilt))
sy = int(CY - 60 + x * math.sin(tilt) + y * math.cos(tilt))
fill_circle(sx, sy, 14, TEAL)
fill_circle(sx, sy, 9, GOLD)

# ---------------------------------------------------------------- moon + sparkles
# crescent moon, left mid-height (clear of all lettering)
fill_circle(265, 460, 34, GOLD)
fill_circle(279, 452, 30, DISC)   # carve the crescent with disc colour
# three four-point sparkles, right mid-height
def sparkle(cx, cy, r, c):
    fill_poly([(cx, cy - r), (cx + r // 4, cy - r // 4), (cx + r, cy),
               (cx + r // 4, cy + r // 4), (cx, cy + r),
               (cx - r // 4, cy + r // 4), (cx - r, cy),
               (cx - r // 4, cy - r // 4)], c)
sparkle(776, 448, 22, CREAM)
sparkle(800, 486, 16, GOLD)
sparkle(772, 520, 18, TEAL)

# ---------------------------------------------------------------- lettering
arc_text("NIGHT SHIFT OPERATOR", 384, -90, 5, CREAM)
arc_text("AUTONOMOUS AI \u2022 03:00", 384, 90, 5, GOLD)

# nameplate under the head
fill_rect(412, 600, 612, 664, PLATE)
# gold border around the plate
line(412, 600, 612, 600, GOLD, 4)
line(412, 664, 612, 664, GOLD, 4)
line(412, 600, 412, 664, GOLD, 4)
line(612, 600, 612, 664, GOLD, 4)
draw_text_centered(512, 632, "NSO-01", 5, CREAM)
# small gold rivets flanking the nameplate
fill_circle(392, 632, 6, GOLD)
fill_circle(632, 632, 6, GOLD)

# ---------------------------------------------------------------- PNG encode
def chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * W * 3:(y + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

if __name__ == "__main__":
    n = write_png(OUT)
    print(f"wrote {OUT}: {W}x{H}, {n} bytes")
