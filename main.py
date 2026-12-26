#!/usr/bin/env python3
"""Wordless picture: a tiny hamster hauls a giant croissant across a kitchen counter.
Pure stdlib rasterizer (struct+zlib PNG), deterministic, no text anywhere."""
import math, os, struct, zlib

S = 2                      # supersample factor
W = H = 1024
CW, CH = W * S, H * S
buf = bytearray(CW * CH * 3)

def C(hexs):
    return (int(hexs[0:2], 16), int(hexs[2:4], 16), int(hexs[4:6], 16))

def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def px(x, y, col):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        buf[i], buf[i+1], buf[i+2] = col

def span(y, x0, x1, col):
    if y < 0 or y >= CH:
        return
    x0 = max(0, int(x0)); x1 = min(CW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    row = bytes(col) * (x1 - x0 + 1)
    buf[i:i + len(row)] = row

def rect(x, y, w, h, col):
    for yy in range(int(y*S), int((y+h)*S)):
        span(yy, x*S, (x+w)*S - 1, col)

def vgrad(x, y, w, h, top, bot):
    for yy in range(int(y*S), int((y+h)*S)):
        t = (yy/S - y) / max(1.0, h)
        span(yy, x*S, (x+w)*S - 1, mix(top, bot, min(1.0, max(0.0, t))))

def poly(pts, col):
    p = [(x*S, y*S) for x, y in pts]
    ys = [q[1] for q in p]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(p)
    for yy in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, yy1 = p[i]; x2, yy2 = p[(i+1) % n]
            if (yy1 <= yy < yy2) or (yy2 <= yy < yy1):
                xs.append(x1 + (yy - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i], xs[i+1], col)

def ellipse(cx, cy, rx, ry, col, rot=0.0):
    pts = []
    for i in range(72):
        a = 2 * math.pi * i / 72
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + ex*math.cos(rot) - ey*math.sin(rot),
                    cy + ex*math.sin(rot) + ey*math.cos(rot)))
    poly(pts, col)

def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)

def capsule(x1, y1, x2, y2, w, col):
    dx, dy = x2-x1, y2-y1
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy/L*w/2, dx/L*w/2
    poly([(x1+nx, y1+ny), (x2+nx, y2+ny), (x2-nx, y2-ny), (x1-nx, y1-ny)], col)
    circle(x1, y1, w/2, col); circle(x2, y2, w/2, col)

def stroke(pts, w, col):
    for i in range(len(pts)-1):
        capsule(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], w, col)

def bez(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n+1):
        t = i/n; u = 1-t
        out.append((u**3*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t**3*p3[0],
                    u**3*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t**3*p3[1]))
    return out

def arc(cx, cy, rx, ry, a0, a1, w, col, rot=0.0):
    pts = []
    for i in range(41):
        a = a0 + (a1-a0)*i/40
        ex, ey = rx*math.cos(a), ry*math.sin(a)
        pts.append((cx + ex*math.cos(rot)-ey*math.sin(rot),
                    cy + ex*math.sin(rot)+ey*math.cos(rot)))
    stroke(pts, w, col)

def rrect(x, y, w, h, r, col):
    rect(x+r, y, w-2*r, h, col); rect(x, y+r, w, h-2*r, col)
    for cx, cy in ((x+r, y+r), (x+w-r, y+r), (x+r, y+h-r), (x+w-r, y+h-r)):
        circle(cx, cy, r, col)

# ---------- palette ----------
CREAM=C("f7e8cf"); WALL2=C("efd9b4"); TILE=C("e3c99e")
WOOD=C("b07a45"); WOOD_D=C("8a5a30"); WOOD_L=C("c98f57")
WHITE=C("fffaf0"); INK=C("4a2f22")
GOLD=C("e09a3e"); GOLD_L=C("f2bc62"); GOLD_D=C("b06a24"); GOLD_X=C("8a4f18")
FUR=C("e8a35c"); FUR_L=C("f6c384"); BELLY=C("fff1dc"); PINK=C("f2a0a0")
TEAL=C("4f8a8b"); RED=C("c6503f"); GREEN=C("5d8a4a"); GREEN_D=C("3f6634")
BLUE=C("9fc6d8"); SKY=C("bfe0ea"); SUN=C("ffd95e")

