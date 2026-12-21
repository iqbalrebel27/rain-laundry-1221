#!/usr/bin/env python3
"""One image: rain starts the second the laundry goes out.
Stdlib-only PNG renderer (zlib/struct). Deterministic.
Scene: sunny left / storm right, diagonal clothesline of bright fresh
laundry, one huge first raindrop, owner staring up in realization.
"""
import os, struct, zlib, math

W, H = 1600, 1200
SS = 2  # supersample factor for smooth edges
CW, CH = W * SS, H * SS

def C(hexs):
    return tuple(int(hexs[i:i+2], 16) for i in (1, 3, 5))

INK    = C("#17263F")
SKY_L  = C("#8ED8F2")
SKY_R  = C("#3D5A80")
SUN    = C("#FFC93C")
CLOUD  = C("#5B6B82")
CLOUD2 = C("#46586E")
GRASS  = C("#58B368")
GRASS2 = C("#3E9455")
DROP   = C("#1E9BE0")
DROP_D = C("#0B6FA8")
WHITE  = C("#FFFFFF")
SKIN   = C("#F2B183")
HAIR   = C("#2B2118")
RED    = C("#EF476F")
TEAL   = C("#06B6A4")
YELLOW = C("#FFD166")
ORANGE = C("#F4842C")
PURPLE = C("#7B5EA7")
PINK   = C("#FF9FB2")

class Canvas:
    def __init__(self):
        self.px = bytearray(CW * CH * 3)
    def set(self, x, y, col):
        if 0 <= x < CW and 0 <= y < CH:
            i = (y * CW + x) * 3
            self.px[i:i+3] = bytes(col)
    def hline(self, x0, x1, y, col):
        if y < 0 or y >= CH:
            return
        x0 = max(0, int(x0)); x1 = min(CW - 1, int(x1))
        if x1 < x0:
            return
        row = bytes(col) * (x1 - x0 + 1)
        i = (y * CW + x0) * 3
        self.px[i:i + len(row)] = row
    def rect(self, x, y, w, h, col):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.hline(x * SS, (x + w) * SS - 1, yy, col)
    def poly(self, pts, col):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(max(0, int(min(ys))), min(CH - 1, int(max(ys)) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.hline(xs[i], xs[i + 1], yy, col)
    def ellipse(self, cx, cy, rx, ry, col):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(max(0, int(cy - ry)), min(CH - 1, int(cy + ry) + 1)):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.hline(cx - dx, cx + dx, yy, col)
    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)
    def line(self, x0, y0, x1, y1, width, col):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, col)
    def stroke_poly(self, pts, width, col):
        for i in range(len(pts)):
            x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % len(pts)]
            self.line(x0, y0, x1, y1, width, col)
    def arc(self, cx, cy, rx, ry, a0, a1, width, col):
        steps = 90
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, col)
            prev = p
    def downsample(self):
        out = bytearray(W * H * 3)
        for y in range(H):
            for x in range(W):
                r = g = b = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * CW + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        r += self.px[i]; g += self.px[i + 1]; b += self.px[i + 2]
                o = (y * W + x) * 3
                n = SS * SS
                out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
        return out

def shirt(cv, x, y, w, h, col, stripe=None):
    """T-shirt hanging from line point (x,y) top-left of body."""
    s = w * 0.28
    pts = [(x + s, y), (x + w - s, y), (x + w, y + h * 0.30),
           (x + w - s * 0.7, y + h * 0.42), (x + w - s, y + h),
           (x + s, y + h), (x + s * 0.7, y + h * 0.42),
           (x, y + h * 0.30)]
    cv.poly(pts, col)
    cv.stroke_poly(pts, 9, INK)
    cv.arc(x + w / 2, y + 2, w * 0.16, h * 0.13, 15, 165, 8, INK)
    if stripe:
        cv.rect(x + s + 4, y + h * 0.62, w - 2 * s - 8, h * 0.14, stripe)

