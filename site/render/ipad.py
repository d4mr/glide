"""An iPad as big as an airfield, carried by clouds. A cat rides on it; two strokes of light take off as gliders.
The moon stands low behind the cat, a little to its right, and is the only light: tops are lit, sides facing us are in shade, shadows fall towards us."""
from world import *

# ---- camera -------------------------------------------------------------------------------------------------------
# The tablet lies in the plane z = 0: u runs along its long side (0..L, to the right), v away from us (0..D), z up.
L, D, T = 4.0, 2.9, .15                      # length, depth, thickness
YAW, PITCH, DIST, F, CX, CY = math.radians(17), math.radians(28), 7.6, 2110, 800, 572
def cam(u, v, z=0):
    x, y = u - L/2, v - D/2; x, y = x*math.cos(YAW) - y*math.sin(YAW), x*math.sin(YAW) + y*math.cos(YAW)
    d = DIST + y*math.cos(PITCH) - z*math.sin(PITCH); k = F / d
    return CX + x*k, CY - (y*math.sin(PITCH) + z*math.cos(PITCH))*k, k
def pt(u, v, z=0): return cam(u, v, z)[:2]
def f1(a): return f'{a:.1f}'.rstrip('0').rstrip('.') if '.' in f'{a:.1f}' else f'{a:.1f}'
def poly(ps): return 'M' + 'L'.join(f'{f1(x)} {f1(y)}' for x, y in ps) + 'Z'
def curve(fn, ts, z=0, close=True):
    """fn(t) -> (u, v), drawn through the camera as exact-tangent beziers between the given t."""
    e = 1e-4; d = ''
    for a, b in zip(ts, ts[1:]):
        p0, p3 = pt(*fn(a), z), pt(*fn(b), z); q0, q3 = pt(*fn(a + e), z), pt(*fn(b - e), z); h = (b - a) / 3 / e
        c1 = [p0[i] + (q0[i] - p0[i])*h for i in (0, 1)]; c2 = [p3[i] + (q3[i] - p3[i])*h for i in (0, 1)]
        if not d: d = f'M{f1(p0[0])} {f1(p0[1])}'
        d += 'C' + ' '.join(f1(c) for c in (*c1, *c2, *p3))
    return d + ('Z' if close else '')
def corners(m, r):
    """Centres of the corner arcs of a rounded rectangle inset by m, with their first angle, counter-clockwise."""
    return [(L-m-r, m+r, -90), (L-m-r, D-m-r, 0), (m+r, D-m-r, 90), (m+r, m+r, 180)]
def slab(m, r, z=0):
    d = ''
    for u, v, a in corners(m, r):
        c = curve(lambda t: (u + r*math.cos(math.radians(a + 90*t)), v + r*math.sin(math.radians(a + 90*t))), (0, .5, 1), z, False)
        d += c if not d else 'L' + c[1:]
    return d + 'Z'
def rim_pts(r, z, n=40): return [pt(u + r*math.cos(math.radians(a + 90*i/n)), v + r*math.sin(math.radians(a + 90*i/n)), z) for u, v, a in corners(0, r) for i in range(n + 1)]
def hull(ps):
    ps = sorted(set(ps)); out = []
    for seq in (ps, ps[::-1]):
        h = []
        for p in seq:
            while len(h) > 1 and (h[-1][0]-h[-2][0])*(p[1]-h[-2][1]) - (h[-1][1]-h[-2][1])*(p[0]-h[-2][0]) <= 0: h.pop()
            h.append(p)
        out += h[:-1]
    return out
def disc(u, v, r):
    """A circle lying on the glass: the ellipse it projects to (local affine map, then its axes)."""
    x, y, _ = cam(u, v); e = 1e-3; a, b = pt(u + e, v), pt(u, v + e); m = ((a[0]-x)/e, (b[0]-x)/e, (a[1]-y)/e, (b[1]-y)/e)
    A, B, C_ = m[0]**2 + m[1]**2, m[0]*m[2] + m[1]*m[3], m[2]**2 + m[3]**2; q = math.hypot((A - C_)/2, B); s = (A + C_)/2
    return x, y, r*math.sqrt(s + q), r*math.sqrt(s - q), math.degrees(math.atan2(2*B, A - C_)/2)