# ---------- room ----------
vgrad(0, 0, W, 762, C("f9ecd2"), C("f0d9ae"))
# wall tiles (subtle)
for gx in range(0, W, 128):
    rect(gx, 0, 3, 762, TILE)
for gy in range(64, 762, 128):
    rect(0, gy, W, 3, TILE)
# window top-left with morning sun
rrect(56, 52, 330, 372, 18, C("8a5a30"))
rrect(74, 70, 294, 336, 12, SKY)
circle(150, 150, 46, SUN); circle(150, 150, 62, C("ffe89a"))
# sun rays
for a in range(0, 360, 45):
    r = math.radians(a)
    capsule(150+72*math.cos(r), 150+72*math.sin(r),
            150+92*math.cos(r), 150+92*math.sin(r), 7, SUN)
ellipse(282, 150, 62, 26, WHITE); ellipse(318, 132, 44, 22, WHITE)
ellipse(150, 300, 78, 30, C("a8cfa0")); ellipse(300, 322, 90, 34, C("8fbf83"))
rect(214, 70, 14, 336, C("8a5a30")); rect(74, 228, 294, 14, C("8a5a30"))
# curtains
poly([(56,52),(128,52),(104,300),(70,430),(56,430)], RED)
poly([(386,52),(314,52),(338,300),(372,430),(386,430)], RED)
for i in range(4):
    stroke(bez((78+i*13,60),(70+i*11,200),(84+i*10,330),(76+i*9,420)), 5, C("a63e30"))
    stroke(bez((364-i*13,60),(372-i*11,200),(358-i*10,330),(366-i*9,420)), 5, C("a63e30"))
# light shaft
poly([(90,430),(380,430),(660,762),(300,762)], C("f6e3ba"))
# shelf right with jars (blank, no labels)
rect(640, 196, 340, 16, WOOD_D); rect(640, 212, 340, 8, WOOD)
for jx, jh, jc in ((668,86,C("e8b04b")),(756,64,C("c6503f")),(838,96,C("7fae6a"))):
    rrect(jx, 196-jh, 62, jh, 10, jc)
    rrect(jx+6, 196-jh+10, 16, jh-24, 7, mix(jc, WHITE, 0.45))
    rect(jx-3, 196-jh-14, 68, 16, WOOD_D)
# hanging plant
capsule(930, 0, 930, 74, 5, WOOD_D)
poly([(892,74),(968,74),(950,128),(910,128)], C("b56545"))
for a, ln in ((-0.9,90),(-0.45,120),(0.0,105),(0.45,125),(0.9,85)):
    ex, ey = 930+95*math.sin(a), 96+ln
    stroke(bez((930,92),(930+40*math.sin(a),140),(ex,ey-30),(ex,ey)), 6, GREEN_D)
    ellipse(ex, ey, 17, 10, GREEN, a)
    ellipse(930+55*math.sin(a), 150+ln*0.4, 14, 8, GREEN, a+0.5)
# clock (no numerals)
circle(540, 130, 62, WHITE); arc(540, 130, 62, 62, 0, 6.29, 10, WOOD_D)
capsule(540, 130, 540, 92, 8, INK); capsule(540, 130, 572, 146, 8, INK)
circle(540, 130, 8, RED)
for a in range(0, 360, 30):
    r = math.radians(a)
    circle(540+50*math.cos(r), 130+50*math.sin(r), 4, WOOD_D)

# ---------- counter ----------
vgrad(0, 762, W, 58, WOOD_L, WOOD)
rect(0, 820, W, 204, WOOD_D)
vgrad(0, 820, W, 204, WOOD, C("6f4423"))
for i, gy in enumerate(range(782, 814, 10)):
    stroke([(0, gy+4*math.sin(i)), (340, gy-3), (700, gy+3), (1024, gy-2)], 3, mix(WOOD, WOOD_D, 0.5))
# cabinet fronts
for cx in (60, 380, 700):
    rrect(cx, 846, 264, 152, 14, C("7c4f28"))
    rrect(cx+16, 860, 232, 124, 10, C("8a5a30"))
    circle(cx+132, 922, 11, C("e8c87a"))
rect(0, 762, W, 6, C("d9a868"))

# shadows on counter
ellipse(340, 800, 290, 28, C("9a6535"))
ellipse(830, 806, 150, 22, C("9a6535"))

