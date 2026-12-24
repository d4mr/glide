"""Three fingers up. Light: the key comes from the upper left; every fingertip is also lit by its own dots.
A right hand seen from its back, traced over a posed skeleton: every finger is bones, joints and half-widths."""
from world import *
N = lambda v: f'{v:.1f}'.rstrip('0').rstrip('.')
def rpoly(pts):
    """A closed outline of straight edges; each corner (x, y, r) is rounded by r, or sharp at 0."""
    n = len(pts); d = ''
    for i in range(n):
        x, y, r = (*pts[i], 0)[:3]; o = []
        for q in (pts[i - 1], pts[(i + 1) % n]): l = max(.01, math.dist((x, y), q[:2])); k = min(r, l * .5) / l; o.append((x + (q[0] - x) * k, y + (q[1] - y) * k))
        a, b = o; d += ('L' if i else 'M') + f'{N(a[0])} {N(a[1])}' + (f'Q{N(x)} {N(y)} {N(b[0])} {N(b[1])}' if r else '')
    return d + 'Z'
class Bones:
    """One finger as bones: joints p and half-widths r. Straight along each bone, a soft corner at each joint, a little waist between."""
    def __init__(f, *j, corner=9):
        f.q = corner; f.p = [q[:2] for q in j]; f.r = [q[2] for q in j]; f.d = []
        for a, b in zip(f.p, f.p[1:]): l = math.dist(a, b); f.d.append(((b[0] - a[0]) / l, (b[1] - a[1]) / l))
        f.n = [(-y, x) for x, y in f.d]; f.k = len(f.d)
    def j(f, i, v, d=0):
        """Beside joint i: v = -1 left edge, 1 right edge, d pixels more to the right."""
        a, b = f.n[max(0, i - 1)], f.n[min(f.k - 1, i)]; m = (v * f.r[i] + d) / (1 + a[0] * b[0] + a[1] * b[1]); return f.p[i][0] + (a[0] + b[0]) * m, f.p[i][1] + (a[1] + b[1]) * m
    def b(f, i, t, v, d=0):
        """On bone i, t along it."""
        w = v * (f.r[i] + (f.r[i + 1] - f.r[i]) * t - 5.2 * t * (1 - t)) + d; (x, y), (X, Y), n = f.p[i], f.p[i + 1], f.n[i]; return x + (X - x) * t + n[0] * w, y + (Y - y) * t + n[1] * w
    def tip(f, u, v):
        """Past the last joint: u along, v across, in half-widths."""
        r, d, n = f.r[-1], f.d[-1], f.n[-1]; return f.p[-1][0] + (d[0] * u + n[0] * v) * r, f.p[-1][1] + (d[1] * u + n[1] * v) * r
    def side(f, v, d=0, a=0):
        o = []
        for i in range(a, f.k): o += [(*f.b(i, .5, v, d), 50), (*f.j(i + 1, v, d), f.q)]
        return o[:-1]
    def out(f):
        r = f.r[-1]; return [f.j(0, -1)] + f.side(-1) + f.cap(1) + f.side(1)[::-1] + [f.j(0, 1)]
    def cap(f, k):
        """The round end, a little flattened: eight-sided before rounding."""
        r = f.r[-1] * k; return [(*f.tip(.42 * k, -k), r * .5), (*f.tip(k, -.55 * k), r * .5), (*f.tip(k, .55 * k), r * .5), (*f.tip(.42 * k, k), r * .5)]
    def halo(f, w, a=.35, b=.6):
        """The dots' own light round the fingertip, thickest at the very end."""
        i = f.k - 1; r = f.r[-1]; k = 1 - w / r
        return rpoly([f.b(i, a, -1, -.6)] + f.cap(1.02) + [f.b(i, b, 1, .6), (*f.tip(0, k + .1), 12)] + f.cap(k)[::-1] + [(*f.tip(0, -k - .1), 12)])
    def rim(f, w, a, t0, z, t1, v=-1):
        """The key light along one edge, from bone a at t0 to bone z at t1."""
        o = lambda q: [(*f.b(a, t0, v), 0)] + [(*f.j(i, v, q), f.q) for i in range(a + 1, z + 1)] + [(*f.b(z, t1, v), 0)]
        return rpoly(o(0) + o(-v * w)[1:-1][::-1])
    def crease(f, i, t, w, c=-.18, h=5):
        a, m, b = f.b(i, t, c - w), f.b(i, t, c), f.b(i, t, c + w); d = f.d[i]; return f'M{N(a[0])} {N(a[1])}Q{N(m[0]+d[0]*h)} {N(m[1]+d[1]*h)} {N(b[0])} {N(b[1])}'
