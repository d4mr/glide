"""Your iPhone can't find your Mac: a lighthouse with a phone for a lamp, and a laptop adrift in a rowing boat.
Eye level is the horizon: circles above it show their underside, circles below it their top.
Order, back to front: sky, far sea, beam, lit water, boat, near sea, island and tower, front waves."""
from world import *
import world
LID = 158 * (.638 if hasattr(world, '_rc') else .62)      # height of the laptop's lid, in the old and the new drawing of it
LOOK = {'look': .8} if 'look' in S.cat.__code__.co_varnames else {}     # the newer cat can turn to the lighthouse
HZ = 600                                   # horizon = eye level
CX, LAMP = 370, 268                        # tower axis, height of the lamp
BX, BY, BK, BR = 1112, 806, 1.18, -3       # boat: origin at the waterline amidships, scale, tilt
LO, UP = ((CX, 290), (1330, 672)), ((CX, 242), (1600, 262))   # lower and upper edge of the beam

# ---- geometry
def n(v): return f'{v:.1f}'.rstrip('0').rstrip('.')
def smooth(pts, move=True):
    """A smooth curve through the points."""
    d = f'M{n(pts[0][0])} {n(pts[0][1])}' if move else f'L{n(pts[0][0])} {n(pts[0][1])}'
    for i in range(len(pts) - 1):
        a, b, c, e = pts[max(i-1, 0)], pts[i], pts[i+1], pts[min(i+2, len(pts)-1)]
        d += f'C{n(b[0]+(c[0]-a[0])/6)} {n(b[1]+(c[1]-a[1])/6)} {n(c[0]-(e[0]-b[0])/6)} {n(c[1]-(e[1]-b[1])/6)} {n(c[0])} {n(c[1])}'
    return d
def bez(p, t): q = 1 - t; return tuple(q**3*p[0][i] + 3*q*q*t*p[1][i] + 3*q*t*t*p[2][i] + t**3*p[3][i] for i in (0, 1))
def poly(*p): return 'M' + 'L'.join(f'{n(x)} {n(y)}' for x, y in p) + 'Z'
def lens(x, y, w, h): return f'M{n(x-w)} {n(y)}Q{n(x)} {n(y-h)} {n(x+w)} {n(y)}Q{n(x)} {n(y+h)} {n(x-w)} {n(y)}Z'
def blob(pts):
    m = len(pts); d = f'M{n(pts[0][0])} {n(pts[0][1])}'
    for i in range(m):
        a, b, c, e = pts[i-1], pts[i], pts[(i+1) % m], pts[(i+2) % m]
        d += f'C{n(b[0]+(c[0]-a[0])/6)} {n(b[1]+(c[1]-a[1])/6)} {n(c[0]-(e[0]-b[0])/6)} {n(c[1]-(e[1]-b[1])/6)} {n(c[0])} {n(c[1])}'
    return d + 'Z'
def tilt(y): return (HZ - y) / 1700        # how open a level circle at height y looks; negative below eye level
def rim(cx, y, r, back=False):
    """The near (or far) half of a level circle, left to right, as an arc command from its left end."""
    k = tilt(y) * r * (-1 if back else 1); return f'A{n(r)} {n(abs(k))} 0 0 {1 if k > 0 else 0} {n(cx+r)} {n(y)}'
def rimback(cx, y, r): k = tilt(y) * r; return f'A{n(r)} {n(abs(k))} 0 0 {0 if k > 0 else 1} {n(cx-r)} {n(y)}'
def drum(cx, y0, r0, y1, r1): return f'M{n(cx-r0)} {n(y0)}{rim(cx, y0, r0)}L{n(cx+r1)} {n(y1)}{rimback(cx, y1, r1)}Z'
def disc(cx, y, r): return ci(cx, y, r, round(abs(tilt(y)) * r, 1))

