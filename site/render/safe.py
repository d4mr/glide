"""Is it safe? Two islands in the night sky, one rope bridge, and a padlock standing on it as the gatehouse.
Light: the moon, upper left. Camera a little above the ground, vanishing line through the lock (x = CX)."""
from world import *
CX, DEPTH = 778, 32                       # the lock's axis; how far up the picture the deck's far edge lies
LX, LY, RX, RY = 446, 664, 1110, 650      # where the deck lands, near edge
L0, L1, LOCKY = 672, 884, 728             # the level middle of the deck, under the lock
ROCK = dict(l='#cb739f', b='#a5528d', d='#77377c', s='#542566')
GOLD, GOLDD, GOLDL = '#ffc45e', '#e2793f', '#fff0b8'

def n1(v): return f'{v:.1f}'.rstrip('0').rstrip('.')
def pt(*p): return ' '.join(f'{n1(x)} {n1(y)}' for x, y in p)
def poly(p): return f'M{pt(*p)}Z'
def curve(p, closed=False):
    """A smooth line through points (Catmull-Rom)."""
    n = len(p); g = (lambda i: p[i % n]) if closed else (lambda i: p[max(0, min(n - 1, i))]); d = 'M' + pt(p[0])
    for i in range(n if closed else n - 1):
        a, b, c, e = g(i-1), g(i), g(i+1), g(i+2); d += 'C' + pt((b[0]+(c[0]-a[0])/6, b[1]+(c[1]-a[1])/6), (c[0]-(e[0]-b[0])/6, c[1]-(e[1]-b[1])/6), c)
    return d + ('Z' if closed else '')

# ---- islands
def edge(cx, cy, rx, ry): return lambda x: cy + ry * (1 - min(1, abs((x - cx) / rx)) ** 2.5) ** .4
def storey(s, y, tops, bots, tones, above=None):
    """One storey of rock: leaning facets between a level top and a broken lower edge. above: the lower edge of the storey over it, whose shadow falls here."""
    d = poly([(tops[0], y)] + bots + [(tops[-1], y)])
    def facets():
        for i, t in enumerate(tones):
            if t != 'b': s.path(poly([(tops[i], y), bots[i], bots[i+1], (tops[i+1], y)]), ROCK[t])
        if above: s.path(poly([(above[0][0] - 40, y - 40)] + [(a + 9, b + 16) for a, b in above] + [(above[-1][0] + 60, y - 40)]), ROCK['s'])
    s.path(d, ROCK['b']); s.clip(d, facets)
def island(s, cx, cy, rx, ry, storeys, lobes, vines):
    for y, tops, bots, tones, above in reversed(storeys): storey(s, y, tops, bots, tones, above)
    yf = edge(cx, cy, rx, ry); front = [(cx - rx * math.cos(math.pi * i / 20), yf(cx - rx * math.cos(math.pi * i / 20))) for i in range(21)]
    top = curve(front + [(x, 2 * cy - y) for x, y in reversed(front[1:-1])], True)
    y, tops, bots, *_ = storeys[0]; s.clip(poly([(tops[0], y)] + bots + [(tops[-1], y)]), lambda: s.path(curve([(x + 6, b + 46) for x, b in front[1:-1]]) + f'V{cy}H{cx-rx}Z', ROCK['s']))
    for v in vines: vine(s, *v)
    x = cx - rx; skirt = f'M{x} {cy}'; k = 2 * rx / sum(w for w, _ in lobes)
    for w, h in lobes: x2 = min(cx + rx, x + w * k); last = x2 > cx + rx - 1; first = x == cx - rx; skirt += 'C' + pt((x + 1, yf(x) + (16 if first else 14 + h)), (x2 - 1, yf(x2) + (16 if last else 14 + h)), (x2, yf(x2) + (0 if last else 13))); x = x2
    s.solid(skirt + 'Z', '#1fb489', '#128074', (-2, -10)); s.solid(top, '#45e09b', '#2cc78f', (-18, -7), '#b9ffd9', (3, 3.5))
