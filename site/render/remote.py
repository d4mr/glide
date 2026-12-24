"""Now playing on your Mac. A record sets like a sun behind night hills; a skyline of sound bars stands on the lake shore.

Skeleton: record centre (800, 470), radius 370, far crest crosses it at y 696 (a fifth hidden), shore at y 812, water below.
Key light: warm, from the upper left. Rims face it, shadow sides are on the right. The glow rings are the record's own."""
from world import *
CX, CY, R = 800, 470, 370
LIGHT = -128                      # degrees: where the light sits, seen from the record's hub
SHORE = 812
ORX, ORY, TILT = 522, 166, -12    # the orbit


def f1(v): return f'{v:.1f}'.rstrip('0').rstrip('.')
def pol(r, a, x=CX, y=CY): a = math.radians(a); return x + r * math.cos(a), y + r * math.sin(a)
def mix(a, b, t): return '#' + ''.join(f'{round(int(a[i:i+2], 16) * (1 - t) + int(b[i:i+2], 16) * t):02x}' for i in (1, 3, 5))


def curve(pts):
    """A smooth line through the points (Catmull-Rom)."""
    p = [pts[0]] + pts + [pts[-1]]; d = f'M{f1(pts[0][0])} {f1(pts[0][1])}'
    for a, b, c, e in zip(p, p[1:], p[2:], p[3:]):
        d += f'C{f1(b[0]+(c[0]-a[0])/6)} {f1(b[1]+(c[1]-a[1])/6)} {f1(c[0]-(e[0]-b[0])/6)} {f1(c[1]-(e[1]-b[1])/6)} {f1(c[0])} {f1(c[1])}'
    return d


def ridge(s, pts, base, rim, near=6, far=1.2, bottom=H + 20):
    """A hill: a smooth crest, its rim thick next to the glowing record and thin away from it."""
    s.path(curve(pts) + f'V{bottom}H{pts[0][0]}Z', rim)
    low = [(x, y + far + near * math.exp(-((x - CX) / 430) ** 2)) for x, y in pts]
    s.path(curve(low) + f'V{bottom}H{pts[0][0]}Z', base)


def arc(r, a0, a1):
    (x0, y0), (x1, y1) = pol(r, a0), pol(r, a1); return f'M{f1(x0)} {f1(y0)}A{f1(r)} {f1(r)} 0 0 1 {f1(x1)} {f1(y1)}'


# --- the record
TRACKS = [(350, 294), (278, 246), (230, 174)]     # outer and inner radius of each track; smooth vinyl between them
def record(s):
    def ring(r, c, w): s.add(f'<circle cx="{CX}" cy="{CY}" r="{f1(r)}" fill="none" stroke="{c}" stroke-width="{f1(w)}"/>')
    s.path(ci(CX, CY, R), '#ffd3a3'); x, y = pol(4.5, LIGHT + 180); s.path(ci(f0(x), f0(y), R - 4.5), '#1a0b4b')    # lit edge
    for a, b in TRACKS: ring((a + b) / 2, '#261168', a - b)
    # light: two fans, one towards the light and one away; every groove catches it a little differently
    r = random.Random(11); r1 = r.uniform
    for a, b in TRACKS:
        n = round((a - b) / 8); st = (a - b) / n
        for i in range(1, n): ring(a - i * st, '#1a0b4b', 1.5)
        for turn, tones in ((0, ('#3d2194', '#5f3bc2', '#9670f0')), (180, ('#34198a', '#4a2ba6', '#6845cc'))):
            for i in range(n):
                m = a - (i + .5) * st; j = 1.8 * math.sin(i * 1.1 + a) + r1(-.5, .5)
                for h, c in zip((21, 13, 5.5), tones): s.line(arc(m, LIGHT + turn - h + j + r1(-1, 1), LIGHT + turn + h + j + r1(-1, 1)), c, f1(st - 1.5))
    # the label: flat paper; a glider over the spindle, three bars under it, and the same fans of light
    s.path(ci(CX, CY, 136), '#120638'); s.path(ci(CX, CY, 127), '#ff8a57'); ring(110, '#ffdca8', 3.5); s.path(ci(CX, CY, 92), '#d9476f')
    for t in (0, 180):
        (x0, y0), (x1, y1) = pol(127, LIGHT + t - 21), pol(127, LIGHT + t + 21); s.path(f'M{CX} {CY}L{f1(x0)} {f1(y0)}A127 127 0 0 1 {f1(x1)} {f1(y1)}Z', '#ffd9a0', .3 if t == 0 else .18)
    s.glider(CX - 1, CY - 47, .34, 0)
    for i, h in enumerate((14, 26, 38, 22, 30, 16)): s.path(rr(CX - 41 + i * 15, CY + 46 - h / 2 + 2, 7, h, 3.5), '#ffdca8')
    s.path(ci(CX, CY, 11), '#120638')


