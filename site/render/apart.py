from world import *
# Key light: a sun beyond the frame, upper left and a little towards us. L points at it.
L = (-.64, -.77); LZ = .55
SUIT = ('#f4f6ff', '#a9b3ee', '#ffffff'); MID = ('#e1e6fd', '#9ea8ea', '#ffffff'); FAR = ('#c9d1fa', '#8089d8', '#eef1ff')
CORAL = ('#ff8560', '#c43f6e', '#ffd9a0'); FCORAL = ('#e0605f', '#9a2f69', '#ffb98a')
METAL = ('#7c8cff', '#4350c4', '#b9c6ff')

class Z(S):
    """The same tools; `solid` and `clip` write each outline once and reuse it."""
    def out(s, d): i = s.id(); s.defs.append(f'<clipPath id="{i}"><path id="p{i}" d="{d}"/></clipPath>'); return i
    def use(s, i, c, k=None, x=''): return s.add(f'<use href="#p{i}"' + (f' x="{k[0]:g}" y="{k[1]:g}"' if k else '') + f' fill="{c}"{x}/>')
    def solid(s, d, base, dark=None, k=(0, 0), rim=None, r=(0, 0), inner=None):
        i = s.out(d); s.add(f'<g clip-path="url(#{i})">'); s.use(i, dark or base)
        if dark: s.use(i, base, k)
        if inner: inner()
        if rim: m = s.id(); s.defs.append(f'<mask id="{m}" maskUnits="userSpaceOnUse" x="-200" y="-200" width="2000" height="1400"><use href="#p{i}" fill="#fff"/><use href="#p{i}" x="{r[0]}" y="{r[1]}"/></mask>'); s.use(i, rim, None, f' mask="url(#{m})"')
        return s.add('</g>')
    def clip(s, d, fn): i = s.out(d); s.add(f'<g clip-path="url(#{i})">'); fn(); return s.add('</g>')
# ---- geometry -------------------------------------------------------------------------------
def n1(v): return f'{v:.1f}'.rstrip('0').rstrip('.')
def smooth(p, closed=True, move=True):
    """A soft curve through the points."""
    n = len(p); g = (lambda i: p[i % n]) if closed else (lambda i: p[max(0, min(n - 1, i))])
    d = f'M{n1(p[0][0])} {n1(p[0][1])}' if move else ''
    for i in range(n if closed else n - 1):
        a, b, c, e = g(i - 1), g(i), g(i + 1), g(i + 2)
        d += 'C' + ' '.join(n1(v) for v in (b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6, c[0] - (e[0] - b[0]) / 6, c[1] - (e[1] - b[1]) / 6, c[0], c[1]))
    return d + ('Z' if closed else '')
def unit(a, b): x, y = b[0] - a[0], b[1] - a[1]; q = math.hypot(x, y) or 1; return x / q, y / q
def spine(j, w, bend=.42, k=4):
    """Joints and widths -> samples (x, y, half width, normal), rounded at every inner joint."""
    out = []
    for i in range(len(j)):
        if 0 < i < len(j) - 1:
            a, b, c = j[i-1], j[i], j[i+1]; r = bend; wa, wc = w[i] + (w[i-1] - w[i]) * r, w[i] + (w[i+1] - w[i]) * r
            p, q = [(b[m] + (a[m] - b[m]) * r) for m in (0, 1)], [(b[m] + (c[m] - b[m]) * r) for m in (0, 1)]
            for t in [h / k for h in range(k + 1)]:
                u = 1 - t; out.append((u*u*p[0] + 2*u*t*b[0] + t*t*q[0], u*u*p[1] + 2*u*t*b[1] + t*t*q[1], (u*u*wa + 2*u*t*w[i] + t*t*wc) / 2))
        else: out.append((*j[i], w[i] / 2))
    res = []
    for i, (x, y, r) in enumerate(out):
        d = unit(out[max(0, i-1)], out[min(len(out)-1, i+1)]); res.append((x, y, r, -d[1], d[0]))
    return res