def tuft(s, x, y, k=1): s.g(f'translate({x} {y}) scale({k})', lambda: (s.path('M-2 3Q-6-10-16-15-13-3-9 3-5 6-2 3ZM2 3Q8-9 17-12 14-2 9 3 5 6 2 3Z', '#1fb489'), s.path('M-5 3Q-5-14 2-25 6-12 6 3 0 8-5 3Z', '#a2f7cb')))
def flower(s, x, y, c): s.line(f'M{x} {y}q-1-7 1-14', '#128074', 2.6); s.dot(x + 1, y - 16, 5, c); s.dot(x + 1, y - 16, 2, '#fff3cf')
def stone(s, x, y, k, rot=0, grass=False):
    def f():
        s.path('M-30-12-12-24 16-22 31-6 18 14-2 28-22 12Z', ROCK['b']); s.path('M-30-12-12-24-4-2-22 12Z', ROCK['l']); s.path('M16-22 31-6 18 14-2 28 12-2Z', ROCK['d'])
        if grass: s.path('M-33-12Q-30-25-12-29 12-32 27-20 36-12 33-4 24 4 17-6 8 6-2-6-12 5-18-7-27 1-33-12Z', '#1fb489'); s.path('M-32-14Q-28-25-12-29 12-32 27-20 31-17 32-12 0-4-32-14Z', '#45e09b')
    s.g(f'translate({x} {y}) rotate({rot}) scale({k})', f)
def vine(s, x, y, l, a):
    p = [(x + math.sin(i * 1.3 + a) * 5, y + l * i / 5) for i in range(6)]; s.line(curve(p), '#17917c', 3.4)
    for i, (u, v) in enumerate(p[2:]):
        e = 1 if i % 2 else -1; q = [(4, -10), (15, -6), (11, 6)] if i < 3 else [(9, 4), (e * 2, 17), (-8, 6)]
        s.path('M' + pt((u, v)) + 'Q' + pt(*[(u + e * a, v + b) for a, b in q], (u, v)) + 'Z', '#45e09b' if e < 0 else '#23b98c')
