#!/usr/bin/env python3
"""The Bucket-Cloud Emptied on the White Sheet.

One image: rain starts the second the laundry goes out.
Stdlib-only PNG renderer (zlib/struct/math). Deterministic, no PIL.
Scene: a giant fresh white sheet fills the frame; a storm cloud shaped
like a tipped bucket pours its whole load onto that sheet alone, the
second the owner pins it up. The sun flees; the owner stares up.
Output is 1024x768 PNG (<1 MiB): inside the <=1024x1024 gate.
"""
import os, struct, zlib, math

# Design space is 1600x1200; the OUTPUT is 1024x768 so the PNG passes
# the competition gate (<=1024x1024 px, <=1 MiB). Rendering at SS=2
# supersample then box-downsampling keeps edges clean at gate size.
DW, DH = 1600, 1200
W, H = 1024, 768
SS = 2
K = W * SS / DW          # design unit -> supersampled canvas pixel
CW, CH = W * SS, H * SS

def C(hexs):
    return tuple(int(hexs[i:i+2], 16) for i in (1, 3, 5))

INK    = C("#14243E")
SKY_L  = C("#8ED8F2")
SKY_R  = C("#2E4A6B")
SUN    = C("#FFC93C")
CLOUD  = C("#54677F")
CLOUD2 = C("#3D5069")
BUCKET = C("#46586E")
BUCKET2= C("#5B6B82")
GRASS  = C("#58B368")
GRASS2 = C("#3E9455")
DROP   = C("#1493DC")
DROP_D = C("#0B6FA8")
DROP_L = C("#7ED0F7")
WHITE  = C("#FFFFFF")
SHEET_SH = C("#DCE9F5")
SKIN   = C("#F2B183")
HAIR   = C("#2B2118")
RED    = C("#EF476F")
TEAL   = C("#06B6A4")
YELLOW = C("#FFD166")
PINK   = C("#FF9FB2")
PURPLE = C("#7B5EA7")

class Canvas:
    def __init__(self):
        self.px = bytearray(CW * CH * 3)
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
        for yy in range(int(y * K), int((y + h) * K)):
            self.hline(x * K, (x + w) * K - 1, yy, col)
    def poly(self, pts, col):
        pts = [(x * K, y * K) for x, y in pts]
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
        cx, cy, rx, ry = cx * K, cy * K, rx * K, ry * K
        for yy in range(max(0, int(cy - ry)), min(CH - 1, int(cy + ry) + 1)):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.hline(cx - dx, cx + dx, yy, col)
    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)
    def line(self, x0, y0, x1, y1, width, col):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * K))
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
    s = w * 0.28
    pts = [(x + s, y), (x + w - s, y), (x + w, y + h * 0.30),
           (x + w - s * 0.7, y + h * 0.42), (x + w - s, y + h),
           (x + s, y + h), (x + s * 0.7, y + h * 0.42), (x, y + h * 0.30)]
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

def teardrop(cv, cx, cy, r, col=DROP):
    """One fat first raindrop: round belly, pointed top, white glint."""
    cv.poly([(cx, cy - r * 1.9), (cx + r * 0.78, cy + r * 0.25),
             (cx - r * 0.78, cy + r * 0.25)], col)
    cv.circle(cx, cy + r * 0.28, r * 0.82, col)
    cv.circle(cx - r * 0.30, cy + r * 0.05, max(4, r * 0.22), WHITE)

