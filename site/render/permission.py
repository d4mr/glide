"""macOS asks for permission: a paper glider brings the key to a door that stands ajar.

The wall, the door, the step, the path and the light live in one measured space, seen by one camera:
x to the right, h up from the ground, z towards us; at z = 0 (the front of the door frame) one unit is one pixel.
Key light: a lamp inside, behind the door's hinge side; it leaves through the gap and falls left.
Second, weak and cool: the moon, upper right."""
from world import *
import re
VX, VY, EYE, D = 590, 490, 292, 1300                    # the eye: where it looks, its height, its distance
XL, XR, HB, HS = 800, 1160, 30, 345                     # the opening: jambs, the step's top, where the arch springs
R = (XR - XL) / 2; XC = (XL + XR) / 2; FR = 56          # the arch's radius and centre, the frame's width
TH = math.radians(37); LEAF, THICK = XR - XL - 4, 34    # the door: how far open, width, thickness
LAMP, LAMPH = (1052, -165), 600
WALLZ = -26
n1 = lambda v: f'{v:.1f}'.rstrip('0').rstrip('.')
def P(x, h, z): f = D / (D - z); return VX + (x - VX) * f, VY + (EYE - h) * f
def scale(z): return D / (D - z)
def door(u, h, out=0):
    """u: from the hinge to the free edge. out: off the door's face, towards us."""
    return P(XR - u * math.cos(TH) + out * math.sin(TH), h, u * math.sin(TH) + out * math.cos(TH))
def ground(x, z): return P(x, 0, z)
def front(x, h): return P(x, h, 0)
def warp(d, to):
    """A flat path (M L C Z, absolute) laid on a plane of the scene."""
    out = ''
    for c, a in re.findall(r'([MLCZ])([^MLCZ]*)', d):
        v = [float(q) for q in re.findall(r'-?\d+\.?\d*', a)]; pts = [to(v[i], v[i+1]) for i in range(0, len(v), 2)]; out += c + ' '.join(n1(q) for p in pts for q in p)
    return out
def poly(pts): return 'M' + 'L'.join(f'{n1(x)} {n1(y)}' for x, y in pts) + 'Z'
def arc(cx, cy, r, a0, a1, ry=None, n=8, start='L'):
    """Degrees, counter-clockwise with y up. n cubic pieces."""
    ry = ry or r; a0, a1 = math.radians(a0), math.radians(a1); st = (a1 - a0) / n; k = 4 / 3 * math.tan(st / 4); d = f'{start}{cx+r*math.cos(a0):.2f} {cy+ry*math.sin(a0):.2f}'
    for i in range(n):
        a, b = a0 + st * i, a0 + st * (i + 1); ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
        d += f'C{cx+r*(ca-k*sa):.2f} {cy+ry*(sa+k*ca):.2f} {cx+r*(cb+k*sb):.2f} {cy+ry*(sb-k*cb):.2f} {cx+r*cb:.2f} {cy+ry*sb:.2f}'
    return d
def disc(cx, cy, r, ry=None): return arc(cx, cy, r, 0, 360, ry, 8, 'M') + 'Z'
def arch(x0, x1, h0, hs): r = (x1 - x0) / 2; return f'M{x0} {h0}' + arc((x0 + x1) / 2, hs, r, 180, 0) + f'L{x1} {h0}Z'
def nodes(d):
    """Points on a flat path, for its thickness."""
    out = []
    for c, a in re.findall(r'([MLC])([^MLCZ]*)', d):
        v = [float(q) for q in re.findall(r'-?\d+\.?\d*', a)]
        if c != 'C': out.append((v[0], v[1])); continue
        (x0, y0), (x1, y1, x2, y2, x3, y3) = out[-1], v
        for i in range(1, 7): t = i / 6; q = 1 - t; out.append((q**3*x0+3*q*q*t*x1+3*q*t*t*x2+t**3*x3, q**3*y0+3*q*q*t*y1+3*q*t*t*y2+t**3*y3))
    return out