# --- the sound bars
CYAN, PINK, AMBER = ('#6ed1ff', '#2f86d6', '#d6f3ff'), ('#ff70bd', '#c0368c', '#ffc9e6'), ('#ffbd57', '#e2742f', '#ffe9b8')
PHRASES = [(CYAN, (64, 132, 214, 176, 306, 232, 188, 118, 74, 48, 30)), (PINK, (44, 34, 66, 52, 98, 128, 92, 106, 62, 46, 30)),
           (AMBER, (42, 32, 56, 40, 74, 52, 108, 88, 172, 244, 198, 146, 84))]    # three phrases, each swelling to one tall beat
WATER = SHORE + 12
def bars(): return [(56 + i * 38, h, c) for i, (h, c) in enumerate((h, c) for c, hs in PHRASES for h in hs)]
def skyline(s):
    for x, h, c in bars():
        s.path(ci(x + 5, SHORE, 15, 4), '#160744')
        s.solid(f'M{x-12} {SHORE}V{SHORE-h+12}A12 12 0 0 1 {x+12} {SHORE-h+12}V{SHORE}Z', c[0], c[1], (-7, 0), c[2], (3, 3))
def mirror(s, water):
    """Each bar again in the water: whole at the shore, then broken into ripples that get flatter and dimmer."""
    r = random.Random(8)
    for x, h, c in bars():
        l = f0(h * .3 + 6); deep = '#ff8650' if c is AMBER else c[0]; s.path(f'M{x-12} {WATER}V{f0(WATER+l-10)}A12 10 0 0 0 {x+12} {f0(WATER+l-10)}V{WATER}Z', mix(deep, water, .5)); y = WATER + l + 7; end = WATER + h * .72 + 8; i = 0
        while y < end and i < 6:
            t = 10 - i * 1.1; w = 27 - 3.4 * i; dx = (-1) ** i * r.uniform(1, 4)
            s.line(f'M{f0(x - (w - t) / 2 + dx)} {f0(y + t / 2)}h{f0(w - t)}', mix(deep, water, .56 + .06 * i), f0(t)); y += t + 7 + 1.5 * i; i += 1
def glitter(s, water):
    """The record's glow on the lake: ripples in a path towards us, and a few quiet ones beside it."""
    def lens(x, y, w, h, c): s.path(f'M{x-w/2} {y}Q{x} {y-h} {x+w/2} {y}Q{x} {y+h} {x-w/2} {y}Z', c)
    for x, y, w in ((400, 930, 150), (510, 968, 190), (356, 986, 120), (1060, 918, 130), (1010, 962, 110), (60, 972, 90), (560, 902, 90)): lens(x, y, w, 5, mix('#7a3fd0', water, .62))
    for y, x, w, k in ((882, 826, 60, .55), (896, 838, 124, .42), (910, 872, 96, .48), (925, 790, 214, .32), (940, 884, 124, .46), (943, 722, 110, .5), (958, 806, 268, .36), (975, 706, 150, .52), (977, 908, 156, .5), (992, 804, 250, .44)):
        lens(x, y, w, 8, mix('#ff6f86', water, k))
def f0(v): return round(v, 1)


# --- the orbit
def orbit(t):
    a, k = math.radians(t), math.radians(TILT); x, y = ORX * math.cos(a), ORY * math.sin(a)
    return CX + x * math.cos(k) - y * math.sin(k), CY + x * math.sin(k) + y * math.cos(k)