def render():
    cv = Canvas()
    # sky: sunny left, storm right, hard diagonal split
    cv.rect(0, 0, W, H, SKY_L)
    cv.poly([(980, 0), (W, 0), (W, 1010), (680, 1010)], SKY_R)
    # fleeing sun, top-left, motion lines behind it
    for dy in (-55, 0, 55):
        cv.line(28, 175 + dy, 105, 175 + dy, 14, WHITE)
    for a in range(0, 360, 36):
        r0, r1 = 92, 126
        cv.line(235 + r0 * math.cos(math.radians(a)), 175 + r0 * math.sin(math.radians(a)),
                235 + r1 * math.cos(math.radians(a)), 175 + r1 * math.sin(math.radians(a)), 17, SUN)
    cv.circle(235, 175, 88, SUN)
    cv.arc(235, 175, 88, 88, 0, 360, 9, INK)
    cv.circle(208, 158, 12, INK); cv.circle(264, 158, 12, INK)
    cv.ellipse(236, 205, 16, 21, INK)
    cv.line(182, 122, 220, 108, 10, INK)
    cv.line(252, 108, 290, 122, 10, INK)
    # ground + first puddle
    cv.rect(0, 1010, W, 190, GRASS)
    cv.poly([(0, 1010), (W, 1010), (W, 1052), (0, 1078)], GRASS2)
    cv.ellipse(1180, 1115, 300, 54, DROP)
    cv.arc(1180, 1115, 195, 34, 0, 360, 8, WHITE)
    cv.arc(1180, 1115, 105, 19, 0, 360, 7, WHITE)
    # poles (right one leaning under the storm)
    cv.line(105, 1080, 105, 375, 26, C("#8A5A33"))
    cv.line(1505, 1080, 1465, 305, 26, C("#8A5A33"))
    # side laundry: red shirt left, teal pants + sock right
    shirt(cv, 140, 372, 215, 245, RED, stripe=WHITE)
    pants(cv, 1265, 322, 175, 295, TEAL)
    sock(cv, 1468, 312, PINK)
    # first-drop wet spots already blooming on the dry clothes
    cv.ellipse(222, 492, 27, 20, C("#C22E52"))
    cv.ellipse(288, 548, 18, 14, C("#C22E52"))
    cv.ellipse(1318, 545, 24, 34, C("#04857A"))
    cv.ellipse(1512, 420, 15, 21, C("#E57E97"))
    # THE giant white sheet, billowing, fills the centre
    sheet_pts = [(430, 352), (800, 330), (1185, 318), (1252, 565),
                 (1185, 862), (985, 918), (765, 868), (565, 918),
                 (402, 842), (368, 565)]
    cv.poly(sheet_pts, WHITE)
    for fx in (560, 800, 1040):
        cv.line(fx, 365, fx - 42, 610, 9, SHEET_SH)
        cv.line(fx - 42, 610, fx - 18, 845, 9, SHEET_SH)
    cv.stroke_poly(sheet_pts, 11, INK)
    # freshness sparkles on the still-dry left half
    for cx, cy, r in [(505, 470, 36), (640, 720, 30), (455, 760, 26), (250, 330, 28)]:
        sparkle(cv, cx, cy, r, YELLOW)
    # wet patch soaking DOWN the sheet where the pour lands: stacked
    # overlapping blobs + runnels to the hem, not a horizontal puddle
    for cx, cy, rx, ry in [(925, 545, 205, 82), (905, 625, 165, 78),
                           (935, 705, 128, 72), (915, 785, 92, 62),
                           (930, 850, 58, 46)]:
        cv.ellipse(cx, cy, rx, ry, DROP_L)
    for cx, cy, rx, ry in [(925, 548, 138, 54), (912, 622, 102, 52),
                           (928, 700, 72, 46), (918, 772, 46, 38)]:
        cv.ellipse(cx, cy, rx, ry, DROP)
    for sx, ln in [(845, 210), (925, 285), (1005, 235)]:
        cv.ellipse(sx - 7, 600 + ln / 2, 15, ln / 2, DROP)
        cv.ellipse(sx - 26, 640 + ln / 3, 6, ln / 3, DROP_L)
    cv.ellipse(862, 528, 46, 19, WHITE)
    # drips off the sheet's bottom edge
    for dx, dy in [(700, 905), (880, 935), (1060, 905)]:
        cv.line(dx, dy - 40, dx, dy + 38, 13, DROP)
        cv.circle(dx, dy + 52, 14, DROP)
    # the pour: a near-vertical waterfall, narrow at the bucket lip,
    # widening as it falls, wavy scalloped edges (never a flat board)
    pour = [(1086, 272), (1216, 292), (1168, 392), (1096, 492),
            (1042, 572), (812, 552), (884, 448), (972, 348)]
    cv.poly(pour, DROP)
    for cx, cy, r in [(1036, 308, 30), (968, 372, 34), (910, 452, 36),
                      (852, 528, 34), (1196, 330, 30), (1136, 430, 34),
                      (1072, 528, 32), (1122, 278, 24), (1178, 288, 20)]:
        cv.circle(cx, cy, r, DROP)
    # falling-water streaks: short broken dashes, never solid rods
    for x0, y0, x1, y1, wd, col in [
            (1128, 306, 1096, 372, 15, DROP_L), (1068, 402, 1036, 468, 15, DROP_L),
            (1012, 492, 988, 544, 13, DROP_L), (1172, 322, 1144, 384, 11, WHITE),
            (1112, 416, 1084, 478, 11, WHITE), (1076, 322, 1046, 386, 10, DROP_L),
            (1008, 420, 978, 482, 10, WHITE), (1148, 356, 1122, 412, 8, DROP_D),
            (1096, 452, 1072, 508, 8, DROP_D)]:
        cv.line(x0, y0, x1, y1, wd, col)
    # droplets breaking off the column mid-fall
    for cx, cy, r in [(936, 318, 17), (868, 420, 20), (812, 500, 16),
                      (1218, 408, 18), (1164, 500, 15), (760, 580, 14),
                      (1128, 592, 15)]:
        teardrop(cv, cx, cy, r)
    # splash crown where the column hits the sheet: small flying drops
    for dx, dy, r in [(-168, -30, 15), (-118, -78, 18), (-44, -104, 16),
                      (44, -98, 18), (122, -66, 16), (182, -22, 13),
                      (-208, 18, 12), (214, 30, 11)]:
        teardrop(cv, 925 + dx, 560 + dy, r)
    # the very first fat drops, already falling on the SUNNY side too
    for cx, cy, r in [(452, 208, 26), (618, 150, 20), (700, 262, 17),
                      (352, 300, 15)]:
        teardrop(cv, cx, cy, r)
    # rain streaks thickening on the storm side
    for x, y in [(1330, 700), (1455, 640), (1520, 790), (1280, 850),
                 (1470, 920), (1388, 800), (1548, 660), (1312, 952)]:
        cv.line(x, y, x - 30, y + 86, 14, DROP_L)
    # bucket-cloud, tipped, top-right (bottom clears the clothesline)
    for cx, cy, r in [(1068, 128, 92), (1512, 168, 102), (1435, 62, 88)]:
        cv.circle(cx, cy, r, CLOUD)
    bucket_pts = [(1088, 44), (1468, 88), (1402, 302), (1138, 282)]
    cv.poly(bucket_pts, BUCKET)
    cv.poly([(1104, 122), (1452, 162), (1442, 212), (1114, 176)], BUCKET2)
    cv.stroke_poly(bucket_pts, 11, INK)
    # spout lip at the lower-left corner: the pour exits HERE
    spout = [(1092, 238), (1178, 252), (1216, 296), (1086, 276)]
    cv.poly(spout, CLOUD2)
    cv.stroke_poly(spout, 9, INK)
    cv.ellipse(1150, 276, 62, 17, DROP)
    # rim with water sloshing, handle arcing over it (inside frame)
    cv.ellipse(1278, 64, 192, 42, CLOUD2)
    cv.arc(1278, 64, 192, 42, 0, 360, 10, INK)
    cv.ellipse(1278, 64, 156, 29, DROP)
    cv.ellipse(1212, 57, 48, 11, DROP_L)
    cv.arc(1278, 68, 178, 58, 180, 360, 14, INK)
    # smug face, eyes down at the sheet
    for ex in (1228, 1348):
        cv.ellipse(ex, 222, 33, 40, WHITE)
        cv.arc(ex, 222, 33, 40, 0, 360, 7, INK)
        cv.circle(ex - 10, 241, 14, INK)
        cv.circle(ex - 15, 235, 5, WHITE)
    cv.line(1194, 170, 1262, 189, 13, INK)
    cv.line(1382, 170, 1314, 189, 13, INK)
    cv.arc(1288, 258, 48, 30, 15, 165, 11, INK)
    # clothesline + clothespins over everything
    cv.line(105, 392, 1468, 300, 10, INK)
    for x in [205, 320, 470, 760, 1130, 1305, 1410, 1492]:
        y = 392 + (300 - 392) * (x - 105) / (1468 - 105)
        cv.rect(x - 10, y - 24, 20, 48, YELLOW)
        cv.rect(x - 10, y - 24, 20, 11, INK)
    # owner, large foreground bottom-left, staring up at the pour
    ox, oy = 315, 845
    body = [(ox - 175, 1200), (ox - 150, 1000), (ox - 65, 950),
            (ox + 95, 950), (ox + 185, 1015), (ox + 205, 1200)]
    cv.poly(body, PURPLE)
    cv.stroke_poly(body, 9, INK)
    # arm raised, still holding the last clothespin
    cv.line(ox + 130, 1005, ox + 300, 800, 62, PURPLE)
    cv.line(ox + 285, 822, ox + 355, 712, 46, SKIN)
    cv.circle(ox + 362, 700, 34, SKIN)
    cv.rect(ox + 352, 622, 20, 58, YELLOW)
    cv.rect(ox + 352, 622, 20, 13, INK)
    # head
    cv.circle(ox, oy, 172, SKIN)
    cv.arc(ox, oy, 172, 172, 0, 360, 10, INK)
    cv.circle(ox - 170, oy + 15, 33, SKIN)
    cv.circle(ox + 170, oy + 15, 33, SKIN)
    cv.ellipse(ox, oy - 130, 165, 74, HAIR)
    cv.ellipse(ox, oy - 90, 147, 56, SKIN)
    cv.ellipse(ox - 102, oy - 136, 57, 45, HAIR)
    cv.ellipse(ox + 90, oy - 146, 65, 49, HAIR)
    cv.ellipse(ox - 6, oy - 156, 72, 43, HAIR)
    # eyes wide, pupils UP-RIGHT toward the bucket
    for ex in (ox - 66, ox + 66):
        cv.ellipse(ex, oy - 16, 43, 53, WHITE)
        cv.arc(ex, oy - 16, 43, 53, 0, 360, 8, INK)
        cv.circle(ex + 14, oy - 46, 19, INK)
        cv.circle(ex + 8, oy - 53, 6, WHITE)
    cv.arc(ox - 66, oy - 76, 47, 27, 195, 345, 14, HAIR)
    cv.arc(ox + 66, oy - 76, 47, 27, 195, 345, 14, HAIR)
    cv.line(ox, oy + 30, ox - 12, oy + 64, 10, C("#D98A5B"))
    cv.ellipse(ox, oy + 114, 34, 44, C("#7A2E2E"))
    cv.arc(ox, oy + 114, 34, 44, 0, 360, 8, INK)
    cv.ellipse(ox, oy + 134, 20, 16, PINK)
    cv.ellipse(ox - 116, oy + 74, 30, 18, PINK)
    cv.ellipse(ox + 116, oy + 74, 30, 18, PINK)
    # one first drop has already landed square on his forehead
    teardrop(cv, ox + 128, oy - 96, 21)
    # empty basket at his feet: the wash was JUST finished
    bx, by = 545, 1062
    basket = [(bx, by), (bx + 235, by), (bx + 205, by + 118), (bx + 30, by + 118)]
    cv.poly(basket, C("#E8B04B"))
    cv.stroke_poly(basket, 9, INK)
    cv.ellipse(bx + 117, by, 118, 25, C("#FFF3D6"))
    cv.arc(bx + 117, by, 118, 25, 0, 360, 8, INK)
    for i in range(1, 5):
        x = bx + i * 47
        cv.line(x, by + 14, x - 6, by + 112, 8, C("#B97F26"))
    cv.line(bx + 12, by + 60, bx + 222, by + 60, 8, C("#B97F26"))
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
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

def main():
    raw = render()
    here = os.path.dirname(os.path.abspath(__file__))
    targets = []
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        targets.append(os.path.join(env_dir, "entry.png"))
    targets += [
        "/output/entry.png",
        os.path.join(os.getcwd(), "output", "entry.png"),
        os.path.join(here, "entry.png"),
        os.path.join(os.getcwd(), "entry.png"),
        "/tmp/entry.png",
        os.path.expanduser("~/entry.png"),
    ]
    written, seen = [], set()
    for t in targets:
        key = os.path.abspath(t)
        if key in seen:
            continue
        seen.add(key)
        try:
            written.append((t, write_png(t, raw)))
        except Exception as e:
            print(f"skip {t}: {e}")
    if not written:
        raise SystemExit("no output path writable")
    for t, n in written:
        print(f"wrote {t} ({n} bytes, {W}x{H})")

if __name__ == "__main__":
    main()