def area(p): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))
def slab(d, near, far):
    """The whole outline of a flat shape with thickness: both faces and the sides between them."""
    q = nodes(d); a, b = [near(*p) for p in q], [far(*p) for p in q]; o = ''
    for i in range(len(q)):
        j = (i + 1) % len(q); f = [a[i], a[j], b[j], b[i]]; w = area(f)
        if abs(w) > 1: o += poly(f if w > 0 else f[::-1])
    return o
def smooth(pts, t=.17):
    """A closed soft shape through points."""
    n = len(pts); d = f'M{n1(pts[0][0])} {n1(pts[0][1])}'
    for i in range(n):
        p0, p1, p2, p3 = (pts[(i + j) % n] for j in (-1, 0, 1, 2)); d += f'C{n1(p1[0]+(p2[0]-p0[0])*t)} {n1(p1[1]+(p2[1]-p0[1])*t)} {n1(p2[0]-(p3[0]-p1[0])*t)} {n1(p2[1]-(p3[1]-p1[1])*t)} {n1(p2[0])} {n1(p2[1])}'
    return d + 'Z'

def sky(s):
    s.path('M0 0H1600V420H0Z', s.grad([(0, '#170d54'), (.55, '#3a1d8c'), (1, '#8a3fae')])); s.stars(74, 0, 0, W, 330)
    s.rings(XC, 400, [640, 480, 330], '#ff9a7a', .1)
    # a crescent: the disc less a smaller one
    s.path('M1424 62A62 62 0 1 0 1486 152A52 52 0 1 1 1424 62Z', '#fff0c9')
def trees(s):
    """The garden on the other side."""
    def crown(pts, c): s.path(smooth(pts, .22), c)
    def cypress(x, y, w, c): s.path(f'M{x} {y}C{x+w*.55} {y+34} {x+w} {y+84} {x+w} {y+128}Q{x+w} {y+180} {x} {y+190}Q{x-w} {y+180} {x-w} {y+128}C{x-w} {y+84} {x-w*.55} {y+34} {x} {y}Z', c)
    a, b = '#46219a', '#351a80'
    crown([(-60, 440), (-50, 300), (30, 262), (110, 282), (150, 340), (160, 440)], a); cypress(1296, 236, 30, a); cypress(1548, 214, 38, a)
    cypress(172, 196, 38, b); cypress(246, 250, 29, b); crown([(1306, 440), (1314, 330), (1382, 286), (1452, 290), (1500, 336), (1510, 440)], b)
def wall(s):
    top = 418; y = lambda h: P(0, h, WALLZ)[1]; y0, y1 = y(top), y(0)
    s.path(f'M0 {n1(y0)}H1600V{n1(y1+6)}H0Z', '#5a2eb2')
    bh, bw = 41, 112; rows = 10
    for j in range(rows):
        for i in range(-1, 16):
            x = i * bw + (bw / 2 if j % 2 else 0) - 20; q = s.r.random(); clump = math.sin(x * .0085 + j * .75) + math.cos(x * .0047 - j * .6)
            if XL - FR - 40 < x + bw / 2 < XR + FR + 60 and j > 1: continue
            if clump + q * .9 < .55: continue
            s.path(rr(n1f(x + 5), n1f(y0 + 12 + j * bh), bw - 10, bh - 9, 7), '#6d40c8' if q > .3 else '#6637bf')
    # the shadow under the coping, then its stones
    s.path(f'M0 {n1(y0)}H1600V{n1(y0+11)}H0Z', '#43208f')
    e = y0 - 25; x = -70; s.path(f'M0 {n1(e+3)}H1600V{n1(y0)}H0Z', '#43208f')
    for i in range(12):
        w = 150; s.path(rr(x, n1f(e), w - 4, 27, 6), '#8a5ae0'); s.path(f'M{x+3} {n1(e+18)}H{x+w-7}V{n1(e+21)}Q{x+w-7} {n1(e+27)} {x+w-10} {n1(e+27)}H{x+6}Q{x+3} {n1(e+27)} {x+3} {n1(e+24)}Z', '#6a3cc6'); s.path(rr(x + 5, n1f(e), w - 14, 4, 2), '#b795ff'); x += w