def ell(u, v, r):
    x, y, a, b, t = disc(u, v, r); c, n = a*math.cos(math.radians(t)), a*math.sin(math.radians(t))
    return f'M{f1(x-c)} {f1(y-n)}a{f1(a)} {f1(b)} {t:.0f} 1 0 {f1(2*c)} {f1(2*n)}a{f1(a)} {f1(b)} {t:.0f} 1 0 {f1(-2*c)} {f1(-2*n)}'
def bez(p, t): q = 1 - t; return tuple(q**3*a + 3*q*q*t*b + 3*q*t*t*c + t**3*d for a, b, c, d in zip(*p))

# ---- clouds -------------------------------------------------------------------------------------------------------
def puff(cs):
    """Outline of a cloud from its puffs (x, y, r), left to right: true arcs meeting in sharp creases, flat below."""
    x, y, r = cs[0]; p = (x, y + r); d = f'M{f1(p[0])} {f1(p[1])}'
    for (x0, y0, r0), nxt in zip(cs, cs[1:] + [None]):
        if nxt:
            x1, y1, r1 = nxt; h = math.hypot(x1-x0, y1-y0); a = (h*h + r0*r0 - r1*r1) / (2*h); b = math.sqrt(max(r0*r0 - a*a, 0)); ux, uy = (x1-x0)/h, (y1-y0)/h; q = (x0 + a*ux + b*uy, y0 + a*uy - b*ux)
        else: q = (x0, y0 + r0)
        sw = (math.atan2(q[1]-y0, q[0]-x0) - math.atan2(p[1]-y0, p[0]-x0)) % (2*math.pi)
        d += f'A{f1(r0)} {f1(r0)} 0 {int(sw > math.pi)} 1 {f1(q[0])} {f1(q[1])}'; p = q
    return d + 'Z'
def cumulus(s, x, y, k, puffs, lit, shade, rim=None, side=1, drop=.8):
    """Base line at (x, y). side: where the moon is, -1 left, 1 right. The shade is made of the same puffs, sunk away from it."""
    cs = [(x + a*k, y + b*k, r*k) for a, b, r in puffs]; d = puff(cs)
    def inner(): s.path(''.join(ci(round(a - side*r*.3), round(b + r*drop), round(r*.98)) for a, b, r in cs), shade)
    return s.solid(d, lit, None, rim=rim, r=(-side*3, 6), inner=inner)
BIG = [(-250, -44, 44), (-178, -70, 66), (-70, -118, 92), (52, -96, 80), (150, -58, 58), (226, -36, 36)]
LOW = [(-164, -27, 27), (-114, -42, 42), (-34, -72, 66), (62, -52, 50), (132, -30, 30)]
TWO = [(-120, -28, 28), (-62, -50, 48), (22, -44, 42), (84, -24, 24)]