SHADE, DEEP, CREASE, MIDT = '#b04f5e', '#8a3a58', '#c4684f', '#cd7057'
INDEX = Bones((743, 673.7, 29), (705.3, 550.7, 27), (693, 490, 24), (687.3, 447.7, 19.5)); MID = Bones((800, 664.7, 29), (786.3, 522, 27.6), (791, 452.7, 24.6), (798, 414.7, 20)); RING = Bones((857.3, 670.3, 28), (880.7, 540, 26), (903.3, 476, 23), (921.3, 441.3, 19))
LITTLE = Bones((913, 688.7, 25), (*(955, 596), 22)); CURL = Bones((*(955, 596), 21), (*(975, 598), 20), (*(979, 628), 17), corner=20)
THUMB = Bones((795, 856.7, 42), (709.7, 769.3, 32.5), (656, 708.7, 30.5), (631.3, 670.3, 23.5))
TIPS = [(INDEX, C, '#a5e4ff'), (MID, P, '#ff9fd3'), (RING, A, '#ffd58a')]
WEBS = [(761, 619), (831, 621), (900, 650)]; VALLEYS = [(777, 672), (833, 674), (888, 692)]   # between the fingers: the skin's edge, and where the hollow between the knuckles ends
def palm():
    f = [INDEX, MID, RING, LITTLE]; o = [(787, 1010), (787, 925, 20), (772, 884, 40), (741, 777, 60), (710, 680, 16), (*INDEX.b(0, .35, -1), 20), INDEX.b(0, .8, -1, .8)]
    for a, b, w in zip(f, f[1:], WEBS): o += [a.b(0, .9, 0), a.b(0, .9, 1, -.8), (*a.b(0, .62, 1), 30), (*w, 9), (*b.b(0, .62, -1), 30), b.b(0, .9, -1, .8)]
    return o + [LITTLE.b(0, .6, 0), LITTLE.b(0, .45, 1), (943, 682, 16), (958, 730, 30), (953, 866, 45), (930, 908, 24), (934, 1010)]
def body(): return rpoly([(830, 945), (800, 940), (764, 896, 26), (679, 792, 26)] + THUMB.out()[3:-2]) + rpoly([THUMB.b(1, .95, 0), THUMB.b(1, .95, 1, -.8), (*THUMB.b(1, .55, 1), 30), (725, 737, 12), (722, 700), (775, 860)]) + rpoly(palm()) + ''.join(rpoly(f.out()) for f in (INDEX, MID, RING, LITTLE))
def nail(s, f, c, w, u0=-.42, u1=.74):
    g = lambda u, v: f.tip(u, c + v * w); d = rpoly([(*g(u0, -.86), 9), (*g(.35, -1), 9), (*g(u1, -.8), 7), (*g(u1, .8), 7), (*g(.35, 1), 9), (*g(u0, .86), 9)])
    s.path(d, '#ffd9c6'); s.clip(d, lambda: s.path(rpoly([g(u0 - .2, .3), (*g(.3, .5), 14), g(1, .35), g(1, 2), g(u0 - .2, 2)]), '#e8a99f'))
SLEEVE = 'M757 1040L764 950L950 944L968 1040Z'; CUFF = 'M762 973L760 939Q760 928 770 925Q852 896 939 908Q949 910 950 921L955 955Q956 967 945 966Q856 956 775 983Q763 986 762 973Z'
def silhouette(s, c, op):
    s.add(f'<g opacity="{op}">'); [s.path(d, c) for d in (body(), rpoly(CURL.out()), SLEEVE, CUFF)]; s.add('</g>')