def n1f(v): return round(v, 1)

STEP = f'M{XC-278} {WALLZ}' + arc(XC, 0, 278, 180, 0, 262) + f'L{XC+278} {WALLZ}Z'      # half a disc, flat side to the wall
def edge(px, pz, z): t = (z - LAMP[1]) / (pz - LAMP[1]); return LAMP[0] + (px - LAMP[0]) * t
FREE = (XR - LEAF * math.cos(TH) - THICK * math.sin(TH), LEAF * math.sin(TH) - THICK * math.cos(TH))
def wedge(at): return poly([at(XL, 0), at(edge(XL, 0, 600), 600), at(edge(*FREE, 600), 600), at(*FREE), at(XR - 40, 0)])
def lawn(s, c, path, slabc, dark):
    """The ground, drawn twice: by night and in the light."""
    s.path(f'M0 {n1(ground(0, WALLZ)[1])}H1600V1000H0Z', c)
    s.path(warp(PATH, lambda x, z: ground(x, min(z, 900))), path)
    for d in STONES: s.path(d, slabc)
def mid(z): t = max(0, z - 230) / 330; return XC - 70 * t - 200 * t * t
def along(z, t, w=112):
    """A place on the path: how far down it, how far across (-1 to 1), square to its run."""
    m = (mid(z + 1) - mid(z - 1)) / 2; n = math.hypot(1, m); return mid(z) + t * w / n, z - t * w * m / n
def build_path():
    global PATH, STONES
    zs = (190, 260, 320, 380, 440, 500, 560, 640, 720); l = [along(z, -1, 122) for z in zs]; r = [along(z, 1, 122) for z in zs[::-1]]
    def run(p):
        d = ''
        for i in range(len(p) - 1):
            a, b = p[max(i-1, 0)], p[min(i+2, len(p)-1)]; d += f'C{p[i][0]+(p[i+1][0]-a[0])/6:.1f} {p[i][1]+(p[i+1][1]-a[1])/6:.1f} {p[i+1][0]-(b[0]-p[i][0])/6:.1f} {p[i+1][1]-(b[1]-p[i][1])/6:.1f} {p[i+1][0]:.1f} {p[i+1][1]:.1f}'
        return d
    PATH = f'M{l[0][0]:.1f} {l[0][1]}' + run(l) + f'L{r[0][0]:.1f} {r[0][1]}' + run(r) + 'Z'
    STONES = []
    rows = [(266, 40, (-1, -.28, .42, 1)), (308, 42, (-1, -.42, .22, 1)), (352, 44, (-1, -.2, .5, 1)), (398, 46, (-1, -.46, .3, 1)), (446, 48, (-1, -.24, .4, 1)), (496, 50, (-1, -.4, .2, 1)), (548, 52, (-1, -.2, .45, 1)), (602, 54, (-1, -.45, .3, 1))]
    for z, dz, cuts in rows:
        for a, b in zip(cuts, cuts[1:]):
            z0, z1 = z, z + dz; g = .045; q = along
            c = [q(z0 + 2, a + g), q(z0 + 2, b - g), q(z1 - 5, b - g), q(z1 - 5, a + g)]; o = []
            for i in range(4):
                (px, pz), (cx, cz), (nx, nz) = c[i-1], c[i], c[(i+1) % 4]; k = 13; e = lambda tx, tz: (cx + (tx-cx) * k / math.hypot(tx-cx, tz-cz), cz + (tz-cz) * k / math.hypot(tx-cx, tz-cz)); o.append((e(px, pz), (cx, cz), e(nx, nz)))
            d = ''
            for i, (A1, C1, B1) in enumerate(o): m = lambda u, v: (u[0] + (v[0]-u[0]) * .6, u[1] + (v[1]-u[1]) * .6); p1, p2 = m(A1, C1), m(B1, C1); d += f'{"L" if i else "M"}{A1[0]:.1f} {A1[1]:.1f}C{p1[0]:.1f} {p1[1]:.1f} {p2[0]:.1f} {p2[1]:.1f} {B1[0]:.1f} {B1[1]:.1f}'
            STONES.append(warp(d + 'Z', lambda x, z: ground(x, min(z, 900))))