# ---- sky and sea
def sky(s):
    s.path(f'M0 0H1600V{HZ+10}H0Z', s.grad([(0, '#0b0d4a'), (.55, '#2b2aa0'), (1, '#8a4cc6')]))
    k = 0; seen = []
    while k < 78:
        x, y = s.r.uniform(16, 1584), s.r.uniform(18, 500)
        if 230 < x < 510 or abs(x - 1330) < 185 and y < 180 or abs(x - 730) < 118 and y < 124 or (x > CX and 236 < y < 300 + (x - CX) * .42) or any(math.hypot(x - a, y - b) < 34 for a, b in seen): continue
        seen.append((x, y)); k += 1; c = s.r.choice(('#fff', '#ffd9a0', '#a8d8ff'))
        if k % 9: s.dot(x, y, s.r.uniform(1.2, 3), c, s.r.uniform(.4, 1))
        else: q = s.r.uniform(7, 12); s.path(f'M{x:.0f} {y-q:.0f}Q{x:.0f} {y:.0f} {x+q:.0f} {y:.0f}Q{x:.0f} {y:.0f} {x:.0f} {y+q:.0f}Q{x:.0f} {y:.0f} {x-q:.0f} {y:.0f}Q{x:.0f} {y:.0f} {x:.0f} {y-q:.0f}Z', c)
def bank(s, x, y, c, *bumps):
    """A bank of cloud standing on a flat base: bumps are (width, height)."""
    d = f'M{x} {y}'
    for w, h in bumps: d += f'c0 {-h} {w} {-h} {w} 0'
    s.path(d + 'Z', c)
def wave(s, y, a, step, c, seed, crest=None, pick=()):
    """A band of sea: long hollows meeting in soft crests."""
    r = random.Random(seed); x = -r.uniform(0, step); d = f'M{n(x)} {y}'; k = 0; hi = []
    while x < W:
        w = step * r.uniform(.75, 1.25); d += f'c{n(w*.22)} {n(a*1.1)} {n(w*.72)} {n(a*1.35)} {n(w)} 0'
        if k in pick: hi.append((x, w))
        x += w; k += 1
    s.path(d + f'V{H}H-{step*2}Z', c)
    for x, w in hi: s.path(f'M{n(x+w*.3)} {n(y+a*.93)}C{n(x+w*.6)} {n(y+a*1.12)} {n(x+w*.8)} {n(y+a*.7)} {n(x+w)} {y}C{n(x+w*.86)} {n(y+a*1.1)} {n(x+w*.6)} {n(y+a*1.6)} {n(x+w*.3)} {n(y+a*.93)}Z', crest)

# ---- the light
def beam(s):
    (ax, ay), (bx, by) = LO; (ux, uy), (vx, vy) = UP
    def cone(f, cs):
        """f: how far in from the outer edges, 0 to 1."""
        lo = lambda x: ay + (by - ay) * (x - ax) / (bx - ax); up = lambda x: uy + (vy - uy) * (x - ux) / (vx - ux)
        X = 1600; m = lambda x, q: lo(x) * (1 - q) + up(x) * q
        s.path(f'M{ax} {n(m(ax, f*.34))}L{bx} {n(m(bx, f*.34))}' + (f'C1420 708 1500 730 1600 744' if not f else f'L{X} {n(m(X, f*.34))}') + f'V{n(m(X, 1-f*.34))}L{ux} {n(m(ux, 1-f*.34))}Z',
               s.grad([(0, *cs[0]), (.45, *cs[1]), (1, *cs[2])], 0, 0, 1, 0))
    cone(0, (('#ffc868', .5), ('#ff9f7e', .36), ('#ff9a86', .32)))
    cone(.5, (('#ffd27a', .55), ('#ffae80', .28), ('#ffab84', .26)))
    cone(1, (('#fff0c0', .7), ('#ffc78a', .34), ('#ffc48c', .32)))
def pool(s):
    """Where the beam lies on the water: it opens to the right, towards the horizon."""
    s.path('M1600 744C1500 730 1420 708 1330 672C1268 646 1306 630 1390 621C1460 613 1530 609 1600 607Z', '#ffb070', .5)
    s.path('M1600 712C1530 703 1462 686 1420 667C1388 650 1430 637 1488 630C1530 625 1560 622 1600 620Z', '#ffd694', .6)
    for x, y, w, h in ((1520, 655, 58, 7), (1462, 640, 34, 5), (1566, 683, 52, 8), (1490, 690, 30, 6), (1456, 664, 26, 5), (1556, 634, 36, 4), (1484, 708, 30, 5), (1560, 722, 40, 7)): s.path(lens(x, y, w, h), '#fff1c4', .9)