def hand(s):
    # the little finger is bent: its far bones lie behind the first one, turned away from the light
    c = rpoly(CURL.out()); s.path(c, DEEP); s.clip(c, lambda: s.path(CURL.rim(7, 0, .1, 1, .35), '#cd7057'))
    b = body(); s.path(b, SKIN)
    def inside():
        # the hollow between thumb and hand, under the edge of the hand's back
        s.path(rpoly([THUMB.tip(1.1, .5), (*THUMB.tip(0, .42), 14), (*THUMB.j(2, .4), 16), (*THUMB.b(1, .5, .45), 20), (*THUMB.j(1, .5), 24), (752, 838, 30), (773, 893), (742, 777, 60), (712, 684), (716, 700), THUMB.j(2, 1.7), THUMB.tip(1.2, 1.5)]), SHADE)
        s.path(rpoly([(787, 1010)] + palm()[1:7] + [(790, 700), (800, 900)]), SKIN)
        for f, w, v in zip((INDEX, MID, RING), WEBS, VALLEYS):
            s.path(rpoly([v, (*f.b(0, .42, .5), 30), (*f.b(0, .75, .36), 20), (*f.j(1, .46), 8), (*f.b(1, .3, .34), 14), (*f.b(1, .7, .34), 14), (*f.j(2, .46), 8), (*f.b(2, .5, .36), 12), f.tip(.95, .62), f.tip(.95, 1.4), f.tip(0, 1.1), *[(*q, 12) for q in (f.j(2, 1, 1), f.j(1, 1, 1))], f.b(0, .68, 1, 1), (w[0] + 3, w[1] - 6)]), SHADE)
        s.path(rpoly([LITTLE.tip(1.1, .5), (*LITTLE.tip(.1, .35), 14), (*LITTLE.b(0, .5, .3), 20), (928, 690, 20), (934, 745, 40), (928, 850, 45), (902, 905, 30), (904, 1010), (1000, 1010), (1000, 560)]), SHADE)
        for (x, y), t in zip((INDEX.p[0], MID.p[0], RING.p[0], LITTLE.p[0]), (-14, -4, 10, 24)): s.path('M-17 -5Q0 -17 17 -5Q0 -10 -17 -5Z', MIDT, extra=f'transform="translate({x-5:.0f} {y+1:.0f}) rotate({t})"')
        for f, *_ in TIPS:
            for i, t, w in ((0, .93, .4), (1, .1, .36), (1, .97, .32)): s.line(f.crease(i, t, w), CREASE, 2.6)
        s.line(LITTLE.crease(0, .9, .36, -.25), CREASE, 2.6)
        for t in (.9, 1.02): s.line(THUMB.crease(1, t, .3, -.3), CREASE, 2.6)
        for (f, *_), t in zip(TIPS, (.4, .7, .7)): s.path(f.rim(4.5, 0, t, 2, .5), SKINL)
        s.path(rpoly([THUMB.tip(0, -1), (*THUMB.j(2, -1), 9), (*THUMB.b(1, .5, -1), 50), (679, 792, 26), (735, 861), (685, 789, 26), (*THUMB.b(1, .5, -1, 5), 30), (*THUMB.j(2, -1, 5), 15)]), SKINL); s.path(LITTLE.rim(4, 0, .5, 0, .99), SKINL)
        for f, c, l in TIPS: s.path(f.halo(7), l)
    s.clip(b, inside)
    for f, *_ in TIPS: nail(s, f, -.13, .5)
    nail(s, THUMB, -.42, .4)
    # the sleeve: a ribbed cuff, nearer to us than the wrist
    s.clip(SLEEVE, lambda: (s.path('M690 930H990V1040H690Z', '#3b63ee'), s.path('M925 930H990V1040H942Z', '#2539ac'), s.path('M740 960L770 992Q856 966 960 976V940Z', '#2539ac'), s.path('M764 950L757 1040H764L771 950Z', '#7fa0ff')))
    def knit():
        s.path('M915 880Q926 920 928 990H990V880Z', '#3f58d6')
        for i in range(10): t = (i + .7) / 10.4; x = 762 + 188 * t; y = 926 - 52 * t * (1 - t) * 1.35 - 15 * t; s.line(f'M{N(x)} {N(y+9)}L{N(x+1+4*t)} {N(y+45)}', '#5478ee' if x < 920 else '#3449bd', 3)
        s.path('M750 990L760 939Q760 928 770 925Q852 896 939 908Q852 903 774 931Q766 934 766 943L768 990Z', '#c3d3ff')
    s.path(CUFF, '#6f93ff'); s.clip(CUFF, knit)