build_path()

CAT = (560, 268, .76)                                   # where it sits, its size
def floor(s):
    lawn(s, '#40209a', '#5a34b8', '#6b43cb', None)
    s.path(f'M0 {n1(ground(0, WALLZ)[1])}H1600V{n1(ground(0, 6)[1])}H0Z', '#331883')
    def lit():
        lawn(s, '#c9628f', '#e27f88', '#ee9688', None)
        def ringed(r): return warp(disc(LAMP[0], LAMP[1], r), ground)
        s.clip(warp(disc(LAMP[0], LAMP[1], 850), lambda x, z: ground(x, min(z, 760))), lambda: lawn(s, '#ee8a74', '#fbab78', '#ffbd84', None))
        s.clip(warp(disc(LAMP[0], LAMP[1], 610), ground), lambda: lawn(s, '#ffb870', '#ffd08a', '#ffe09c', None))
        x, y = P(CAT[0], 0, CAT[1]); u = '#7a35a0'; s.g(f'matrix(.56 .2 .98 -.3 {x:.1f} {y-8:.1f})', lambda: s.cat(0, 0, 1, tail='curl', look=.75, base=u, dark=u, rim=u))
    s.clip(wedge(ground), lit)
def tuft(s, x, z, k, c, lean=0):
    px, py = ground(x, z); k *= scale(z); d = ''
    for a, l, w in ((-16, 20, 5), (-6, 32, 6), (6, 27, 6), (16, 17, 5)): d += f'M{n1(px+(a*.5-w)*k)} {n1(py)}Q{n1(px+(a*.6-1)*k)} {n1(py-l*.6*k)} {n1(px+(a*1.25+lean)*k)} {n1(py-l*k)}Q{n1(px+(a*.6+w)*k)} {n1(py-l*.5*k)} {n1(px+(a*.5+w)*k)} {n1(py)}Z'
    s.path(d, c)
def step(s):
    top = lambda x, z: P(x, HB, z)
    s.path(slab(STEP, top, ground), '#7a3a9e'); s.path(warp(STEP, ground), '#7a3a9e'); s.path(warp(STEP, top), '#b56bc4')
    s.clip(warp(STEP, top), lambda: (s.path(poly([top(XR - 10, -8), top(XR + 12, 0), top(XR - LEAF * math.cos(TH) + 6, LEAF * math.sin(TH) + 13), top(XR - LEAF * math.cos(TH) - 4, LEAF * math.sin(TH) - 10)]), '#9a50b2'), s.path(wedge(top), '#ffe2a0')))
    nose = warp(arc(XC, 0, 278, 180, 0, 262, 8, 'M') + arc(XC, 0, 278, 0, 180, 256.5) + 'Z', top); s.path(nose, '#d18fdd'); s.clip(wedge(top), lambda: s.path(nose, '#fff8e2'))