def ipad():
    s = S(25); s.path('M0 0H1600V1000H0Z', s.grad([(0, '#0a0c46'), (.3, '#171c7e'), (.48, '#3a37b4'), (.6, '#8a4fc6'), (.7, '#ff8fb8'), (1, '#ff8fb8')]))
    MX, MY, MR = 414, 280, 150
    sky = []
    while len(sky) < 64:                                    # stars keep clear of the moon and thin out towards the glow
        x, y = s.r.uniform(10, 1590), s.r.uniform(10, 470); far = math.hypot(x - MX, y - MY); big = s.r.random() < .1; q = s.r.uniform(7, 12); r = s.r.uniform(1.2, 2.8); c = s.r.choice(('#fff', '#ffd9a0', '#a8d8ff'))
        if s.r.random() < y/620 or far < 262 or any(math.hypot(x-a, y-b) < q for a, b, q in ((1125, 225, 130), (1405, 270, 130), (1000, 370, 90), (1240, 390, 130))): continue
        if any(math.dist((x, y), p) < 30 for p in sky): continue
        sky.append((x, y))
        if big: s.path(f'M{x:.0f} {y-q:.0f}q0 {q:.0f} {q:.0f} {q:.0f}q{-q:.0f} 0 {-q:.0f} {q:.0f}q0 {-q:.0f} {-q:.0f} {-q:.0f}q{q:.0f} 0 {q:.0f} {-q:.0f}', c)
        else: s.dot(x, y, r, c, .9 - y/900)
    s.dot(MX, MY, 242, '#2b2f9c'); s.dot(MX, MY, 194, '#4a48b4')
    s.solid(ci(MX, MY, MR), '#ffe9ad', '#f8c977', (12, -12), inner=lambda: [s.solid(ci(MX+a, MY+b, r), '#f8d58c', '#e9b566', (-3, 4)) for a, b, r in ((-78, -40, 26), (-38, -94, 15), (74, -62, 34), (108, 14, 13))])
    # far plane: the sea of clouds on the horizon
    def sea(y, r0, r1, c, seed, step, rim=None):
        r = random.Random(seed); cs = []; x = -90
        while x < 1760: q = r.uniform(r0, r1); cs.append((x, y + r.uniform(-.25, .25)*r0, q)); x += q*step
        d = puff(cs)[:-1] + 'V1010H-90Z'; s.path(d, rim or c)
        if rim: s.path(d, c, extra='transform="translate(0 7)"')
    sea(756, 30, 60, '#a85cc4', 3, 1.25)
    cumulus(s, 128, 842, .8, BIG, '#8b7be0', '#6a55c0', '#c4b6ff', 1); cumulus(s, 1630, 866, .84, BIG, '#8b7be0', '#6a55c0', '#c4b6ff', -1)
    sea(836, 50, 96, '#4a37a4', 8, 1.3, '#6a55c0')
    tablet(s)
    cumulus(s, 834, 1000, 1, BIG, '#dbe3ff', '#a3aff5', '#fff', -1); cumulus(s, 172, 988, 1.25, TWO, '#dbe3ff', '#a3aff5', '#fff', 1); cumulus(s, 1392, 838, 1.06, LOW, '#dbe3ff', '#a3aff5', '#fff', -1)
    sea(1022, 60, 100, '#1d1a6e', 5, 1.3, '#3835a0')
    return s

INK2, GLASS, SHEEN, SHADOW, DIM = '#0c0730', '#21186a', '#2b2180', '#130b45', '#4f49a0'
# Strokes on the glass, in tablet units, and their colours: flat glow outside, inside, lit dot.
TRACKS = [([(.95, .75), (1.95, .55), (2.2, 1.5), (2.98, 2.36)], C, '#24308f', '#2a4fb0'), ([(1.75, .52), (2.7, .32), (2.95, 1.05), (3.62, 1.84)], P, '#482080', '#7a2b98')]
def swell(t): return .08*t + .92*math.sin(math.pi*min(max(t, 0), 1)**1.2)
def ribbon(p, w):
    """A stroke of light: thin where it lands, widest past the middle, thin again where it lifts off."""
    e = 1e-3
    def side(t, k):
        a, b = bez(p, max(t - e, 0)), bez(p, min(t + e, 1)); x, y = b[0]-a[0], b[1]-a[1]; h = math.hypot(x, y); q = w*swell(t)*k; (u, v) = bez(p, t); return u - y/h*q, v + x/h*q
    ts = [0, .03, .08, .15, .25, .4, .55, .7, .8, .88, .94, .98, 1]
    a, b = curve(lambda t: side(t, -1), ts, close=False), curve(lambda t: side(1 - t, 1), [1 - q for q in ts[::-1]], close=False)
    return a + 'L' + b[1:] + 'Z'