def pants(cv, x, y, w, h, col):
    pts = [(x, y), (x + w, y), (x + w - 6, y + h), (x + w * 0.56, y + h),
           (x + w / 2, y + h * 0.42), (x + w * 0.44, y + h), (x + 6, y + h)]
    cv.poly(pts, col)
    cv.stroke_poly(pts, 9, INK)
    cv.line(x + 4, y + h * 0.16, x + w - 4, y + h * 0.16, 7, INK)

def dress(cv, x, y, w, h, col):
    pts = [(x + w * 0.24, y), (x + w * 0.76, y), (x + w * 0.66, y + h * 0.36),
           (x + w, y + h), (x, y + h), (x + w * 0.34, y + h * 0.36)]
    cv.poly(pts, col)
    cv.stroke_poly(pts, 9, INK)
    cv.arc(x + w / 2, y + 2, w * 0.17, h * 0.11, 15, 165, 8, INK)
    cv.line(x + w * 0.33, y + h * 0.36, x + w * 0.67, y + h * 0.36, 14, ORANGE)
    for fx, fy in [(0.38, 0.62), (0.60, 0.78), (0.50, 0.50)]:
        cv.circle(x + w * fx, y + h * fy, 13, WHITE)
        cv.circle(x + w * fx, y + h * fy, 6, ORANGE)

def sheet(cv, x, y, w, h, col):
    pts = [(x, y), (x + w, y), (x + w - 14, y + h), (x + w * 0.66, y + h - 26),
           (x + w * 0.34, y + h), (x + 12, y + h - 22)]
    cv.poly(pts, col)
    cv.stroke_poly(pts, 9, INK)
    cv.line(x + w * 0.34, y + 10, x + w * 0.34, y + h - 30, 6, C("#C9D6E4"))
    cv.line(x + w * 0.66, y + 10, x + w * 0.66, y + h - 36, 6, C("#C9D6E4"))

def sock(cv, x, y, col):
    pts = [(x, y), (x + 52, y), (x + 52, y + 86), (x + 92, y + 118),
           (x + 88, y + 158), (x + 40, y + 158), (x, y + 122)]
    cv.poly(pts, col)
    cv.stroke_poly(pts, 8, INK)
    cv.rect(x + 3, y + 16, 46, 16, WHITE)