def tube(s, j, w, c, caps=(1, 1), bend=.42, inner=None, rimw=5, k=4):
    """A limb: one outline through its joints; shadow and rim turn with it as they would round a cylinder."""
    q = spine(j, w, bend, k); at = lambda z, u: (z[0] + z[3] * z[2] * u, z[1] + z[4] * z[2] * u)
    def dist(p):
        best = 1e9
        for a, b in zip(q, q[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]; h = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy))); best = min(best, math.hypot(p[0] - a[0] - h * dx, p[1] - a[1] - h * dy))
        return best
    def side(us): # points at u half widths from the spine, without those the inside of a bend swallows
        return [p for p, z, u in [(at(z, u), z, u) for z, u in zip(q, us)] if dist(p) > abs(u) * z[2] * .96 - 1]
    def cap(z, sg): return [(z[0] + z[2] * (math.cos(a) * z[3] * sg + math.sin(a) * z[4] * sg), z[1] + z[2] * (math.cos(a) * z[4] * sg - math.sin(a) * z[3] * sg)) for a in (.75, math.pi / 2, math.pi - .75)]
    A, B, e = side([1] * len(q)), side([-1] * len(q))[::-1], cap(q[-1], 1); b = cap(q[0], -1)
    d = smooth(A + e + B + b) if all(caps) else (smooth(B + b + A, False) + 'Z' if caps[0] else smooth(A + e + B, False) + 'Z')
    tot = 1 if sum(z[3] * L[0] + z[4] * L[1] for z in q) > 0 else -1; m = [z[3] * L[0] + z[4] * L[1] for z in q]
    t0, t1 = unit(q[1], q[0]), unit(q[-2], q[-1])
    def band(u0, far):
        a, b = side(u0), side([far] * len(q))
        for g in (a, b): g.insert(0, (g[0][0] + t0[0] * q[0][2] * 1.1, g[0][1] + t0[1] * q[0][2] * 1.1)); g.append((g[-1][0] + t1[0] * q[-1][2] * 1.1, g[-1][1] + t1[1] * q[-1][2] * 1.1))
        return smooth(a, False) + f'L{n1(b[-1][0])} {n1(b[-1][1])}' + smooth(b[::-1], False, False) + 'Z'
    def f():
        s.path('M-99-99H1999V1999H-99Z', c[0]); s.path(band([-tot * LZ / math.hypot(v, LZ) * .92 for v in m], -tot * 1.25), c[1]); inner and inner()
        if rimw: s.path(band([tot * (1 - rimw * abs(v) ** 1.5 / z[2]) for v, z in zip(m, q)], tot * 1.25), c[2])
    s.clip(d, f); return d
def folds(s, a, j, b, w, c, fan=(-22, 20), deep=.72):
    """Soft creases running out from the inside of a bend."""
    u, v = unit(j, a), unit(j, b); q = unit((0, 0), (u[0] + v[0], u[1] + v[1])); r = w * .5 / math.sqrt((1 - u[0] * v[0] - u[1] * v[1]) / 2) + w * .1; I = (j[0] + q[0] * r, j[1] + q[1] * r)
    for i, g in enumerate(fan):
        h = math.atan2(-q[1], -q[0]) + math.radians(g); l = w * deep * (1 - .22 * i); e = (I[0] + l * math.cos(h), I[1] + l * math.sin(h)); n = (-math.sin(h), math.cos(h)); t = w * .075; m = lambda z, o: (I[0] + z * l * math.cos(h) + n[0] * o, I[1] + z * l * math.sin(h) + n[1] * o); y = 1 if g > 0 else -1
        s.path('M{} {}Q{} {} {} {}Q{} {} {} {}Z'.format(*map(n1, (*m(0, -t), *m(.6, -t + y * t * 1.6), *e, *m(.5, t + y * t * 1.6), *m(0, t)))), c)
def frame(o, a, k=1, flip=1):
    """Local -> page: origin, rotation in degrees, scale."""
    c, n = math.cos(math.radians(a)) * k, math.sin(math.radians(a)) * k
    return lambda x, y: (o[0] + x * flip * c - y * n, o[1] + x * flip * n + y * c)
def poly(T, *p): return 'M' + 'L'.join(' '.join(map(n1, T(*q))) for q in p) + 'Z'
def soft(T, *p): return smooth([T(*q) for q in p])
def ell(T, x, y, rx, ry, a=0): # an ellipse in local space
    return smooth([T(x + rx * math.cos(t) * math.cos(a) - ry * math.sin(t) * math.sin(a), y + rx * math.cos(t) * math.sin(a) + ry * math.sin(t) * math.cos(a)) for t in [i * math.pi / 6 for i in range(12)]])
def ringband(s, a, b, wd, t, c, bow=.12, rim=1):
    """A cuff round a limb at a, axis towards b: width wd, thickness t, bowed like a hoop, dark on the side away from the light."""
    d = unit(a, b); T = lambda x, y: (a[0] - d[1] * x + d[0] * y, a[1] + d[0] * x + d[1] * y); h = wd / 2; y = lambda x: wd * bow * (1 - (x / h) ** 2)
    m = -d[1] * L[0] + d[0] * L[1]; g = 1 if m > 0 else -1; k = LZ / math.hypot(m, LZ) * .92
    def hoop(x0, x1): X = [x0 + (x1 - x0) * i / 4 for i in range(5)]; u = [T(x, y(x) + t) for x in X[::-1]]; return smooth([T(x, y(x)) for x in X], False) + f'L{n1(u[0][0])} {n1(u[0][1])}' + smooth(u, False, False) + 'Z'
    def f(): s.path(hoop(-h * 1.1, h * 1.1), c[0]); s.path(hoop(-h * 1.1 * g, -h * g * k), c[1]); rim and s.path(hoop(h * g * .58, h * g * .84), c[2])
    X = [-h + 4 + (wd - 8) * i / 4 for i in range(5)]; z = 4 if rim else 0
    s.clip(smooth([T(-h, y(h) + z)] + [T(x, y(x)) for x in X] + [T(h, z), T(h, t - z)] + [T(x, y(x) + t) for x in X[::-1]] + [T(-h, t - z)]), f)