def mix(a, b, t): t = round(t*12)/12; return '#' + ''.join(f'{round(int(a[i:i+2], 16)*(1-t) + int(b[i:i+2], 16)*t):02x}' for i in (1, 3, 5))
def tablet(s):
    flights = [(flight(TRACKS[0][0], (1130, 226), 1.05, -18), C, ('#fff', '#bfe9ff', '#2a9fe0', '#6ed1ff')), (flight(TRACKS[1][0], (1405, 276), .95, -16), P, ('#fff', '#ffd0ea', '#e0479c', '#ff70bd'))]
    flights = [(*f, c, cols) for f, c, cols in flights]                   # dots, place, size, turn, colours
    s.path(poly(hull(rim_pts(.27, 0) + rim_pts(.27, -T))), '#5560c4'); s.path(poly(hull(rim_pts(.27, 0) + rim_pts(.27, -T*.62))), '#8792ec')
    for a in (2.34, 2.58): s.line('M' + 'L'.join(f'{f1(x)} {f1(y)}' for x, y in (pt(a, 0, -T*.36), pt(a + .17, 0, -T*.36))), '#4a53b4', 7)
    s.path(slab(0, .27), '#f3f5ff'); s.path(slab(.045, .235), INK2); s.path(ell(2, D - .1, .022), '#3a3490'); cu, cv = .62, 2.2
    def glass():
        for a, b in ((.35, .95), (1.08, 1.24)): s.path(poly([pt(a + 1.5, D), pt(b + 1.5, D), pt(b, 0), pt(a, 0)]), SHEEN)
        for p, c, g0, g1 in TRACKS: s.path(ribbon(p, .27), g0); s.path(ribbon(p, .165), g1)
        x, y = pt(cu, cv); s.g(f'matrix(.62 -.05 .1 -.36 {x:.1f} {y-3:.1f})', lambda: s.cat(0, 0, 1, tail='curl', base=SHADOW, dark=SHADOW, rim=SHADOW))
    s.clip(slab(.17, .12), lambda: (s.path(slab(.17, .12), GLASS), glass()))
    dim, heads = '', [q for f in flights for q in f[0][:4]]
    line = [[(bez(p, i/60), i/60) for i in range(61)] for p, *_ in TRACKS]
    for j in range(20):
        for i in range(29):
            u, v = .32 + i*(L-.64)/28, .32 + j*(D-.64)/19; best, c = 0, None
            for ln, tr in zip(line, TRACKS):
                (a, b), t = min(ln, key=lambda q: math.hypot(q[0][0]-u, q[0][1]-v)); g = math.exp(-(math.hypot(a-u, b-v)/(.06 + .17*swell(t)))**2)*(.4 + .6*t)
                if g > best: best, c = g, tr[1]
            if min(math.dist(pt(u, v), h) for h in heads) < 15 or math.hypot(u - cu, v - cv) < .24: continue    # the trail's own dot, or the cat, is here
            if best > .12: s.path(ell(u, v, .015 + .024*best), mix(DIM, c, .55 + .45*best))
            else: dim += ell(u, v, .0145)
    s.path(dim, DIM)
    x, y = pt(cu, cv); s.cat(x, y, .62, tail='curl')
    for dots, at, k, rot, c, cols in flights:
        for i, (a, b) in enumerate(dots): s.add(f'<ellipse cx="{f1(a)}" cy="{f1(b)}" rx="{8 - .25*min(i, 4):.1f}" ry="{min(4.4 + .9*i, 7):.1f}" fill="{c}"/>')       # flat on the glass, round once it flies
        s.glider(*at, k, rot, *cols)
def flight(p, at, k, rot):
    """The trail leaves the glass where the stroke ends, in its direction, and ends behind the glider. Evenly spaced dots."""
    a = math.radians(rot - 33); x0, y0 = pt(*p[3]); xb, yb = pt(*bez(p, .97)); h = math.hypot(x0-xb, y0-yb)
    ex, ey = at[0] - 92*k*math.cos(a), at[1] - 92*k*math.sin(a); q = math.hypot(ex-x0, ey-y0)*.36
    b = [(x0, y0), (x0 + (x0-xb)/h*q, y0 + (y0-yb)/h*q), (ex - q*math.cos(a), ey - q*math.sin(a)), (ex, ey)]
    pts = [bez(b, i/400) for i in range(401)]; cum = [0]
    for m, o in zip(pts[1:], pts): cum.append(cum[-1] + math.hypot(m[0]-o[0], m[1]-o[1]))
    n = round(cum[-1]/24); return [pts[min(range(401), key=lambda i: abs(cum[i] - cum[-1]*j/n))] for j in range(n + 1)], at, k, rot
if __name__ == '__main__': open('../public/img/art/ipad.svg', 'w').write(ipad().svg())