def heading(t): (x0, y0), (x1, y1) = orbit(t + .5), orbit(t - .5); return math.degrees(math.atan2(y1 - y0, x1 - x0))
def dots(s, front, flyers, n=94):
    """A closed ring of n dots, larger near us, brighter behind each glider. flyers: (t, degrees left clear behind it, and ahead)."""
    ts = [180 - i / 10 for i in range(3601)]; ps = [orbit(t) for t in ts]; L = [0]
    for p, q in zip(ps, ps[1:]): L.append(L[-1] + math.dist(p, q))
    k = 0
    for i in range(n):
        while L[k] < L[-1] * (i + .5) / n: k += 1
        t = ts[k]; near = (1 + math.sin(math.radians(t))) / 2; o = .36
        if (t > 0) != front: continue
        for f, behind, ahead in flyers:
            d = (t - f + 180) % 360 - 180
            if -ahead < d < behind: o = 0; break
            if 0 < d < 120: o = max(o, 1 - .64 * d / 120)
        if o: s.dot(*ps[k], 2.4 + 3.6 * near, mix('#a184dc', '#ffffff', (o - .36) / .64) if front else '#fff', 1 if front else o)
def fly(s, t, k, colours=(), left=False):
    """A glider on the orbit, nose along it. Its own axis runs from (-35, 33) to (100, -60)."""
    x, y = orbit(t); h = heading(t)
    if left: h = 180 - h
    s.g(f'translate({f1(x)} {f1(y)}) scale({-k if left else k} {k}) rotate({f1(h + 34.6)}) translate(-20 6)', lambda: s.glider(0, 0, 1, 0, *colours))


def remote():
    s = S(23); s.path('M0 0H1600V1000H0Z', s.grad([(0, '#150a4a'), (.4, '#3f1785'), (.72, '#a33591'), (1, '#e0567a')]))
    for _ in range(90):
        x, y = s.r.uniform(0, W), s.r.uniform(0, 540); q = s.r.random(); c = s.r.choice(('#fff', '#ffd9a0', '#a8d8ff')); o = s.r.uniform(.45, 1)
        if math.dist((x, y), (CX, CY)) > 590: s.dot(x, y, 1.3 + 2 * q * q, c, o)
    for r, c, o in ((700, '#8a2fa8', .3), (580, '#b83a98', .42), (480, '#f0607f', .5), (416, '#ff9a5e', .85)): s.add(f'<circle cx="{CX}" cy="{CY}" r="{r}" fill="{c}" opacity="{o}"/>')
    for x, y, q in ((150, 214, 13), (62, 470, 8), (1478, 196, 12), (1546, 420, 8), (230, 60, 7)): s.path(f'M{x} {y-q}Q{x} {y} {x+q} {y}Q{x} {y} {x} {y+q}Q{x} {y} {x-q} {y}Q{x} {y} {x} {y-q}Z', '#ffe6bd')
    F, B = 58, 336; fl = ((F, 9, 16), (B, 9, 13))
    dots(s, False, fl); fly(s, B, .56, ('#e4f8ff', '#9be0ff', '#2f7fe0', '#5cb8f5'), True)
    record(s)
    ridge(s, [(-60, 650), (120, 616), (330, 668), (560, 708), (800, 694), (1010, 716), (1210, 668), (1320, 654), (1480, 712), (1660, 694)], '#6a2a9c', '#f0708c')
    ridge(s, [(-60, 716), (140, 742), (360, 720), (600, 766), (860, 742), (1120, 770), (1360, 738), (1660, 752)], '#46198a', '#7a35ae', 3)
    water = '#25105f'; s.path(f'M0 {SHORE-8}H1600V1000H0Z', water)
    glitter(s, water); mirror(s, water)
    s.path(f'M0 {SHORE-14}Q400 {SHORE-20} 800 {SHORE-14}T1600 {SHORE-14}V{WATER}H0Z', '#321474'); skyline(s)
    dots(s, True, fl); fly(s, F, 1)
    ridge(s, [(1010, 1050), (1120, 962), (1260, 866), (1380, 813), (1480, 803), (1580, 808), (1700, 836)], '#180845', '#4a2a9e', 5, 3)
    s.cat(1482, 811, .72, True, tail='curl')
    return s
if __name__ == '__main__': open('../public/img/art/remote.svg', 'w').write(remote().svg())