def rrT(T, x, y, w, h, r):
    q = lambda *a: ' '.join(n1(v) for b in a for v in T(*b)); return f'M{q((x+r, y))}L{q((x+w-r, y))}Q{q((x+w, y), (x+w, y+r))}L{q((x+w, y+h-r))}Q{q((x+w, y+h), (x+w-r, y+h))}L{q((x+r, y+h))}Q{q((x, y+h), (x, y+h-r))}L{q((x, y+r))}Q{q((x, y), (x+r, y))}Z'
# ---- the astronaut --------------------------------------------------------------------------
def boot(s, ank, shin, c, a=0):
    ang = math.degrees(math.atan2(shin[1], shin[0])) - 90 + a; T = frame(ank, ang)
    sole = [(50, 38), (48, 58), (30, 60), (28, 54), (14, 54), (12, 61), (-6, 62), (-8, 55), (-22, 55), (-24, 63), (-42, 63), (-44, 56), (-56, 56), (-59, 62), (-80, 58), (-92, 42)]
    s.path(poly(T, *sole), '#e3e8ff' if c is CORAL else '#a4acea')
    up = [(30, -24), (42, 2), (50, 20), (51, 38), (40, 47), (0, 48), (-50, 48), (-88, 46), (-93, 28), (-78, 8), (-52, -4), (-36, -14), (-28, -24)]
    d = soft(T, *up); s.solid(d, c[0], c[1], (-13, -13), c[2], (4, 5), lambda: s.path(poly(T, (60, 33), (60, 60), (-110, 60), (-110, 34)), c[1], .55))
def digit(s, J, c, rimw=2.6):
    """A finger in a glove. J: joints (x, y, radius) from knuckle to tip. Straight along the bones and a little waisted, a rounded corner at each joint, a blunt tip.
    Shadow and rim turn with every bone and start only past the knuckle, so that the finger grows out of the hand."""
    def edge(J, us):
        """The line at us[i] radii beside each joint: (start, path)."""
        D = [unit(a, b) for a, b in zip(J, J[1:])]; V = []
        for i, (x, y, r) in enumerate(J):
            d, e = D[max(0, i-1)], D[min(len(D)-1, i)]; n = unit((0, 0), (-d[1] - e[1], d[0] + e[0])); k = r * us[i] / max(.8, -n[0] * e[1] + n[1] * e[0]); V.append((x + n[0] * k, y + n[1] * k))
        p, at = '', V[0]
        for i in range(1, len(V)):
            a, b = V[i-1], V[i]; q = math.hypot(b[0] - a[0], b[1] - a[1]) or 1; d = unit(a, b); z = min(J[i][2] * .36, q * .4) if i < len(V) - 1 else 0; e = (b[0] - d[0] * z, b[1] - d[1] * z)
            w = -.018 * J[i][2] * (us[i] + us[i-1]) / 2 * (q > J[i][2]); p += 'Q' + ' '.join(map(n1, ((at[0] + e[0]) / 2 - D[i-1][1] * w * 2, (at[1] + e[1]) / 2 + D[i-1][0] * w * 2, *e))); at = e
            if z: g = unit(b, V[i+1]); h = min(J[i][2] * .36, math.hypot(V[i+1][0] - b[0], V[i+1][1] - b[1]) * .4); at = (b[0] + g[0] * h, b[1] + g[1] * h); p += 'Q' + ' '.join(map(n1, (*b, *at)))
        return V[0], p, V[-1]
    P = lambda *a: ' '.join(n1(v) for b in a for v in b); n = len(J)
    def cap(z, d): # half way round a blunt end, from the left of d to its right
        x, y, r = z; g = lambda a, b: (x + d[0] * r * a - d[1] * r * b, y + d[1] * r * a + d[0] * r * b); return f'C{P(g(.6, 1), g(1, .62), g(1, 0))}C{P(g(1, -.62), g(.6, -1), g(0, -1))}'
    a0, a, _ = edge(J, [1] * n); b0, b, _ = edge(J[::-1], [1] * n); d = f'M{P(a0)}{a}{cap(J[-1], unit(J[-2], J[-1]))}{b}{cap(J[0], unit(J[1], J[0]))}Z'
    # shadow and rim: one more point on the first bone, where they reach their full width
    x, y = J[0], J[1]; K = [x, tuple(x[i] + (y[i] - x[i]) * .5 for i in (0, 1, 2)), *J[1:]]; e = unit(J[-2], J[-1]); K.append((J[-1][0] + e[0] * J[-1][2] * 1.3, J[-1][1] + e[1] * J[-1][2] * 1.3, J[-1][2]))
    D = [unit(p, q) for p, q in zip(K, K[1:])]; m = [-e[1] * L[0] + e[0] * L[1] for e in D]; m = [m[0]] + [(p + q) / 2 for p, q in zip(m, m[1:])] + [m[-1]]; g = 1 if sum(m) > 0 else -1
    def band(us): a0, a, _ = edge(K, us); b0, b, _ = edge(K[::-1], [-1.5 * (1 if us[1] > 0 else -1)] * len(K)); return f'M{P(a0)}{a}L{P(b0)}{b}Z'
    def f():
        s.path('M-99-99H1999V1999H-99Z', c[0]); s.path(band([-g * 1.1] + [-g * LZ / math.hypot(v, LZ) * .92 for v in m[1:]]), c[1])
        if rimw: s.path(band([g * 1.05] + [g * (1 - rimw * abs(v) ** 1.5 / z[2]) for v, z in zip(m[1:], K[1:])]), c[2])
    s.clip(d, f)