# ---- lighthouse
def tower(s):
    top, bot = 398, 722; hw = lambda y: 55 + 34 * max(0, (y - top) / (bot - top)) ** 1.7
    red, redd, wh, whd, pu, pud = '#ff5f7f', '#c23a78', '#f4f5ff', '#a9b0ee', '#6a3fc4', '#3a1d8a'
    # lantern: far railing, the phone in its two collars, the dome
    gy, ty, gr = 378, 334, 92
    s.line(f'M{CX-gr} {ty}{rim(CX, ty, gr, True)}', pud, 5)
    for a in (-60, -30, 0, 30, 60): x = CX + gr * math.sin(math.radians(a)); c = math.cos(math.radians(a)); s.line(f'M{n(x)} {n(ty+tilt(ty)*gr*c)}V{gy}', pud, 4)
    def roof():
        s.path(rr(CX-5, 48, 10, 34, 4), pu); s.dot(CX, 44, 10, '#ffd27a'); s.path(f'M{CX+1} 34A10 10 0 0 1 {CX+1} 54A15 15 0 0 0 {CX+1} 34Z', '#e0913f'); s.path(rr(CX-13, 68, 26, 11, 5), pu)
        s.path(f'M{CX-78} 152C{CX-76} 108 {CX-44} 82 {CX} 74{""}C{CX+44} 82 {CX+76} 108 {CX+78} 152Z', red)
        s.path(f'M{CX} 74C{CX+44} 82 {CX+76} 108 {CX+78} 152H{CX+27}C{CX+26} 112 {CX+16} 86 {CX} 74Z', redd)
        s.path(f'M{CX-78} 152C{CX-76} 108 {CX-44} 82 {CX} 74C{CX-40} 88 {CX-68} 112 {CX-70} 152Z', '#ffa3b0')
        s.path(drum(CX, 146, 84, 158, 84), pu); s.clip(drum(CX, 146, 84, 158, 84), lambda: s.path(f'M{CX+29} 120H{CX+90}V170H{CX+29}Z', pud))
        s.path(disc(CX, 158, 84), '#ffa95c'); s.path(drum(CX, 154, 36, 200, 36), pu); s.clip(drum(CX, 154, 36, 200, 36), lambda: s.path(f'M{CX+12} 130H{CX+40}V210H{CX+12}Z', pud))
    s.g('translate(0 -4)', roof)
    phone(s, CX, LAMP, 96, 0, lambda w, h: (s.path(f'M0 0H{w}V{h}H0Z', '#ffdf94'), s.path(ci(w/2, h*.47, w*.62), '#ffeebc'), s.path(ci(w/2, h*.47, w*.42), '#fffbea'), s.glider(w/2+1, h*.475, .29, 0)))
    s.path(drum(CX, 352, 60, 392, 60), pu); s.path(f'M{CX-60} 352{rim(CX, 352, 60)}V356{rimback(CX, 356, 60)}Z', '#ffcf86'); s.clip(drum(CX, 352, 60, 392, 60), lambda: s.path(f'M{CX+21} 330H{CX+70}V400H{CX+21}Z', pud))
    # gallery, seen from below
    s.path(drum(CX, 380, 100, 392, 100), '#8458dc'); s.clip(drum(CX, 380, 100, 392, 100), lambda: s.path(f'M{CX+35} 350H{CX+110}V400H{CX+35}Z', '#5631ac')); s.path(disc(CX, 392, 100), '#2c1570')
    # tower
    ys = [top + 34 + (bot - top - 34) * i / 5 for i in range(6)]; steps = 6
    side = lambda y0, y1, sg: [(CX + sg * hw(y0 + (y1 - y0) * i / steps), y0 + (y1 - y0) * i / steps) for i in range(steps + 1)]
    def band(y0, y1, c): s.path(f'M{n(CX-hw(y0))} {n(y0)}{rim(CX, y0, hw(y0))}' + smooth(side(y0, y1, 1), False)[1:].replace(' ', ' ', 1).join(('L', '')) + rimback(CX, y1, hw(y1)) + smooth(side(y1, y0, -1), False) + 'Z', c)
    whole = f'M{n(CX-hw(ys[0]))} {n(ys[0])}{rim(CX, ys[0], hw(ys[0]))}' + smooth(side(ys[0], ys[5], 1), False) + rimback(CX, ys[5], hw(ys[5])) + smooth(side(ys[5], ys[0], -1), False) + 'Z'
    s.path(whole, wh)
    for i in (1, 3): band(ys[i], ys[i+1], red)
    def shade():
        for f, g, c, o in ((.35, 1.1, '#3d2a9e', .4), (-1.1, -.9, '#fff', .45)):
            p = [(CX + hw(y) * f, y) for y in (420, 500, 580, 660, 740)]; q = [(CX + hw(y) * g, y) for y in (740, 660, 580, 500, 420)]; s.path(smooth(p) + smooth(q, False) + 'Z', c, o)
        s.path(drum(CX, 420, 62, 452, 59), '#3d2a9e', .5)          # the gallery's shadow
    s.clip(whole, shade)
    s.path(drum(CX, 398, 78, 432, 56), pu); s.clip(drum(CX, 398, 78, 432, 56), lambda: s.path(f'M{CX+27} 380L{CX+19} 440H{CX+90}V380Z', pud))
    s.path(f'M{CX-56} 432{rim(CX, 432, 56)}V438{rimback(CX, 438, 56.2)}Z', '#8f66e6')
    # windows and door
    for x, y in ((CX-14, 467), (CX-14, 577)):
        s.path(f'M{x-14} {y+18}V{y-8}A14 14 0 0 1 {x+14} {y-8}V{y+18}Z', pud); s.path(f'M{x-9} {y+13}V{y-8}A9 9 0 0 1 {x+9} {y-8}V{y+13}Z', '#ffd27a'); s.path(f'M{x-1.5} {y-17}h3v30h-3Z', pud); s.path(f'M{x-9} {y-3}h18v3h-18Z', pud); s.path(rr(x-18, y+16, 36, 7, 3), '#cfd4ff')
    x, y = CX - 14, 727
    s.path(f'M{x-30} {y}V{y-52}A30 30 0 0 1 {x+30} {y-52}V{y}Z', '#cfd4ff'); s.path(f'M{x-22} {y}V{y-52}A22 22 0 0 1 {x+22} {y-52}V{y}Z', '#5a33b0'); s.path(f'M{x+22} {y}V{y-52}A22 22 0 0 0 {x} {y-74}A38 38 0 0 1 {x+10} {y-48}V{y}Z', '#3a1d8a')
    s.path(ci(x, y-50, 8), '#ffd27a'); s.dot(x-13, y-26, 3.2, '#ffd27a'); s.path(rr(x-36, y-2, 72, 6, 2), '#dcc9ff'); s.path(rr(x-36, y+3, 72, 6, 2), '#7a55cc')
    # near railing
    for a in (-90, -64, -42, -21, 0, 21, 42, 64, 90):
        r = math.radians(a); x = CX + gr * math.sin(r); c = math.cos(r); s.line(f'M{n(x)} {n(gy-tilt(gy)*gr*c)}V{n(ty-tilt(ty)*gr*c)}', '#b48cff' if a < 30 else '#7d52d8', 4.5)
    s.line(f'M{CX-gr} {(ty+gy)/2}{rim(CX, (ty+gy)/2, gr)}', '#8f66e6', 3.5); s.line(f'M{CX-gr} {ty}{rim(CX, ty, gr)}', '#c7a6ff', 6.5)