def shadow(s, x, y, rx, ry, op=.45): s.add(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="#0c5a63" opacity="{op}"/>')
def tree(s, x, y, k):
    def f():
        s.solid('M-12 1Q-4-30-8-64H9Q6-30 15 1Q2 6-12 1Z', '#a3557f', '#6b2f6e', (-7, 0))
        s.solid('M-46-70Q-66-92-48-116-58-146-30-160-20-190 8-184 36-184 38-158 62-144 50-116 64-88 42-72 22-56 0-66-24-54-46-70Z', '#2cc78f', '#14907f', (-14, -16), '#a2f7cb', (4, 5)); s.line('M-30-116q3 9 11 6 3 9 13 4M2-146q3 9 11 6 3 8 12 3M4-94q3 8 10 5 3 8 12 2', '#17a07f', 3.6)
    s.g(f'translate({x} {y}) scale({k})', f)

# ---- the bridge
def deck(x):
    if x < L0: return LY + (LOCKY - LY) * (1 - (1 - (max(x, LX) - LX) / (L0 - LX)) ** 1.6)
    if x > L1: return RY + (LOCKY - RY) * (1 - (1 - (RX - min(x, RX)) / (RX - L1)) ** 1.6)
    return LOCKY
def far(x, y): return x + (CX - x) * .052, y - DEPTH
LUG, NP = LOCKY - 88, 30; PW = (RX - LX + 36) / NP                        # rope height at the lock; planks
POST = {-1: (424, 671), 1: (1133, 657)}                                   # near posts, in the grass in front of the deck's ends
def plank(i): return LX - 18 + (i + .5) * PW                              # the middle of a plank
def hand(side, x):
    """Height of the hand rope at x: hangs from its post to the ring on the lock."""
    x0, y0 = POST[side]; y0 -= 84; t = (x - x0) / (CX + side * 118 - x0); return y0 + (LUG - y0) * t + 16 * 4 * t * (1 - t)
def rope(s, d, back=False, w=7):
    s.line(d, '#8f4a5c' if back else '#b96a4a', w); s.g('translate(-.5 -1.2)', lambda: s.line(d, '#c98660' if back else '#ffdc98', w * .55))
def post(s, x, y, back=False):
    c, d, r = ('#b0603f', '#7c3a45', None) if back else ('#e8934f', '#a84f3e', '#ffd08a'); w = 7 if back else 8.5
    s.solid(f'M{x-w} {y-90}Q{x-w} {y-99} {x} {y-99}T{x+w} {y-90}V{y}Q{x} {y+6} {x-w} {y}Z', c, d, (-6, 0), r, (2.6, 2.6))
    s.line(''.join(f'M{x-w} {y-88+i*5}q{w} 3 {2*w} 0' for i in (0, 1, 2)), '#c98660' if back else '#ffe3ac', 3.8)
TIES = {-1: [i for i in (2, 4, 6, 8)], 1: [27, 25, 23, 21]}
def rail(s, side, back):
    x0, end = POST[side][0], CX + side * (60 if back else 119); xs = [x0 + (end - x0) * i / 6 for i in range(7)]; p = [(x, hand(side, x)) for x in xs]
    for i in TIES[side]:
        x = plank(i); a, b = (x, hand(side, x)), (x, deck(x) + 5)
        if back: a, b = far(x, a[1] - 5), far(x, deck(x))
        s.line('M' + pt(a, b), '#a8665a' if back else '#f5c27c', 3 if back else 4)
        if not back: s.dot(*b, 4.6, '#ffe3ac')
    rope(s, curve([(u, v - 5) for u, v in (far(*q) for q in p)] if back else p), back, 5 if back else 7)
    if not back: s.line(''.join(f'M{n1(plank(i))} {n1(hand(side, plank(i))-4.5)}v9' for i in TIES[side]), '#ffe9bf', 5.5)
def planks(s):
    r = random.Random(4); xs = [LX - 18 + PW * i / 2 for i in range(2 * NP + 1)]; s.line(curve([far(x, deck(x) + 4) for x in xs[3:-3:3]]), '#7c3a45', 5); tops = ''
    for i in range(NP):
        a = LX - 18 + i * PW + 1.4; b = a + PW - 2.8; o = r.uniform(-.4, .8); a_, b_ = (a, deck(a) + o), (b, deck(b) + o); A, B = far(a, deck(a)), far(b, deck(b)); t = poly([A, B, b_, a_]); tops += t
        s.path(poly([a_, b_, (b, b_[1] + 11), (a, a_[1] + 11)]), '#a84f3e'); s.path(t, r.choice(('#f2a35b', '#e9954f', '#f8b169'))); s.path(poly([A, (A[0] + 2.4, A[1]), (a + 2.4, a_[1]), a_]), '#ffd08a')
    x, y = CX + 96, LOCKY - 9                                             # the lock's shadow, on the wood only
    s.clip(tops, lambda: s.path(poly([(x - 200, y + 14), (x - 170, y - 30), (x + 42, y - 30), (x + 26, y + 14)]), '#8f4545'))
    s.g('translate(0 4)', lambda: rope(s, curve([(POST[-1][0], POST[-1][1] - 14)] + [(x, deck(x)) for x in xs[4:-3:4]] + [(POST[1][0], POST[1][1] - 14)]), False, 5))

# ---- the gatehouse
def gatehouse(s):
    w, h, y, t = 192, 166, LOCKY - 8, 22; x = CX - w // 2; Y = y - h
    low = f'V{y-16}Q{x+w} {y} {x+w-16} {y}H{x+16}Q{x} {y} {x} {y-16}Z'
    for a in (-1, 1): s.path(rr(CX + a * 102 - 9, LUG - 15, 18, 30, 5), '#7f88e0'); s.path(rr(CX + a * 102 - 9, LUG - 15, 18, 7, 4), '#dfe5ff')
    s.solid(f'M{x} {Y+24}Q{x} {Y-t} {x+44} {Y-t}H{x+w-44}Q{x+w} {Y-t} {x+w} {Y+24}{low}', '#ffe08c', '#f2a24c', (-22, 0), '#fff6d2', (3, 4))   # the top, seen from a little above
    R, q, cy, f = 68, 32, Y - 66, Y - 7; i = R - q                                                       # shackle: one bent bar, both feet in the lock
    for a in (-1, 1): s.add(f'<ellipse cx="{CX+a*(R-q/2)+3}" cy="{f+1}" rx="{q/2+7}" ry="8" fill="#b9553c"/>')
    s.solid(f'M{CX-R} {f}V{cy}A{R} {R} 0 0 1 {CX+R} {cy}V{f}Q{CX+R-q/2} {f+9} {CX+i} {f}V{cy}A{i} {i} 0 0 0 {CX-i} {cy}V{f}Q{CX-R+q/2} {f+9} {CX-R} {f}Z', '#cfd7ff', '#7f88e0', (-10, -8), '#ffffff', (4.5, 4.5))
    s.solid(f'M{x} {Y+24}Q{x} {Y} {x+36} {Y}H{x+w-36}Q{x+w} {Y} {x+w} {Y+24}{low}', GOLD, GOLDD, (-20, -16), GOLDL, (4.5, 4.5))
    k = Y + h * .47; s.solid(ci(CX, k, 54), '#8c3a50', '#5f2547', (5, 6)); s.solid(ci(CX, k, 44), '#5a2147', '#3f1540', (5, 6))
    hole = 'M-9 1A18 18 0 1 1 9 1L16 28Q16 32 12 32H-12Q-16 32-16 28Z'
    s.g(f'translate({CX} {k-3}) scale(1.12)', lambda: s.solid(hole, '#fff7d6', '#ffcf5c', (3, 4)))
    s.path(''.join(ci(a + 2, b + 2.5, 6.5) for a in (x + 21, x + w - 36) for b in (Y + 23, y - 34)), '#c9623a'); s.path(''.join(ci(a, b, 6) for a in (x + 21, x + w - 36) for b in (Y + 23, y - 34)), '#ffe9a6')
def rings(s):
    """Steel rings in the lock's lugs; the near hand ropes are tied to them."""
    for a in (-1, 1): x = CX + a * 111; s.add(f'<circle cx="{x}" cy="{LUG}" r="9.500" fill="none" stroke="#7f88e0" stroke-width="6"/>'); s.line(f'M{x-9} {LUG-3}A9.500 9.500 0 0 1 {x+3} {LUG-9}', '#fff', 3)
def knots(s):
    for a in (-1, 1): x = CX + a * 121; s.path(rr(x - 8, LUG - 8, 16, 17, 7), '#b96a4a'); s.path(rr(x - 8, LUG - 8, 14, 14, 6), '#ffe3ac'); s.line(f'M{x-2} {LUG-5}v8', '#e0a566', 2.4)

def key(s, x, y, k, rot):
    """A gold key hanging by its bow; origin is the point it hangs from."""
    d = 'M-7 36.700A19 19 0 1 1 7 36.700V86Q7 92 0 92T-7 86ZM0 8A11 11 0 0 0 0 30A11 11 0 0 0 0 8Z'
    s.g(f'translate({x} {y}) rotate({rot}) scale({k})', lambda: (s.path('M4 60H25V69H18V75H25V86H4Z', GOLDD), s.path(d, GOLD, extra='fill-rule="evenodd"'), s.path('M2 37H7V86Q7 92 0 92 2 90 2 86Z', GOLDD), s.line('M-15 19A15 15 0 0 1 0 4M-4 42V82', GOLDL, 3.4)))
def bank(s, y, c, seed):
    """A sea of cloud: round heads of unequal size."""
    r = random.Random(seed); x = -80; p = f'M-80 {H}V{y}'
    while x < W + 60: w = r.choice((70, 110, 150, 210, 260)) * r.uniform(.85, 1.15); y2 = y + r.uniform(-16, 16); p += f'A{w*.56:.0f} {w*.4:.0f} 0 0 1 {x+w:.0f} {y2:.0f}'; x += w
    s.path(p + f'V{H}Z', c)
def stars(s, n):
    """Stars, kept off the moon, the glider and the lock's window of sky."""
    clear = ((196, 172, 84), (590, 390, 120), (CX, 520, 150), (440, 420, 60)); m = 0
    while m < n:
        x, y = s.r.uniform(8, W - 8), s.r.uniform(8, 640); big = s.r.random() < .12
        if any(math.hypot(x - a, y - b) < c for a, b, c in clear) or (y > 520 and 30 < x < 1580) or (330 < x < 430 and y > 380) or (1080 < x < 1500 and 88 < y < 266) or (845 < x < 1035 and 85 < y < 182) or (190 < x < 335 and y > 370) or (1190 < x and y > 410): continue
        s.stars(1, x, y, x, y, big=1 if big else 0); m += 1

def safe():
    s = S(35); s.path('M0 0H1600V1000H0Z', s.grad([(0, '#0b0b4c'), (.62, '#3227a6'), (1, '#6638c4')]))
    stars(s, 78)
    s.rings(196, 172, [104, 146], '#ffe9b0', .08); s.solid(ci(196, 172, 62), '#ffe9b0', '#f3bd72', (-9, -7), inner=lambda: [s.dot(x, y, r, '#f6d08c') for x, y, r in ((176, 150, 11), (212, 186, 15), (182, 200, 6), (222, 142, 6))])
    cloud(s, 1290, 218, .74, '#3d33b4', '#2f2798'); cloud(s, 940, 150, .3, '#352ba4', '#2b2390')
    s.rings(CX, 590, [250, 190, 134], '#ffb95e', .085)
    bank(s, 905, '#5a36bd', 5); bank(s, 965, '#4c2ca9', 11)
    A = [(650, [58, 110, 180, 250, 316, 390, 454], [(88, 722), (136, 766), (204, 748), (266, 788), (322, 760), (378, 754), (424, 716)], 'lbldbd'),
         (715, [110, 152, 206, 268, 326, 388], [(138, 806), (172, 846), (212, 832), (262, 868), (306, 828), (352, 790)], 'lblbd'),
         (790, [160, 200, 244, 296, 330], [(184, 872), (214, 908), (242, 950), (272, 900), (300, 858)], 'lbdd')]
    B = [(640, [1098, 1150, 1216, 1290, 1362, 1432, 1500, 1556], [(1124, 712), (1168, 748), (1222, 728), (1286, 766), (1350, 738), (1424, 758), (1486, 734), (1526, 700)], 'lblbdbd'),
         (700, [1160, 1212, 1270, 1336, 1400, 1470], [(1186, 786), (1222, 818), (1272, 796), (1336, 836), (1392, 812), (1436, 768)], 'lblbd'),
         (780, [1200, 1240, 1290], [(1216, 840), (1240, 884), (1264, 828)], 'ld'), (790, [1310, 1352, 1384, 1404], [(1326, 858), (1352, 916), (1378, 880), (1398, 826)], 'lbd')]
    island(s, 255, 648, 215, 44, [a + (b,) for a, b in zip(A, (None, A[0][2], A[1][2]))], [(30, 0), (62, 34), (38, 16), (84, 44), (48, 20), (70, 36), (34, 14), (52, 26), (26, 0)], [(118, 690, 100, 0), (366, 690, 84, 2)])
    island(s, 1326, 634, 246, 46, [a + (b,) for a, b in zip(B, (None, B[0][2], B[1][2], B[1][2]))], [(38, 0), (50, 26), (90, 46), (44, 18), (66, 34), (36, 14), (80, 42), (54, 24), (34, 12), (30, 0)], [(1466, 680, 96, 1)])
    for a in ((92, 846, .85, -12), (354, 902, .95, 14, True), (318, 962, .42, 0), (130, 912, .42, 30), (1140, 842, .85, -8, True), (1184, 912, .42, -20), (1452, 868, .6, 25)): stone(s, *a)
    # bridge, back to front
    for side, (x, y) in POST.items(): shadow(s, x - side * 20 + 3, y - 37, 11, 4); shadow(s, x + 5, y + 2, 14, 4); rail(s, side, True); post(s, x - side * 20, y - 38, True)
    planks(s); gatehouse(s); rings(s)
    for side, (x, y) in POST.items():
        px = x + side * 35; shadow(s, px + 6, y + 6, 11, 3)
        rope(s, f'M{px} {y-1}L{x} {y-84}', w=6); s.line(f'M{px-side*2} {y+5}l{side*5}-14', '#a84f3e', 9); s.line(f'M{px-side*2-1.5} {y+4}l{side*5}-13', '#e8934f', 4); rail(s, side, False); post(s, x, y)
    knots(s)
    # the phone's island
    shadow(s, 284, 659, 82, 9); phone(s, 262, 524, 128, 0, pad(s, [(x, y, c, r * 1.35, o) for x, y, c, r, o in swipe(.66, .43, .34, -.14, C, 5)], step=9.6))
    shadow(s, 134, 657, 50, 9); s.cat(124, 654, .42, flip=True, tail='curl')
    for a in ((204, 667, .8), (322, 666, .85), (100, 676, .6), (376, 640, .55)): tuft(s, *a)
    flower(s, 186, 680, '#ff8fc8'); flower(s, 346, 678, '#ffd08a'); flower(s, 358, 672, '#ff8fc8')
    # the Mac's island
    shadow(s, 1520, 618, 30, 5); tree(s, 1510, 616, 1.02)
    shadow(s, 1358, 656, 168, 7); laptop(s, 1348, 640, 272)
    for a in ((1206, 668, .7), (1452, 672, .8), (1548, 646, .6)): tuft(s, *a)
    flower(s, 1226, 672, '#ffd08a'); flower(s, 1532, 656, '#ff8fc8')
    s.trail([(346, 446), (400, 392), (450, 436), (516, 378)], '#fff', 11, 5)
    s.line('M594 366Q594 400 588 430', '#dfe5ff', 3); s.glider(590, 334, .82, 6); key(s, 588, 424, .92, 8)
    fade(s, .15); return s
if __name__ == '__main__': open('../public/img/art/safe.svg', 'w').write(safe().svg())