def sparkle(cv, cx, cy, r, col=WHITE):
    cv.poly([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
             (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
             (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
             (cx - r * 0.22, cy - r * 0.22)], col)

def drop(cv, cx, cy, w, h):
    """Huge teardrop: pointed top, round bottom."""
    pts = []
    for i in range(121):
        t = i / 120 * 2 * math.pi
        # teardrop param
        x = math.sin(t) * (math.sin(t / 2) ** 3)
        y = -math.cos(t)
        pts.append((cx + x * w * 0.62, cy + y * h / 2))
    cv.poly(pts, DROP)
    cv.stroke_poly(pts[::3], 10, DROP_D)
    cv.ellipse(cx - w * 0.18, cy + h * 0.16, w * 0.11, h * 0.17, WHITE)
    cv.circle(cx + w * 0.16, cy + h * 0.30, w * 0.055, WHITE)

def render():
    cv = Canvas()
    # --- sky: sunny left, storm right, hard diagonal split ---
    cv.rect(0, 0, W, H, SKY_L)
    cv.poly([(880, 0), (W, 0), (W, 940), (640, 940)], SKY_R)
    # sun, top-left, shocked
    for a in range(0, 360, 30):
        r0, r1 = 118, 158
        cv.line(215 + r0 * math.cos(math.radians(a)), 205 + r0 * math.sin(math.radians(a)),
                215 + r1 * math.cos(math.radians(a)), 205 + r1 * math.sin(math.radians(a)), 20, SUN)
    cv.circle(215, 205, 112, SUN)
    cv.arc(215, 205, 112, 112, 0, 360, 9, INK)
    cv.circle(178, 185, 15, INK); cv.circle(252, 185, 15, INK)
    cv.circle(183, 179, 5, WHITE); cv.circle(257, 179, 5, WHITE)
    cv.ellipse(215, 248, 20, 26, INK)          # sun mouth: O
    cv.line(152, 148, 196, 132, 11, INK)       # raised brows
    cv.line(234, 132, 278, 148, 11, INK)
    # storm cloud top-right, looming over the line
    for cx, cy, r in [(1080, 150, 150), (1260, 105, 185), (1440, 150, 160),
                       (1180, 205, 140), (1370, 210, 150)]:
        cv.circle(cx, cy, r, CLOUD)
    cv.rect(960, 150, 640, 130, CLOUD)
    for cx, cy, r in [(1150, 235, 95), (1330, 250, 105), (1490, 230, 90)]:
        cv.circle(cx, cy, r, CLOUD2)
    # small rain streaks only under cloud (the storm arriving)
    for x, y in [(1010, 420), (1120, 470), (1470, 430), (1540, 520), (990, 560)]:
        cv.line(x, y, x - 26, y + 74, 13, DROP)
    # ground
    cv.rect(0, 940, W, 260, GRASS)
    cv.poly([(0, 940), (W, 940), (W, 985), (0, 1010)], GRASS2)
    # first puddle, bottom centre-right, ripples
    cv.ellipse(900, 1095, 250, 52, DROP)
    cv.ellipse(900, 1095, 250, 52, DROP)
    cv.arc(900, 1095, 160, 32, 0, 360, 8, WHITE)
    cv.arc(900, 1095, 90, 18, 0, 360, 7, WHITE)
    # --- clothesline poles + diagonal line ---
    cv.line(95, 1010, 95, 395, 26, C("#8A5A33"))
    cv.line(1505, 1010, 1505, 300, 26, C("#8A5A33"))
    cv.line(95, 410, 1505, 315, 10, INK)
    def line_y(x):
        return 410 + (315 - 410) * (x - 95) / (1505 - 95)
    # laundry, big and bright, left = fresh & sparkling
    shirt(cv, 150, line_y(240) + 6, 215, 250, RED, stripe=WHITE)
    pants(cv, 405, line_y(490) + 6, 180, 300, TEAL)
    dress(cv, 625, line_y(715) + 6, 200, 300, YELLOW)
    sheet(cv, 860, line_y(955) + 6, 210, 265, WHITE)
    shirt(cv, 1105, line_y(1185) + 6, 185, 225, ORANGE, stripe=INK)
    sock(cv, 1330, line_y(1360) + 6, PINK)
    sock(cv, 1435, line_y(1465) + 6, PURPLE)
    # clothespins
    for x in [215, 330, 435, 555, 680, 775, 895, 1040, 1145, 1255, 1352, 1457]:
        cv.rect(x - 9, line_y(x) - 22, 18, 44, YELLOW)
        cv.rect(x - 9, line_y(x) - 22, 18, 10, INK)
    # freshness sparkles on the sunny side
    for cx, cy, r in [(180, 330, 34), (390, 300, 28), (610, 345, 30), (520, 720, 26)]:
        sparkle(cv, cx, cy, r)
    # --- THE first drop: huge, falling onto the white sheet ---
    drop(cv, 965, 205, 190, 300)
    # splash crown where it is about to land / just landed on sheet top
    for dx, dy in [(-88, -6), (-52, -30), (52, -30), (88, -6)]:
        cv.circle(965 + dx, 372 + dy + 40, 12, DROP)
    cv.ellipse(965, 392, 46, 13, DROP)   # wet spot where it lands
    # --- owner, large foreground bottom-right, staring up ---
    ox, oy = 1245, 800          # head centre
    # body
    cv.poly([(ox - 165, 1200), (ox - 140, 985), (ox - 60, 940), (ox + 90, 940),
             (ox + 175, 1000), (ox + 195, 1200)], PURPLE)
    cv.stroke_poly([(ox - 165, 1200), (ox - 140, 985), (ox - 60, 940),
                    (ox + 90, 940), (ox + 175, 1000), (ox + 195, 1200)], 9, INK)
    # raised arm pointing up at the drop
    cv.line(ox - 120, 990, ox - 265, 800, 62, PURPLE)
    cv.line(ox - 245, 825, ox - 300, 725, 46, SKIN)
    cv.circle(ox - 305, 712, 34, SKIN)
    cv.line(ox - 305, 700, ox - 318, 640, 20, SKIN)   # pointing finger
    # arm holding empty basket
    cv.line(ox + 150, 1010, ox + 255, 1085, 58, PURPLE)
    cv.circle(ox + 262, 1092, 30, SKIN)
    # head
    cv.circle(ox, oy, 175, SKIN)
    cv.arc(ox, oy, 175, 175, 0, 360, 10, INK)
    cv.circle(ox - 172, oy + 15, 34, SKIN)   # ears
    cv.circle(ox + 172, oy + 15, 34, SKIN)
    # hair cap (kept high so the raised brows stay visible)
    cv.ellipse(ox, oy - 132, 168, 76, HAIR)
    cv.ellipse(ox, oy - 92, 150, 58, SKIN)
    cv.ellipse(ox - 105, oy - 138, 58, 46, HAIR)
    cv.ellipse(ox + 92, oy - 148, 66, 50, HAIR)
    cv.ellipse(ox - 8, oy - 158, 74, 44, HAIR)
    # eyes wide, pupils UP toward the drop (up-left)
    for ex in (ox - 68, ox + 68):
        cv.ellipse(ex, oy - 18, 44, 54, WHITE)
        cv.arc(ex, oy - 18, 44, 54, 0, 360, 8, INK)
        cv.circle(ex - 13, oy - 48, 19, INK)
        cv.circle(ex - 19, oy - 55, 6, WHITE)
    # brows shot up, clear of the hairline
    cv.arc(ox - 68, oy - 78, 48, 28, 195, 345, 14, HAIR)
    cv.arc(ox + 68, oy - 78, 48, 28, 195, 345, 14, HAIR)
    # nose + O mouth
    cv.line(ox, oy + 28, ox - 12, oy + 62, 10, C("#D98A5B"))
    cv.ellipse(ox, oy + 112, 34, 44, C("#7A2E2E"))
    cv.arc(ox, oy + 112, 34, 44, 0, 360, 8, INK)
    cv.ellipse(ox, oy + 132, 20, 16, PINK)
    # cheek blush
    cv.ellipse(ox - 118, oy + 72, 30, 18, PINK)
    cv.ellipse(ox + 118, oy + 72, 30, 18, PINK)
    # empty laundry basket, bottom-right corner
    bx, by = 1318, 1048
    cv.poly([(bx, by), (bx + 235, by), (bx + 205, by + 125), (bx + 30, by + 125)], C("#E8B04B"))
    cv.stroke_poly([(bx, by), (bx + 235, by), (bx + 205, by + 125), (bx + 30, by + 125)], 9, INK)
    cv.ellipse(bx + 117, by, 118, 26, C("#FFF3D6"))
    cv.arc(bx + 117, by, 118, 26, 0, 360, 8, INK)
    for i in range(1, 5):
        x = bx + i * 47
        cv.line(x, by + 14, x - 6, by + 118, 8, C("#B97F26"))
    cv.line(bx + 12, by + 62, bx + 222, by + 62, 8, C("#B97F26"))
    cv.circle(bx + 18, by + 6, 30, SKIN)          # hand gripping the rim
    cv.arc(bx + 18, by + 6, 30, 30, 0, 360, 7, INK)
    return cv.downsample()

def write_png(path, raw):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    scan = b"".join(b"\x00" + raw[y * W * 3:(y + 1) * W * 3] for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(scan, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

def main():
    raw = render()
    here = os.path.dirname(os.path.abspath(__file__))
    targets = [
        os.path.join(here, "entry.png"),
        os.path.join(os.getcwd(), "entry.png"),
        "/tmp/entry.png",
        os.path.expanduser("~/entry.png"),
    ]
    written = []
    for t in targets:
        try:
            n = write_png(t, raw)
            written.append((t, n))
        except Exception as e:
            print(f"skip {t}: {e}")
    if not written:
        raise SystemExit("no output path writable")
    for t, n in written:
        print(f"wrote {t} ({n} bytes, {W}x{H})")

if __name__ == "__main__":
    main()