def frame(s):
    out, inn = arch(XL - FR, XR + FR, HB, HS), arch(XL, XR, HB, HS); at = lambda z: (lambda x, h: P(x, h, z))
    s.path(slab(out, front, at(WALLZ)), '#a83e6c')
    s.path(warp(out, front), '#f58a5f')
    # its blocks: joints run to the arch's centre, and level down the jambs
    d = ''
    def block(a, b, c):
        p = arc(XC, HS, R + FR, a, b, None, 2, 'M') + arc(XC, HS, R, b, a, None, 2) + 'Z'; s.path(warp(p, front), c)
    cuts = [0, 20, 40, 60, 80, 100, 120, 140, 160, 180]
    for i, c in ((1, '#ff9f6c'), (3, '#ec7b5c'), (5, '#ff9f6c'), (7, '#ff9f6c'), (8, '#ec7b5c')): block(cuts[i], cuts[i+1], c)
    for x0, x1 in ((XL - FR, XL), (XR, XR + FR)):
        for h0, h1, c in ((30, 110, '#ec7b5c'), (190, 268, '#ff9f6c')): s.path(warp(f'M{x0} {h0}L{x0} {h1}L{x1} {h1}L{x1} {h0}Z', front), c)
        for h in (110, 190, 268, HS): a, b = front(x0, h), front(x1, h); d += f'M{n1(a[0])} {n1(a[1])}H{n1(b[0])}'
    for a in (20, 40, 60, 120, 140, 160): a = math.radians(a); p, q = (front(XC + r * math.cos(a), HS + r * math.sin(a)) for r in (R, R + FR)); d += f'M{n1(p[0])} {n1(p[1])}L{n1(q[0])} {n1(q[1])}'
    s.add(f'<path d="{d}" fill="none" stroke="#b84a66" stroke-width="4"/>')
    # the keystone stands proud of the ring
    a, b = math.radians(100), math.radians(80); k = lambda g, r: front(XC + r * math.cos(g), HS + r * math.sin(g))
    s.solid(poly([k(a, R - 9), k(a, R + FR + 14), k(b, R + FR + 14), k(b, R - 9)]), '#ffb27c', '#c9556a', (0, -12), '#ffe0ae', (0, 5))
    # the opening: the thickness of the frame, lit, and the light behind it
    def within():
        s.path(warp(inn, front), '#ffab66'); s.path(warp(inn, at(-78)), s.grad([(0, '#ffe7a6'), (.6, '#fff6da'), (1, '#ffe9b0')]))
        s.path(poly([P(XL - 60, HB, 0), P(XR, HB, 0), P(XR, HB, -78), P(XL - 60, HB, -78)]), '#ffe2a0')
    s.clip(warp(inn, front), within)
    s.path(warp(f'M{XL-3} {HB}' + arc(XC, HS, R + 3, 180, 62, None, 6) + arc(XC, HS, R - 2, 62, 180, None, 6) + f'L{XL+2} {HB}Z', front), '#fff0c4')