def crease(s, a, b, c, w=1.7, sag=2.2):
    d = unit(a, b); s.line(f'M{n1(a[0])} {n1(a[1])}Q{n1((a[0]+b[0])/2 - d[1]*sag)} {n1((a[1]+b[1])/2 + d[0]*sag)} {n1(b[0])} {n1(b[1])}', c, w)
def glove_far(s, c):
    """The free hand, weightless: the back of it towards us, fingers curling a little more from the first to the last, thumb apart."""
    s.solid(smooth([(951, 639), (934, 640), (900, 645), (878, 651), (868, 662), (866, 688), (872, 706), (886, 716), (902, 713), (914, 714), (930, 706), (950, 692)]), c[0], None, (0, 0), c[2], (1.2, 2.6))
    digit(s, [(884, 660.5, 9.6), (853, 667, 8.4), (850, 679, 7.6), (853, 687, 6.8)], c, 2); digit(s, [(884, 674, 10.6), (836.5, 687, 9.5), (826, 703, 8.7), (825, 713, 7.7)], c, 2.2)
    digit(s, [(884, 689, 11.2), (831, 707, 10.1), (814, 722, 9.1), (805.5, 733.5, 7.9)], c); digit(s, [(890, 704.5, 11.6), (840, 725.5, 10), (821, 738, 9.1), (807.5, 748.5, 7.8)], c)
    digit(s, [(938, 688, 14), (907.5, 717.5, 12.4), (891, 741, 11.2), (883, 762, 9.4)], c)
    for x, y in ((879, 660.5), (878, 674.5), (879.5, 689.5), (886, 704)): crease(s, (x - .5, y - 4), (x + 2, y + 4), '#b43d62', 1.6, 2.4)
def face(s, T):
    """Three quarters to the left, looking down at the phone."""
    hair, haird = '#5b2a86', '#3a1766'; m = lambda *p: ' '.join(n1(v) for q in p for v in T(*q))
    s.path(soft(T, (62, 58), (76, 10), (66, -44), (26, -76), (-24, -74), (-54, -42), (-40, -20), (10, 10), (34, 70)), haird)
    s.path(soft(T, (-6, 60), (46, 20), (70, 60), (80, 130), (0, 130)), SKIND)
    head = soft(T, (-52, -30), (-58, -6), (-55, 22), (-50, 44), (-34, 66), (-14, 74), (14, 62), (42, 36), (50, 0), (40, -44), (-4, -62), (-42, -52))
    s.solid(head, SKIN, SKIND, (-18, -9), '#a5dcff', (6, -4))
    s.solid(soft(T, (38, -8), (52, -14), (60, 0), (54, 16), (40, 18)), SKIN, SKIND, (-5, -3)); s.line(smooth([T(53, -5), T(46, -1), T(49, 8)], False), SKIND, 2.6)
    s.path(soft(T, (-60, -26), (-42, -34), (-14, -46), (8, -40), (24, -26), (30, -4), (42, -12), (62, -8), (74, -34), (50, -72), (4, -88), (-44, -72)), hair)
    s.path(soft(T, (-36, -58), (-8, -76), (28, -70), (10, -66), (-14, -58)), '#8a4ab8')
    s.solid(soft(T, (-48, 2), (-58, 14), (-66, 25), (-57, 32), (-46, 28), (-40, 10)), SKIN, None, (0, 0), '#a5dcff', (4, -3)); s.path(poly(T, (-50, 0), (-38, 0), (-38, 26), (-46, 22)), SKIN); s.line(smooth([T(-62, 30), T(-54, 33), T(-46, 28)], False), SKIND, 3)
    for x, y, r in ((-48, 6, 5), (-14, 8, 6.4)):
        s.path(ell(T, x, y, r, r * 1.25), INK); s.dot(*T(x - r * .35, y + r * .3), r * .32, '#bfe6ff')
    s.line(smooth([T(-57, 1), T(-49, -2.5), T(-41, 0)], False), SKIND, 3); s.line(smooth([T(-24, 2), T(-14, -2), T(-3, 2)], False), SKIND, 3)
    s.line(smooth([T(-52, -16), T(-48, -20), T(-42, -17)], False), hair, 4.6); s.line(smooth([T(-26, -15), T(-13, -21), T(2, -15)], False), hair, 5)
    s.path(f'M{m((-42, 46))}Q{m((-30, 49), (-8, 38))}Q{m((-20, 63), (-42, 46))}Z', '#7a1f4e'); s.path(f'M{m((-40, 46.2))}Q{m((-30, 49), (-10, 39.5))}Q{m((-26, 55), (-40, 46.2))}Z', '#fff')
    s.path(ell(T, 8, 32, 11, 7), '#ff8f7a', .6)