def island(s):
    q = lambda c, *p: s.add(f'<path d="{poly(*p)}" fill="{c}" stroke="{c}" stroke-width="2" stroke-linejoin="round"/>')
    s.path(blob([(-40, 846), (70, 868), (180, 878), (300, 892), (430, 890), (560, 888), (690, 876), (826, 848), (700, 818), (400, 800), (90, 816)]), '#2c44b8')
    s.path(blob([(12, 842), (52, 856), (110, 855), (160, 864), (228, 862), (290, 873), (372, 868), (440, 876), (516, 872), (590, 874), (646, 862), (700, 864), (752, 856), (782, 842), (740, 830), (640, 820), (400, 800), (120, 822), (40, 830)]), '#a9c6ff')
    # a crag behind the tower
    q('#7349c6', (452, 712), (506, 676), (552, 660), (560, 712), (528, 742)); q('#3d2085', (552, 660), (604, 694), (634, 748), (672, 812), (668, 850), (600, 850), (528, 742), (560, 712)); q('#4c2a99', (552, 660), (578, 716), (560, 772), (528, 742), (540, 712))
    # boulders at either end
    q('#7d53d2', (36, 842), (56, 808), (88, 798), (98, 818), (84, 850)); q('#4f2b9c', (88, 798), (112, 814), (102, 850), (84, 850), (98, 818))
    q('#5d36ae', (640, 852), (654, 814), (694, 802), (704, 824), (690, 856)); q('#321872', (694, 802), (730, 820), (756, 846), (690, 856), (704, 824))
    # the rock itself: the level top, then its faces from left (lit) to right
    q('#a37cec', (190, 720), (238, 702), (300, 694), (452, 694), (500, 704), (530, 726), (472, 742), (420, 752), (318, 749), (250, 738))
    q('#8c62de', (190, 720), (250, 738), (216, 778), (152, 762)); q('#7349c6', (152, 762), (216, 778), (238, 804), (206, 856), (92, 846), (112, 792))
    q('#6b42bd', (250, 738), (318, 749), (330, 792), (238, 804), (216, 778)); q('#5c35ad', (318, 749), (420, 752), (434, 788), (398, 814), (330, 792)); q('#472592', (420, 752), (472, 742), (530, 726), (562, 774), (500, 802), (434, 788))
    q('#5832a6', (238, 804), (330, 792), (398, 814), (376, 864), (206, 856)); q('#442289', (398, 814), (434, 788), (500, 802), (514, 868), (376, 864)); q('#351a78', (500, 802), (562, 774), (612, 792), (642, 856), (514, 868))
    # steps from the door down to the water
    y, w = 744, 30; s.path(poly((CX+16, 750), (CX+34, 752), (CX+48, 866), (CX+26, 866)), '#3a1d80', .6)
    for k in range(9):
        h = min(11 + k * .75, 864 - y); x = CX - 14 - k * 1.2
        s.path(poly((x-w, y+4), (x+w, y+4), (x+w, y+h+1), (x-w, y+h+1)), '#7a55cc'); s.path(poly((x+w-9, y+4), (x+w, y+4), (x+w, y+h+1), (x+w-9, y+h+1)), '#4c2a99'); s.path(poly((x-w+1, y), (x+w-1, y), (x+w+1.5, y+4.5), (x-w-1.5, y+4.5)), '#c9b0fa')
        y += h; w += 1.8
    s.path(blob([(150, 862), (228, 856), (290, 867), (352, 860), (410, 869), (516, 865), (590, 868), (668, 858), (590, 874), (516, 873), (410, 878), (352, 870), (290, 876), (228, 864)]), '#e3edff')