def leaf(s):
    w = LEAF; h0 = HB; r = w / 2; face = arch(0, w, h0, HS); back = lambda u, h: door(u, h, -THICK)
    # its thickness, dark but for the inner corner, which catches the light
    near = lambda u, h: door(u, h, -THICK * .72)
    s.path(slab(face, door, back), '#ffcf7d'); s.path(warp(face, back), '#ffcf7d'); s.path(slab(face, door, near), '#17479c'); s.path(warp(face, near), '#17479c')
    def inside():
        s.path(warp(face, door), '#2b86d9')
        n = 6; pw = w / n
        for i, c in enumerate(('#2371c4', '#2b86d9', '#2a80d2', '#2f8fe2', '#2b86d9', '#3596e8')): s.path(warp(f'M{i*pw} 20L{i*pw} 560L{(i+1)*pw} 560L{(i+1)*pw} 20Z', door), c)
        for i in range(1, n): s.path(warp(f'M{i*pw-2.4} 20L{i*pw-2.4} 560L{i*pw+2.4} 560L{i*pw+2.4} 20Z', door), '#1a55ab')
        # a band round the edge, as on a cask
        s.path(warp(face, door) + warp(f'M{16} {h0+16}' + arc(r, HS, r - 16, 180, 0) + f'L{w-16} {h0+16}Z', door), '#1d5fb8', 1, 'fill-rule="evenodd"')
        s.path(warp(face, door) + warp(f'M{5} {h0}' + arc(r, HS, r - 5, 180, 0) + f'L{w-5} {h0}Z', door), '#8fd4ff', 1, 'fill-rule="evenodd"')
    s.clip(warp(face, door), inside)
    strap = lambda h, dx=0, dy=0, out=0: warp(f'M-7 {h-17+dy}L{196} {h-10+dy}C{206} {h-10+dy} {208} {h-24+dy} {222} {h-22+dy}C{236} {h-20+dy} {240} {h-6+dy} {262} {h+dy}C{240} {h+6+dy} {236} {h+20+dy} {222} {h+22+dy}C{208} {h+24+dy} {206} {h+10+dy} {196} {h+10+dy}L-7 {h+17+dy}Z', door)
    for h in (HS - 6, 108):
        s.path(strap(h, 0, -8), '#1a55ab'); s.path(strap(h), '#2a1763'); s.path(warp(f'M-7 {h+17}L196 {h+10}L196 {h+6}L-7 {h+12}Z', door), '#7f6be0')
        for u in (36, 96, 156, 222): s.path(warp(disc(u, h, 6), door), '#8f7cf0')
        x, y0 = front(XR, h + 25); y1 = front(XR, h - 25)[1]; s.solid(rr(n1f(x - 8), n1f(y0), 17, n1f(y1 - y0), 7), '#4a30a0', '#2a1763', (6, 0)); s.path(rr(n1f(x + 8), n1f(y0 + 13), 30, 24, 5), '#2a1763'); s.dot(x + 27, y0 + 25, 4.5, '#8f7cf0')
    # on the free edge: a ring to pull, and the keyhole under it
    u, h, sh = w - 52, 268, '#1a55ab'; g, d, l = '#ffc45e', '#c9663f', '#fff0b8'; eo = 'fill-rule="evenodd"'
    ring = lambda dy, r0, r1: warp(disc(u, h - 34 + dy, r0), door) + warp(disc(u, h - 34 + dy, r1), door)
    s.path(ring(-8, 34, 24), sh, 1, eo); s.path(warp(disc(u, h - 9, 18), door), sh)
    s.path(ring(0, 34, 23), d, 1, eo); s.path(ring(1.5, 33, 25.5), g, 1, eo); s.path(warp(arc(u, h - 34, 33, 198, 342, None, 6, 'M') + arc(u, h - 26.4, 36.1, 330.5, 209.5, None, 6) + 'Z', door), l)
    s.path(warp(disc(u, h, 18), door), d); s.path(warp(disc(u + 1, h + 1.5, 15.5), door), g); s.path(warp(disc(u - 3, h + 5, 5.5), door), l)
    esc = lambda dy, k: warp(f'M{u} {146+30*k+dy}C{u+10*k} {146+22*k+dy} {u+19*k} {146+20*k+dy} {u+19*k} {146+8*k+dy}C{u+19*k} {146-12*k+dy} {u+12*k} {146-28*k+dy} {u} {146-38*k+dy}C{u-12*k} {146-28*k+dy} {u-19*k} {146-12*k+dy} {u-19*k} {146+8*k+dy}C{u-19*k} {146+20*k+dy} {u-10*k} {146+22*k+dy} {u} {146+30*k+dy}Z', door)
    s.path(esc(-7, 1), sh); s.path(esc(0, 1), d); s.path(esc(1.5, .86), g)
    s.path(warp(disc(u, 153, 7.5) + f'M{u-3} 151L{u-7} 128L{u+7} 128L{u+3} 151Z', door), '#4a1f5e')