# ---------- plate (tipping, sliding) ----------
ellipse(332, 778, 286, 42, C("d8e4e6"))
ellipse(332, 770, 286, 42, WHITE)
ellipse(332, 768, 222, 30, C("e9f1f2"))
arc(332, 770, 286, 42, 0.15, 2.99, 7, TEAL)

# ---------- giant croissant: lobes along a crescent ----------
# spine from left tip curving up over to right tip near the rope
spine = bez((96, 738), (128, 486), (452, 428), (592, 656), 60)
# draw fat-to-thin lobes back to front
lobes = []
for i in range(9):
    t = i / 8
    idx = int(t * 60)
    cx, cy = spine[idx]
    r = 34 + 112 * math.sin(math.pi * t) ** 0.85
    lobes.append((cx, cy, r, t))
for cx, cy, r, t in reversed(lobes):
    ellipse(cx, cy+10, r*1.02, r*0.92, GOLD_D, -0.35)
for cx, cy, r, t in lobes:
    ellipse(cx, cy, r, r*0.9, GOLD, -0.35)
    ellipse(cx-r*0.28, cy-r*0.34, r*0.55, r*0.34, GOLD_L, -0.5)
    ellipse(cx+r*0.34, cy+r*0.42, r*0.5, r*0.3, mix(GOLD, GOLD_D, 0.55), -0.35)
# seams between lobes
for cx, cy, r, t in lobes[1:-1]:
    arc(cx, cy, r*0.98, r*0.88, -2.45, -1.15, 8, GOLD_X, -0.35)
# flaky speckles
import random
rng = random.Random(7)
for cx, cy, r, t in lobes:
    for _ in range(9):
        a = rng.uniform(0, 6.28); d = rng.uniform(0.15, 0.8)
        ellipse(cx+d*r*math.cos(a), cy+d*r*0.85*math.sin(a),
                rng.uniform(5, 12), rng.uniform(3, 6), mix(GOLD_L, GOLD_D, rng.random()), a)

# ---------- rope: tied round croissant tip, taut to hamster ----------
arc(580, 648, 30, 44, 0, 6.29, 12, C("a97c50"), 0.6)
arc(566, 634, 32, 46, 0, 6.29, 10, C("96703f"), 0.6)
rope = bez((596, 636), (640, 616), (678, 600), (714, 586), 40)
stroke(rope, 13, C("a97c50"))
stroke([(x, y-3) for x, y in rope], 5, C("c49a68"))
# rope twist ticks
for i in range(2, 40, 4):
    x, y = rope[i]
    capsule(x-6, y+7, x+6, y-7, 4, C("8a6238"))

# ---------- hamster: leaning back, hauling ----------
HX, HY = 858, 660           # body centre
lean = 0.46                  # top toward +x, away from the croissant
circle(HX+80, HY+84, 24, FUR_L)                       # tail
# legs: rear braced behind, front sliding toward croissant
capsule(HX+24, HY+88, HX+88, HY+124, 32, FUR)
ellipse(HX+106, HY+130, 38, 16, FUR_L, 0.08)
capsule(HX-32, HY+96, HX-92, HY+122, 30, FUR)
ellipse(HX-112, HY+128, 36, 15, FUR_L, -0.06)
for tx in (-14, 2, 18):
    capsule(HX-134+tx*0.3, HY+122, HX-144+tx*0.3, HY+132, 6, PINK)
# body + belly
ellipse(HX, HY, 88, 106, FUR, lean)
ellipse(HX-10, HY+36, 58, 76, BELLY, lean)
ellipse(HX-42, HY-52, 42, 56, FUR_L, lean)
# head up and back, facing the croissant
hx, hy = 798, 502
ellipse(HX-34, HY-92, 52, 62, FUR, lean)              # neck/shoulder mass
circle(hx+44, hy-46, 30, FUR); circle(hx+44, hy-44, 15, PINK)
circle(hx-28, hy-56, 32, FUR); circle(hx-28, hy-54, 16, PINK)
circle(hx, hy, 70, FUR)
ellipse(hx-32, hy+28, 44, 36, BELLY)
ellipse(hx+26, hy-34, 38, 28, FUR_L)
circle(hx-50, hy+18, 26, mix(FUR_L, PINK, 0.3))       # puffed cheek
ellipse(hx+36, hy+26, 17, 11, PINK)                   # blush
# squeezed-shut eye (downward arc) + angled brow, kept apart
arc(hx-24, hy-20, 19, 14, 0.25, 2.9, 9, INK)
stroke([(hx-50, hy-48), (hx-18, hy-38)], 9, INK)
ellipse(hx-68, hy+12, 12, 9, C("d96a7a"))              # nose
stroke(bez((hx-66, hy+34), (hx-48, hy+44), (hx-28, hy+42), (hx-16, hy+32)), 7, INK)
rrect(hx-48, hy+40, 18, 22, 5, WHITE)                 # tooth
rect(hx-40, hy+40, 3, 22, C("d9c9b8"))
for dy, ln in ((-4, 58), (10, 66), (24, 54)):         # whiskers
    stroke(bez((hx-60, hy+14+dy), (hx-60-ln*0.5, hy+4+dy), (hx-60-ln, hy+12+dy), (hx-74-ln, hy+22+dy)), 4, C("c9a37e"))