def helmet(s, c, r):
    T = frame(c, -17)
    s.solid(ell(T, 0, 0, r, r * .98), *SUIT[:2], (-20, -20), '#fff', (4, 5))
    s.solid(ell(T, 68, 12, 20, 24), *METAL[:2], (-5, -5), METAL[2], (2, 3)); s.path(ell(T, 67, 11, 9, 11), METAL[1])
    s.solid(ell(T, -28, 4, 82, 88), *CORAL[:2], (-8, -8), CORAL[2], (3, 3)); v = ell(T, -31, 4, 71, 78)
    def glass():
        s.path(v, '#1d1460'); face(s, frame(T(-10, 11), -11, .8))
        # light and the phone's screen, small and bent, on the curved glass
        q = lambda *p: smooth([T(*x) for x in p]); e = lambda a, k: (-31 + 71 * k * math.cos(math.radians(a)), 4 + 78 * k * math.sin(math.radians(a)))
        def pane(a, b, k0, k1, c): u = [T(*e(b + (a - b) * i / 3, k0)) for i in range(4)]; s.path(smooth([T(*e(a + (b - a) * i / 3, k1)) for i in range(4)], False) + f'L{n1(u[0][0])} {n1(u[0][1])}' + smooth(u, False, False) + 'Z', c)
        pane(176, 141, .74, .93, '#4f9bff'); pane(172, 158, .78, .89, '#fff'); pane(161, 146, .77, .87, '#ffb27a')
        pane(247, 205, .82, .92, '#cfe4ff'); pane(258, 251, .82, .92, '#cfe4ff')
    s.clip(v, glass)