def key(s):
    """Hangs from (0, 0), the top of its bow."""
    g, d, l = '#ffc45e', '#dd7d45', '#fff3c4'
    bit = 'M6 170H50Q54 170 54 174V190Q54 194 50 194H34V206H50Q54 206 54 210V224Q54 228 50 228H6Z'
    s.solid(bit, g, d, (0, -5), l, (0, 4)); s.path('M6 170H16V228H6Z', d)
    s.solid(rr(-9, 84, 18, 160, 7), g, d, (6, 0)); s.path(rr(3, 116, 4, 122, 2), l)
    s.solid(rr(-17, 84, 34, 13, 6), g, d, (7, 0), l, (0, 4)); s.solid(rr(-14, 101, 28, 11, 5), g, d, (6, 0), l, (0, 4))
    s.line('M0-17C11-8 11 23 0 23', '#c9d0ff', 4)
    c = s.id(); s.defs.append(f'<clipPath id="{c}"><path clip-rule="evenodd" d="{ci(0, 44, 44)}{ci(0, 44, 26)}"/></clipPath>')
    s.add(f'<g clip-path="url(#{c})">'); s.path(ci(0, 44, 46), d); s.path(ci(7, 41, 44), g); s.add(f'<circle cx="-4.5" cy="45.5" r="47.5" fill="none" stroke="{l}" stroke-width="7"/>'); s.add('</g>')
    s.line('M0-17C-11-8-11 23 0 23', '#fff', 4); s.dot(0, -17, 5, '#fff')
def ivy(s):
    """Hangs over the coping from the other side."""
    def leafy(x, y, a, k, c, d): s.g(f'translate({x} {y}) rotate({a}) scale({k})', lambda: (s.path('M0 0C-8-12-28-10-28 12C-28 34-8 42 0 62C8 42 28 34 28 12C28-10 8-12 0 0Z', c), s.path('M0 0C8-12 28-10 28 12C28 34 8 42 0 62Z', d)))
    s.line('M1610 330C1560 332 1540 350 1532 392S1508 450 1511 510', '#176f70', 5); s.line('M1610 336C1590 350 1584 400 1588 450', '#176f70', 5)
    for x, y, a, k in ((1590, 396, 46, .74), (1522, 420, -52, .76), (1511, 462, -46, .7), (1546, 352, -36, .86), (1604, 330, 40, .9)): leafy(x, y, a, k, '#187a79', '#1f9684')
    for x, y, a, k in ((1589, 440, 6, .8), (1511, 506, -4, .76), (1512, 470, 54, .74), (1527, 412, 44, .84), (1540, 366, 50, .9), (1574, 334, 14, .96)): leafy(x, y, a, k, '#22a58c', '#34d09a')

def permission():
    s = S(37); sky(s); trees(s); wall(s); ivy(s)
    floor(s)
    for x, z, k in ((60, -16, 1), (330, -16, .8), (640, -16, .9), (1296, -16, .9), (1560, -14, 1.1)): tuft(s, x, z, k, '#331883')
    step(s); frame(s); leaf(s)
    plant_at = P(1376, 0, 84); s.path(ci(n1f(plant_at[0] - 26), n1f(plant_at[1] - 2), 92, 13), '#2b1474'); s.g(f'translate({n1(plant_at[0])} {n1(plant_at[1])}) scale(-1 1)', lambda: plant(s, 0, 0, 1.08))
    # the cat, warm on the side of the door
    cx, cy = P(CAT[0], 0, CAT[1]); cx, cy = round(cx), round(cy)
    pose = dict(tail='curl', **({'look': .75} if 'look' in S.cat.__code__.co_varnames else {}))
    s.cat(cx, cy, CAT[2], rim='#ffc27a', **pose)
    # the glider: the string comes from under its keel, behind the near wing
    gx, gy = 432, 196
    s.trail([(24, 66), (120, 84), (230, 140), (344, 176)], '#fff', 13, 6)
    s.line(f'M{gx} {gy+20}L{gx-13} {gy+158}', '#fff', 4); s.g(f'translate({gx-14} {gy+172}) rotate(5) scale(.9)', lambda: key(s))
    s.glider(gx, gy, 1.3, 46)
    for x, y, q in ((716, 560, 4), (722, 668, 3.5), (668, 616, 3), (676, 478, 3)): s.dot(x, y, q, '#ffe2a0', .9)
    return s
if __name__ == '__main__': open('../public/img/art/permission.svg', 'w').write(permission().svg())