# ---- the boat; origin amidships at the waterline, bow to the right
SN, SF = ((-226, -80), (-110, -44), (90, -34), (246, -128)), ((-192, -114), (-90, -92), (110, -92), (246, -128))   # near and far sheer
def N(t): return bez(SN, t)
def F(t): return bez(SF, t)
def hull(t, f): (a, b), (c, e) = N(t), bez(((-186, 26), (-60, 44), (80, 44), (176, 26)), t); return a + (c - a) * f + 20 * math.sin(math.pi * f) * t ** 6 - 5 * math.sin(math.pi * f) * (1 - t) ** 6, b + (e - b) * f
def at(fn, x):
    lo, hi = 0, 1
    for _ in range(30): m = (lo + hi) / 2; lo, hi = (m, hi) if fn(m)[0] < x else (lo, m)
    return fn(lo)[1]
def boat(s):
    T = [i / 12 for i in range(13)]; near, far = [N(t) for t in T], [F(t) for t in T]
    inside = smooth(near) + smooth(far[::-1], False) + 'Z'
    def inner():
        s.path(inside, '#6b2358'); wall = lambda d: [(x, y + d) for x, y in far]
        s.path(smooth(far) + smooth(wall(24)[::-1], False) + 'Z', '#a63c68'); s.line(smooth(wall(13)), '#7f2b5e', 2.5)
        for x in (-82, 178): y = at(F, x); s.path(poly((x-4, y), (x+4, y), (x+3, y+50), (x-5, y+50)), '#c9566e')
        for x0, x1 in ((-240, -100), (-62, 152)):         # stern seat and bench
            s.path(poly((x0+5, at(F, max(x0, -188))+15), (x1-5, at(F, x1)+15), (x1+4, -30), (x0-4, -30)), '#ffb873'); s.path(poly((x1-5, at(F, x1)+15), (x1+4, -30), (x1+10, -30), (x1, at(F, x1)+17)), '#8c2f5c')
        s.path(poly((-26, -80), (122, -80), (152, -30), (-52, -30)), '#ffe2bd')     # what the screen lights
        s.path(lens(48, -77, 104, 6), '#b5506a')
    s.clip(inside, inner); s.line(smooth(far), '#e08a5c', 7)
    s.path(poly(N(.88), F(.86), (246, -128)), '#ffc98a')
    laptop(s, 48, -87, 158, 0)
    # hull
    edge = [hull(1, f/6) for f in range(7)]; stern = [hull(0, f/6) for f in range(6, -1, -1)]
    side = smooth(near) + smooth(edge, False) + smooth([hull(t, 1) for t in T[::-1]], False) + smooth(stern, False) + 'Z'
    def planks():
        s.path(side, '#ff935c')
        s.path(smooth([hull(t, .54 - .52 * t ** 3.2) for t in T]) + 'L280-124L240 40' + smooth([(x + 40 * (i == 0), y + 20) for i, (x, y) in enumerate(hull(t, 1.1) for t in T[::-1])], False) + 'Z', '#cf4a6c')
        s.path(smooth([(x, y + 9) for x, y in near]) + smooth(near[::-1], False) + 'Z', '#b83f68')     # under the gunwale
        for f in (.36, .64): s.line(smooth([hull(t, f) for t in T]), '#a5345f', 3)
    s.clip(side, planks); s.line(smooth(edge), '#ffb873', 8)
    s.line(smooth([F(0), N(0)]), '#ffcf94', 9); s.line(smooth(near), '#ffe3b0', 10)