# arms reaching left-down, both paws gripping the rope well below the chin
capsule(HX-56, HY-36, 718, 588, 28, FUR)
capsule(HX-28, HY-64, 742, 564, 28, FUR)
circle(714, 586, 20, FUR_L); circle(742, 562, 20, FUR_L)
for fx, fy in ((702,574),(714,570),(726,576),(730,550),(742,546),(754,552)):
    capsule(fx, fy, fx-3, fy+15, 6, PINK)
# sweat drops flying off
for sx, sy, sr in ((hx+86, hy-58, 14), (hx+116, hy-8, 11), (hx+72, hy-108, 10), (hx-104, hy-62, 11)):
    poly([(sx, sy-sr*1.7), (sx+sr*0.8, sy+sr*0.5), (sx, sy+sr), (sx-sr*0.8, sy+sr*0.5)], BLUE)
    circle(sx-sr*0.25, sy+sr*0.2, sr*0.28, WHITE)
# skid marks under sliding feet
stroke([(HX-170, 798), (HX-70, 802), (HX+30, 800)], 6, C("8a5a30"))
stroke([(HX+70, 804), (HX+150, 806)], 6, C("8a5a30"))

# ---------- crumbs trail + flying crumbs ----------
for cx, cy, cr in ((628,786,11),(676,776,8),(714,790,13),(604,770,7),(656,798,9),
                   (612,712,8),(640,678,7),(572,782,10),(706,726,6)):
    ellipse(cx, cy, cr, cr*0.7, GOLD, cx)
    ellipse(cx-cr*0.3, cy-cr*0.3, cr*0.45, cr*0.3, GOLD_L, cx)
# coffee cup with steam (right, untouched)
ellipse(952, 800, 58, 13, C("d8e4e6"))
poly([(910,722),(994,722),(984,792),(920,792)], TEAL)
ellipse(952, 722, 42, 12, C("5a3822")); ellipse(952, 720, 34, 9, C("7a4a2a"))
arc(996, 758, 22, 26, -1.4, 1.4, 11, TEAL)
for sx in (936, 962):
    stroke(bez((sx,698),(sx-14,668),(sx+14,642),(sx,610)), 7, C("d9c9b8"))
# butter knife resting on the plate edge (blank handle)
capsule(196, 806, 306, 790, 13, WOOD_D)
poly([(306,782),(378,774),(384,786),(312,798)], C("cfd8da"))

# soft vignette corners
for i in range(60):
    t = i/60
    col = mix(C("e8cf9f"), CREAM, t)
    rect(0, i*2, 6, 2, col)

# ---------- downsample + PNG ----------
out = bytearray(W*H*3)
for y in range(H):
    for x in range(W):
        r = g = b = 0
        for dy in range(S):
            base = ((y*S+dy)*CW + x*S)*3
            for dx in range(S):
                i = base + dx*3
                r += buf[i]; g += buf[i+1]; b += buf[i+2]
        o = (y*W+x)*3; n = S*S
        out[o], out[o+1], out[o+2] = r//n, g//n, b//n

def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag+data) & 0xffffffff))

raw = b"".join(b"\x00" + bytes(out[y*W*3:(y+1)*W*3]) for y in range(H))
png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(raw, 9))
       + chunk(b"IEND", b""))
try:
    os.makedirs("/output", exist_ok=True)
    path = "/output/entry.png"
    with open(path, "wb") as f:
        f.write(png)
except OSError:
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
    with open(path, "wb") as f:
        f.write(png)
print(path, len(png))