def astro(s):
    # skeleton, page units: head 165, helmet 228 across, arm and leg segments 180 to 198
    Hc, R = (1212, 264), 114
    neck = (1238, 380); Sn, En, Wn = (1300, 474), (1250, 662), (1096, 528); Sf, Ef, Wf = (1190, 470), (1120, 640), (948, 664)
    Pn, Kn, An = (1318, 716), (1166, 812), (1294, 922); Pf, Kf, Af = (1252, 706), (1072, 748), (1062, 902)
    shift = lambda d, x, y, c, o=1: s.path(d, c, o, f'transform="translate({x} {y})"')
    # tether: from the pack, a loose loop, out of the frame
    te = 'M1440 640C1560 690 1590 610 1530 540S1420 450 1490 370S1590 290 1660 330'
    s.line(te, '#b8492f', 11); s.g('translate(-2 -2)', lambda: s.line(te, '#ffbd57', 6))
    # far limbs
    tube(s, [Sf, Ef, Wf], [84, 74, 58], FAR, caps=(1, 0))
    glove_far(s, FCORAL); ringband(s, (966, 661), (930, 666), 64, 22, METAL)
    boot(s, Af, unit(Kf, Af), FCORAL, 8); tube(s, [Pf, Kf, Af], [110, 94, 72], FAR, caps=(1, 0), inner=lambda: folds(s, Pf, Kf, Af, 94, FAR[1])); ringband(s, (1063, 888), Af, 80, 20, METAL)
    # life support
    T = frame((1398, 530), -7)
    pack = 'M{} {}L{} {}Q{} {} {} {}L{} {}Q{} {} {} {}L{} {}Z'.format(*[n1(v) for p in ((-70, -146), (22, -146), (56, -146), (56, -110), (56, 108), (56, 144), (22, 144), (-70, 144)) for v in T(*p)])
    def straps():
        for y in (-70, 62): s.path(poly(T, (-70, y), (70, y), (70, y + 12), (-70, y + 12)), METAL[1])
        s.path(poly(T, (24, -42), (40, -42), (40, 6), (24, 6)), CORAL[0]); s.path(poly(T, (24, 20), (40, 20), (40, 36), (24, 36)), '#ffbd57')
    s.solid(pack, '#8f9af0', '#5865d4', (-18, -12), '#d5dcff', (2, 5), straps)
    # hips and near leg, then the jacket over them
    s.solid(smooth([(1184, 650), (1190, 720), (1226, 766), (1290, 776), (1330, 756), (1352, 700), (1346, 640), (1280, 620)]), *MID[:2], (-26, -14))
    def knee(): # the back of the knee: the thigh's shadow runs out in one long crease, the calf adds a short one
        s.path('M1262 776L1180 800V860L1264 850Z', SUIT[0]); s.path('M1270 777Q1230 802 1190 808Q1222 810 1244 824Q1238 838 1208 843Q1238 850 1256 836L1272 852 1290 820Z', SUIT[1])
    boot(s, An, unit(Kn, An), CORAL, 4); tube(s, [Pn, Kn, An], [130, 100, 76], SUIT, inner=knee, caps=(1, 0)); ringband(s, (1280, 910), An, 84, 20, METAL)
    body = smooth([(1178, 398), (1150, 456), (1146, 530), (1160, 606), (1174, 664), (1230, 684), (1310, 680), (1384, 654), (1380, 600), (1374, 510), (1350, 424), (1296, 388), (1230, 380)])
    arm = lambda: tube(s, [Sn, En, Wn], [108, 88, 62], SUIT, caps=(1, 0), inner=lambda: folds(s, Sn, En, Wn, 88, SUIT[1]))
    def jacket():
        n = len(s.o), len(s.defs), s.n; d = arm(); del s.o[n[0]:], s.defs[n[1]:]; shift(d, 18, 22, MID[1])
        belt = lambda x, y: smooth([(1130, 634), (1230, 654), (1310, 650), (x, y), (x, 720), (1310, 730), (1230, 730), (1130, 700)])
        s.path(belt(1400, 622), CORAL[1]); s.path(belt(1352, 638), CORAL[0]); s.clip(belt(1400, 622), lambda: shift(d, 18, 22, CORAL[1]))
    s.solid(body, *MID[:2], (-62, -14), '#fff', (4, 5), jacket)
    # chest panel
    T = frame((1194, 490), 4); s.solid(poly(T, (-32, -32), (32, -32), (32, 32), (-32, 32)), *METAL[:2], (-6, -7), METAL[2], (2, 3)); s.path(poly(T, (-23, -22), (23, -22), (23, 3), (-23, 3)), INK); s.line('M' + 'L'.join(' '.join(map(n1, T(*p))) for p in ((-17, -8), (-8, -8), (-2, -17), (5, -2), (9, -8), (17, -8))), C, 3)
    for i, c in enumerate((A, P, '#3ddc97')): s.dot(*T(-16 + 16 * i, 17), 5.5, c)
    # collar and helmet
    T = frame(neck, -8); s.solid(ell(T, 0, 2, 74, 34), *METAL[:2], (-20, -8), METAL[2], (2, 4)); helmet(s, Hc, R)
    # near arm, then the hand: palm and fingers behind the phone, thumb in front
    arm(); V = lambda k: (Sn[0] + (En[0] - Sn[0]) * k, Sn[1] + (En[1] - Sn[1]) * k); ringband(s, V(.3), En, 104, 15, CORAL, rim=0)
    for J in ([(1001, 440, 10.4), (987, 421, 9.6), (978, 408, 8.4)], [(1020, 422, 10.7), (1006.5, 398.5, 9.8), (999, 385, 8.6)], [(1048, 417.5, 10.2), (1040, 398, 9.2), (1036, 389, 8)], [(1087, 458, 10.6), (1083, 424, 9), (1081, 408, 8.3), (1080, 398, 7.3)]): digit(s, J, CORAL)
    u = frame((994, 458), -12); ph = rrT(u, -86, -36, 178, 89, 16)
    s.solid(smooth([(1121, 512), (1118, 500), (1110, 478), (1103, 460), (1093, 450), (1070, 446), (1034, 462), (1022, 490), (1030, 512), (1056, 532), (1078, 550), (1096, 530)]), *CORAL[:2], (-9, -5), CORAL[2], (1, 3), lambda: s.path(ph, CORAL[1]))
    big = lambda w: s.g(f'translate({w*.24:.2f} 0) scale(.25)', lambda: s.clip(f'M0 0H{w*6.4}V{w*4}H0Z', lambda: desktop(s, w * 6.4, w * 4)))
    thumb = [(1078, 533, 17), (1036.5, 515.5, 13.7), (1017, 499.3, 12.2), (995, 495.5, 10.2)]
    def scr(w, h):
        s.g(f'translate(0 {h}) rotate(-90)', lambda: (s.path(f'M0 0H{h}V{w}H0Z', '#07062c'), big(w)))
    phone(s, *u(0, 0), 86, 78, scr)
    s.clip(poly(u, (-85, -39), (85, -39), (85, 39), (-85, 39)), lambda: s.line('M1002 499L1019 503 1040 517', '#07062c', 23, .45))
    digit(s, thumb, CORAL)
    for a, b in (((1020, 492.5), (1014.5, 501)), ((1024, 495), (1018.5, 503.5)), ((1042, 509), (1036.5, 518))): crease(s, a, b, '#d95560', 1.5, -1.8)
    ringband(s, (1111, 540), (1097, 524), 74, 24, METAL)