def oar(s):
    h, l, b = (-60, -106), (-83, -65), (-140, 36)
    a = math.atan2(b[1] - h[1], b[0] - h[0])
    def f():                                              # along +x from the handle
        s.path(rr(-1, -5, 25, 10, 4), '#5f31a8'); s.path(rr(-1, 0, 25, 5, (0, 0, 4, 4)), '#9a62e0'); s.path('M24-3.5H82Q96-12 120-12H170V12H120Q96 12 82 3.5H24Z', '#e0975a'); s.path('M24 .5H170V12H120Q96 12 82 3.5H24Z', '#ffe0a6')
    place = f'translate({h[0]} {h[1]}) rotate({n(math.degrees(a))})'
    s.g('translate(9 3) ' + place, lambda: s.path('M64-3.5H82Q96-12 120-12H164V12H120Q96 12 82 3.5H64Z', '#a5345f', .55))
    s.line(f'M{l[0]-11} {l[1]-8}Q{l[0]-12} {l[1]+9} {l[0]} {l[1]+9}T{l[0]+11} {l[1]-6}', '#cfd4ff', 5); s.line(f'M{l[0]} {l[1]+10}V{l[1]+20}', '#8a94ea', 6)
    s.g(place, f)

def caught(s, T):
    """What the edge of the beam has already reached: the corner of the lid and the bow."""
    c, e = s.id(), s.id(); far = [F(i / 12) for i in range(13)]; (ax, ay), (bx, by) = LO; wedge = f'M{ax} {ay}L{bx} {by}L1420 708V500H{ax}Z'
    s.defs.append(f'<clipPath id="{c}"><path transform="{T}" d="{rr(48-79, -87-LID, 158, 104, 5)}"/><path transform="{T}" d="{smooth([(x, y-3) for x, y in far])}L252 -128{smooth([(x+4, y) for x, y in (hull(1, f/6) for f in range(7))], False)}L-150 0Z"/></clipPath><clipPath id="{e}"><path d="{wedge}"/></clipPath>')
    s.path(wedge, '#ff9cac', .36, f'clip-path="url(#{c})"')
    s.add(f'<g clip-path="url(#{e})">'); s.g(T, lambda: (s.line(f'M-26 {n(-86-LID)}H122', '#fff0c4', 2.4), s.line(smooth([F(i / 12) for i in range(8, 13)]), '#fff0c4', 5), s.line(smooth([N(i / 12) for i in range(9, 13)]), '#fff6da', 10))); s.add('</g>')