def paper(s, x, y, k, rot, light, dark, deep, mid):
    """A folded dart seen from above: two equal wings, a valley along the middle; the wing away from the light is darker."""
    def f():
        s.path('M0-108L-20 50H-15L0 74 15 50Z', deep); s.path('M0-108V74L15 50H20Z', mid); s.path('M0-110L-84 66-15 50Z', light); s.path('M0-110L84 66 15 50Z', dark)
    return s.g(f'translate({x} {y}) rotate({rot}) scale({k})', f)
def bez(p, t): q = 1 - t; return tuple(q**3*p[0][i] + 3*q*q*t*p[1][i] + 3*q*t*t*p[2][i] + t**3*p[3][i] for i in (0, 1))
def dots(s, trails, step=36, base='#5648bd'):
    """The field. Every dot within reach of a trail swells and takes its colour: strongest at the fingertip, gone by the glider."""
    lines = [([(bez(p, i / 60), i / 60) for i in range(61)], c) for p, c in trails]; lots = {}
    for j in range(29):
        for i in range(-22, 23):
            x, y = 800 + i * step, 10 + j * step; best, col = 0, base
            for pts, c in lines:
                d, t = min((math.dist((x, y), p), t) for p, t in pts); f = math.exp(-(d / (74 - 34 * t)) ** 2 * 1.5) * (1 - .8 * t ** 1.1)
                if f > best: best, col = f, c
            if best > .09: q = round(best * 9) / 9; key = (col, round(6 + 17 * q, 1), round(.45 + .55 * min(1, q * 1.5), 2))
            else: e = math.dist((x, (y - 460) * 1.3), (800, 0)); key = (base, 6, max(.25, round(1.05 - e / 1100, 1)))
            lots.setdefault(key, []).append(f'M{x} {y}h.01')
    for (c, w, o), l in lots.items(): s.line(''.join(l), c, w, o)
def gestures():
    s = S(9); s.path('M0 0H1600V1000H0Z', s.grad([(0, '#0a0838'), (.55, '#1d1373'), (1, '#4a1f9c')]))
    s.rings(800, 470, [760, 540, 340], '#6a5cff', .07)
    tp = [f.p[-1] for f, *_ in TIPS]; ends = [((488, 264), (622, 380), (520, 330)), ((800, 266), (800, 360), (800, 300)), ((1112, 264), (980, 380), (1082, 330))]
    trails = [((t, a, b, e), c) for t, (e, a, b), (_, c, _) in zip(tp, ends, TIPS)]
    for (x, y), (_, c, _) in zip(tp, TIPS): s.rings(N(x), N(y), [58, 41], '#ff9a4d' if c == A else c, .15)
    dots(s, trails)
    fly = [(416, 180, -36, '#e6f8ff', C, '#1b7fc9', '#3ba6ea'), (800, 146, 0, '#ffe8f5', P, '#b52f8c', '#dd4aa6'), (1184, 180, 36, '#fff3da', A, '#d6702a', '#f0923a')]
    for x, y, r, a, c, *_ in fly: s.path('M-58 80Q-60 124-49 172Q-52 124-58 80ZM58 80Q60 124 49 172Q52 124 58 80Z', c, .7, f'transform="translate({x} {y}) rotate({r})"')   # the air behind the wings
    for x, y, r, *q in fly: paper(s, x, y, 1, r, *q)
    # the shadow leaves the hand where the fingertips touch and widens towards the wrist
    s.g('matrix(1 0 .12 1.03 -47 -12)', lambda: silhouette(s, '#0c0638', .38)); hand(s)
    return s
if __name__ == '__main__': open('../public/img/art/gestures.svg', 'w').write(gestures().svg())