# ---- home -----------------------------------------------------------------------------------
def tree(s, T, h, c=('#22a78f', '#0f6a80')):
    """A fir: three skirts, the upper ones in front, their hems bowed."""
    s.path(poly(T, (-5, 8), (5, 8), (4, -h * .3), (-4, -h * .3)), '#8a3f68')
    for i in range(3):
        y, w, g = -h * (.14 + .25 * i), h * (.29 - .06 * i), h * (.46 - .03 * i); q = lambda *a: ' '.join(n1(v) for b in a for v in T(*b))
        s.path(f'M{q((0, y - g))}L{q((w, y))}Q{q((0, y + h * .09), (-w, y))}Z', c[0]); s.path(f'M{q((0, y - g))}L{q((w, y))}Q{q((w * .55, y + h * .04), (w * .12, y + h * .045))}Q{q((w * .3, y - g * .4), (0, y - g))}Z', c[1])
        if i < 2: s.path(f'M{q((-w * .52, y - g * .49))}Q{q((0, y - g * .34), (w * .52, y - g * .49))}L{q((w * .4, y - g * .6), (-w * .4, y - g * .6))}Z', c[1])
def house(s, T):
    p = lambda c, *q: s.path(poly(T, *q), c)
    # side wall, chimney, roof plane towards the sun
    p('#ffd2a0', (-86, 0), (-86, -140), (-138, -138), (-138, -5)); p('#f2a079', (-86, -118), (-86, -140), (-138, -138), (-138, -118))
    p('#fff0d0', (-124, -84), (-100, -85), (-100, -40), (-124, -40)); p('#ffc45e', (-121, -80), (-103, -81), (-103, -44), (-121, -44))
    p('#ffb08a', (-70, -262), (-56, -262), (-56, -150), (-70, -150)); p('#d6627a', (-56, -262), (-32, -262), (-32, -150), (-56, -150)); p('#ff8a80', (-75, -274), (-56, -274), (-56, -260), (-75, -260)); p('#b52f6d', (-56, -274), (-27, -274), (-27, -260), (-56, -260))
    p('#ff6f7f', (20, -240), (-112, -118), (-164, -117), (-32, -236))
    for i in (1, 2, 3): f = i / 4; p('#e24a74', (20 - 132*f, -240 + 122*f), (20 - 132*f - 52, -236 + 119*f), (20 - 132*f - 55, -233 + 119*f), (20 - 132*f - 3, -237 + 122*f))
    # front wall
    p('#ffb48c', (-86, 0), (126, 0), (126, -128), (20, -226), (-86, -128)); p('#e07f7c', (-86, -128), (20, -226), (126, -128), (126, -100), (20, -198), (-86, -100)); p('#c9617a', (-86, 0), (126, 0), (126, -10), (-86, -10)); p('#ffd2a0', (-86, -10), (-83, -10), (-83, -102), (-86, -99))
    s.path(ell(T, 20, -166, 15, 15), '#fff0d0'); s.path(ell(T, 20, -166, 10.5, 10.5), '#ffc45e')
    # verge boards
    p('#ff8f93', (20, -244), (-112, -122), (-112, -104), (20, -224)); p('#b52f6d', (20, -244), (152, -122), (152, -104), (20, -224))
    # door
    X, Y = T(75, -4); s.path(f'M{n1(X)} {n1(Y)}v-80q0-26 24-26t24 26v80z', '#7d2f7d'); s.path(ell(T, 95, -70, 8, 8), '#ffd76a'); s.path(ell(T, 109, -42, 2.6, 2.6), '#ffd08a'); p('#fff0d0', (70, -7), (120, -7), (120, 2), (70, 2))
    # the window and what it shows
    x0, y0, x1, y1 = -72, -108, 56, -24; p('#fff0d0', (x0 - 6, y0 - 6), (x1 + 6, y0 - 6), (x1 + 6, y1 + 4), (x0 - 6, y1 + 4)); w = poly(T, (x0, y0), (x1, y0), (x1, y1), (x0, y1))
    def room():
        s.path(w, '#ffc863'); s.path(ell(T, -12, -72, 80, 66), '#ffd980'); s.path(ell(T, -12, -72, 60, 48), '#ffe9a8')
        p('#a5476c', (x0, -36), (x1, -36), (x1, y1), (x0, y1)); p('#d97b6c', (x0, -38), (x1, -38), (x1, -33), (x0, -33))
        X, Y = T(-15, -38); s.g(f'translate({n1(X)} {n1(Y)}) scale(.25)', lambda: laptop(s, 0, 0, 412)); mug(s, *T(42, -37), .2)
    s.clip(w, room)
    p('#fff7e2', (x0 - 10, y1 + 2), (x1 + 9, y1 + 2), (x1 + 9, y1 + 9), (x0 - 10, y1 + 9)); p('#d6627a', (x0 - 7, y1 + 9), (x1 + 6, y1 + 9), (x1 + 6, y1 + 13), (x0 - 7, y1 + 13))
def stars(s, n, keep):
    for _ in range(n):
        x, y, c, b = s.r.uniform(10, W - 10), s.r.uniform(10, H - 10), s.r.choice(('#fff', '#ffd9a0', '#a8d8ff')), s.r.random(); q = s.r.uniform(7, 12); o = s.r.uniform(.4, 1); r = s.r.uniform(1.2, 3)
        if any(math.hypot(x - a, y - e) < z for a, e, z in keep): continue
        if b < .11: s.path(f'M{x:.0f} {y-q:.0f}Q{x:.0f} {y:.0f} {x+q:.0f} {y:.0f}Q{x:.0f} {y:.0f} {x:.0f} {y+q:.0f}Q{x:.0f} {y:.0f} {x-q:.0f} {y:.0f}Q{x:.0f} {y:.0f} {x:.0f} {y-q:.0f}', c)
        else: s.dot(x, y, r, c, o)