def glints(s, x, y0, y1, w, c, m, op=.8):
    """A light's reflection on moving water: broken, straight below it."""
    y = y0; k = 0
    while y < y1: q = s.r.uniform(.55, 1) * w; s.path(lens(x + s.r.uniform(-.25, .25) * w, y, q, 3 + (y - y0) * .02), c, round(op * (1 - m * (y - y0) / (y1 - y0)), 2)); y += s.r.uniform(11, 17); k += 1

def find():
    s = S(33); sky(s)
    cloud(s, 1330, 140, .66, '#4a3fc0', '#372d9c'); cloud(s, 730, 96, .4, '#4238b2', '#322896')
    bank(s, -60, HZ+4, '#7746bd', (150, 40), (190, 58), (120, 30)); bank(s, 560, HZ+4, '#7a48c0', (120, 34), (170, 62), (130, 40), (90, 22)); bank(s, 900, HZ+4, '#7143b8', (110, 26), (190, 48), (150, 30))
    s.rings(CX, LAMP, [214, 152], '#ff9a6a', .15)
    s.path(f'M0 {HZ}H1600V1000H0Z', '#3450d6')
    wave(s, 622, 3, 90, '#2d47cb', 3); wave(s, 652, 5, 130, '#263dbd', 8, '#4f6be8', (1, 5, 6, 9)); wave(s, 694, 8, 180, '#2034ab', 5, '#4560de', (0, 3, 5)); wave(s, 748, 11, 240, '#1b2b98', 11, '#3b55d0', (2, 4, 5))
    beam(s); pool(s)
    T = f'translate({BX} {BY}) rotate({BR}) scale({BK})'
    s.g(T, lambda: (boat(s), s.cat(-150, -72, .42, True, 'hang', **LOOK), oar(s))); caught(s, T)
    wave(s, 804, 11, 460, '#172484', 2, '#3048bd', (0, 4))
    s.path(blob([(852, 805), (900, 809), (980, 813), (1090, 815), (1200, 814), (1300, 811), (1345, 806), (1404, 809), (1320, 824), (1120, 836), (940, 828)]), '#0e1760')
    s.path('M856 803Q900 811 968 811Q904 818 856 803ZM950 813Q1040 819 1130 815Q1040 824 950 813ZM1150 815Q1250 817 1352 801Q1262 825 1150 815Z', '#9dbcff')
    for x, y, w, h in ((1010, 824, 90, 4), (1230, 826, 74, 4), (1090, 836, 120, 4), (1010, 848, 60, 3)): s.path(lens(x, y, w, h), '#93406f', .8)
    s.path('M900 822Q962 834 1030 820Q962 842 900 822Z', '#5a78e0')
    glints(s, BX + 48 * BK, 844, 890, 62, '#8fd8ff', .6)
    island(s); tower(s)
    wave(s, 896, 14, 330, '#121b6c', 2, '#2a3fae', (0, 2, 4)); glints(s, BX + 48 * BK, 914, 952, 44, '#8fd8ff', .3, .5); wave(s, 956, 16, 400, '#0d1355', 9, '#22339a', (1, 3))
    glints(s, CX, 908, 996, 74, '#ffc978', .5, .85)
    return s
if __name__ == '__main__': open('../public/img/art/find.svg', 'w').write(find().svg())