def ringed(s, x, y, r, a=-18):
    """A distant planet; the far half of the ring is drawn before the ball, the near half after it."""
    def ring(k, w, sw, c): s.path(f'M{-r*k:.1f} 0A{r*k:.1f} {r*k*.25:.1f} 0 0 {sw} {r*k:.1f} 0', 'none', 1, f'stroke="{c}" stroke-width="{r*w:.1f}"')
    def ball():
        s.path(f'M{-r} {-r*.62}Q0 {-r*.2} {r} {-r*.62}V{-r*.3}Q0 {r*.12} {-r} {-r*.3}Z', '#ffb574')
        s.path(f'M{-r} {r*.02}Q0 {r*.9} {r} {r*.02}V{r*.2}Q0 {r*1.08} {-r} {r*.2}Z', '#a8325f', .6)
        s.path(ci(0, 0, r * 1.3) + ci(-r * .24, -r * .2, r), '#c43f7a', .8, 'fill-rule="evenodd"')
    def f():
        ring(1.7, .2, 1, '#a57fd0'); ring(1.42, .07, 1, '#7f62bd'); s.clip(ci(0, 0, r), lambda: (s.path(ci(0, 0, r), '#ff9a5e'), ball())); ring(1.7, .2, 0, '#ffe0a8'); ring(1.42, .07, 0, '#dba3bd')
    s.g(f'translate({x} {y}) rotate({a})', f)
def apart():
    s = Z(31); s.path('M0 0H1600V1000H0Z', s.grad([(0, '#080a3a'), (1, '#2a1f92')]))
    cx, cy, R = 400, 1010, 420
    stars(s, 190, [(cx, cy, R + 20), (1230, 540, 330), (1212, 234, 150), (1040, 890, 110), (1320, 930, 110), (400, 460, 210), (1470, 850, 140), (980, 460, 130), (790, 190, 150), (650, 600, 90), (835, 700, 95), (150, 610, 90)])
    s.rings(cx, cy, [640, 530], '#6ea8ff', .1); s.rings(1200, 480, [430, 330], '#ff9ecb', .07)
    ringed(s, 178, 186, 46)
    # planet
    G = lambda a, h=0: (cx + (R + h) * math.sin(math.radians(a)), cy - (R + h) * math.cos(math.radians(a)))
    for a, h in ((-39, 84), (-31, 122), (32, 100)): tree(s, frame(G(a, -6), a), h)
    def land():
        # lowlands that wrap round the ball, a lake with a lit shore, the path from the door
        s.path('M-40 860C40 770 150 730 236 752S330 822 262 868 170 900 150 1010H-40Z', '#4fdc9f'); s.path('M470 846C540 790 650 770 720 800S810 900 830 1010H560C540 950 430 900 470 846Z', '#4fdc9f')
        s.solid('M206 936C224 896 330 888 376 916S396 976 330 984 188 976 206 936Z', '#1a8fb0', '#8df5c4', (3, 8)); s.path('M258 944h52M284 960h40', 'none', 1, 'stroke="#6fd0e8" stroke-width="5" stroke-linecap="round"')
        s.path('M500 630C508 664 470 690 446 726S440 800 470 850 480 950 440 1010H510C540 940 530 880 504 838S478 764 502 728 560 670 542 630Z', '#ffe2a8'); s.path('M520 630C530 668 496 694 474 730S466 800 492 846 510 950 478 1010H510C540 940 530 880 504 838S478 764 502 728 560 670 542 630Z', '#e8b98a')
        s.path('M250 630H551Q650 646 716 706 620 672 540 668 410 664 296 634Z', '#0a4a86', .4)
    s.solid(ci(cx, cy, R), '#2fc09c', '#127a8c', (0, 0), '#b9ffe0', (3, 9), lambda: (land(), s.path(ci(cx, cy, R + 60) + ci(cx - 78, cy - 46, R), '#0a4a86', .5, 'fill-rule="evenodd"')))
    T = frame((400, 634), 0, 1.2)
    house(s, T)
    for x, y, k, a in ((262, 642, 1, -14), (580, 650, .85, 20)):
        s.g(f'translate({x} {y}) rotate({a}) scale({k})', lambda: s.solid('M-34 4C-42-6-34-20-22-18-18-34 4-36 10-22 20-28 32-20 28-10 38-8 38 2 32 6Q0 10-34 4Z', '#4fdf9f', '#1b9288', (0, -8)))
    s.trail([(556, 372), (590, 250), (652, 168), (722, 168)], '#fff', 12, 6); s.glider(806, 184, .8, 43)
    s.g('translate(0 -30)', lambda: astro(s))
    return s
if __name__ == '__main__': open('../public/img/art/apart.svg', 'w').write(apart().svg())
