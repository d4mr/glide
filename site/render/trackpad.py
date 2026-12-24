"""A laptop with a bandaged trackpad and, beside it, a phone that does its job. Seen from straight above.
One lamp, up and to the left: things throw their shadow along K times their height."""
from world import *
K = (.40, .15)
SKINM = '#c9684f'
def n1(v): return f'{v:.1f}'.rstrip('0').rstrip('.').replace('-0.', '-.') if abs(v) >= .05 else '0'
def smooth(p, closed=True, t=.5):
    """One smooth outline through the points (Catmull-Rom). A point with a third value is a sharp corner."""
    n = len(p); g = (lambda i: p[i % n]) if closed else (lambda i: p[max(0, min(n - 1, i))]); d = f'M{n1(p[0][0])} {n1(p[0][1])}'
    for i in range(n if closed else n - 1):
        a, b, c, e = g(i - 1), g(i), g(i + 1), g(i + 2); u = 0 if len(b) > 2 else t / 3; v = 0 if len(c) > 2 else t / 3; u, v = u * 1.0, v * 1.0
        d += 'C' + ' '.join(n1(q) for q in (b[0] + (c[0] - a[0]) * u, b[1] + (c[1] - a[1]) * u, c[0] - (e[0] - b[0]) * v, c[1] - (e[1] - b[1]) * v, c[0], c[1]))
    return d + ('Z' if closed else '')
def spine(j, n=4):
    """Points (x, y, r, nx, ny) along the joints; the bend is smooth, the normal points to the right of travel."""
    q = [(2*j[0][0]-j[1][0], 2*j[0][1]-j[1][1], j[0][2])] + list(j) + [(2*j[-1][0]-j[-2][0], 2*j[-1][1]-j[-2][1], j[-1][2])]; o = []
    for i in range(1, len(q) - 2):
        for m in range(n + (i == len(q) - 3)):
            t = m / n; f = [.5 * (2*b + (c-a)*t + (2*a-5*b+4*c-e)*t*t + (3*b-a-3*c+e)*t**3) for a, b, c, e in zip(*[z[:3] for z in q[i-1:i+3]])]
            h = [.5 * (c-a + 2*(2*a-5*b+4*c-e)*t + 3*(3*b-a-3*c+e)*t*t) for a, b, c, e in zip(*[z[:3] for z in q[i-1:i+3]])]; l = math.hypot(h[0], h[1]) or 1; o.append((*f, -h[1]/l, h[0]/l))
    return o
def limb(j, n=2, cap=1.0, root=False):
    """A closed outline round joints (x, y, radius): one side up, round the tip, the other side down."""
    s = spine(j, n); L = [(x - a*r, y - b*r) for x, y, r, a, b in s]; R = [(x + a*r, y + b*r) for x, y, r, a, b in s]; x, y, r, a, b = s[-1]; dx, dy = b, -a
    tip = [(x - a*r*math.cos(t) + dx*r*cap*math.sin(t), y - b*r*math.cos(t) + dy*r*cap*math.sin(t)) for t in (math.pi*.25, math.pi*.5, math.pi*.75)]
    p = L + tip + R[::-1]; p[0] = (*p[0], 1); p[-1] = (*p[-1], 1); return smooth(p, t=.5)
def shade(j, w, n=3, side=1, root=.45, tip=.1):
    """The shadow along one side of a limb: its inner edge follows the bend and it tapers out at both ends."""
    s = spine(j, n); m = len(s) - 1; I, O = [], []; e = lambda t: (lambda q: q*q*(3 - 2*q))(max(0, min(1, t)))
    for i, (x, y, r, nx, ny) in list(enumerate(s))[1:]: u = (i - 1) / (m - 1); f = r * (1 - 2*w * e(u / root) * (e((1 - u) / tip + .15) if tip else 1)); f += (i == 1) * .8; I.append((x + side*nx*f, y + side*ny*f)); O.append((x + side*nx*(r + 9), y + side*ny*(r + 9)))
    return smooth([(*I[0], 1), *I[1:-1], (*I[-1], 1), (*O[-1], 1), (*O[0], 1)])
def rim(s, d, c, r, box=(-900, -900, 2600, 2600), op=1):
    m = s.id(); s.defs.append(f'<mask id="{m}" maskUnits="userSpaceOnUse" x="{box[0]}" y="{box[1]}" width="{box[2]}" height="{box[3]}"><path d="{d}" fill="#fff"/><path d="{d}" transform="translate({r[0]} {r[1]})" fill="#000"/></mask>'); return s.path(d, c, op, f'mask="url(#{m})"')
def rot(p, a): c, q = math.cos(math.radians(a)), math.sin(math.radians(a)); return p[0]*c - p[1]*q, p[0]*q + p[1]*c
def hull(p):
    p = sorted(set((round(x, 1), round(y, 1)) for x, y in p)); o = []
    for seq in (p, p[::-1]):
        h = []
        for q in seq:
            while len(h) > 1 and (h[-1][0]-h[-2][0])*(q[1]-h[-2][1]) - (h[-1][1]-h[-2][1])*(q[0]-h[-2][0]) <= 0: h.pop()
            h.append(q)
        o += h[:-1]
    return o
def poly(p): return 'M' + 'L'.join(f'{n1(x)} {n1(y)}' for x, y in p) + 'Z'
def box(w, h, r, a=0, x=0, y=0): return [(x + q[0], y + q[1]) for q in (rot((sx*(w/2-r) + r*math.cos(math.radians(t)), sy*(h/2-r) + r*math.sin(math.radians(t))), a) for sx, sy, t0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for t in range(t0, t0 + 91, 9))]
def cast(p, z): return poly(hull(p + [(x + K[0]*z, y + K[1]*z) for x, y in p]))
SH = '#1c0a4a'

# ---------------------------------------------------------------- the laptop, local origin: middle of the hinge line
DW, DH = 900, 640
def keys():
    U, V, G = 55.5, 51, 8; rows = [[1.5] + [1]*13, [1]*13 + [1.5], [1.5] + [1]*13, [1.75] + [1]*11 + [1.75], [2.25] + [1]*10 + [2.25], [1, 1, 1, 1.25, 5, 1.25, 1]]; o = []
    x0, y0 = -(14.5*U - G)/2, 24 + 12
    for j, r in enumerate(rows):
        x = x0
        for u in r: o.append((x, y0 + j*V, u*U - G, V - G)); x += u*U
    h = (V - G - 5) / 2
    y = y0 + 5*V; o += [(x, y + h + 5, U - G, h), (x + U, y, U - G, h), (x + U, y + h + 5, U - G, h), (x + 2*U, y + h + 5, U - G, h)]
    return o, (x0 - 12, y0 - 12, 14.5*U - G + 24, 6*V - G + 24)
def key(x, y, a, b, r): return f'M{n1(x+r)} {n1(y)}h{n1(a-2*r)}q{r} 0 {r} {r}v{n1(b-2*r)}q0 {r}-{r} {r}h{n1(2*r-a)}q-{r} 0-{r}-{r}v{n1(2*r-b)}q0-{r} {r}-{r}z'
def crack(p, w):
    """A split in the glass: a thin wedge that runs out to nothing."""
    m = len(p) - 1; L, R = [], []
    for i, (x, y) in enumerate(p):
        a, b = p[max(0, i-1)], p[min(m, i+1)]; l = math.hypot(b[0]-a[0], b[1]-a[1]); q = w * (1 - i/m) / 2; L.append((x - (b[1]-a[1])/l*q, y + (b[0]-a[0])/l*q)); R.append((x + (b[1]-a[1])/l*q, y - (b[0]-a[0])/l*q))
    return poly(L + R[-2::-1])
def capsule(x, y, w, h): r = h/2; return f'M{n1(x+r)} {n1(y)}H{n1(x+w-r)}A{r} {r} 0 0 1 {n1(x+w-r)} {n1(y+h)}H{n1(x+r)}A{r} {r} 0 0 1 {n1(x+r)} {n1(y)}Z'
def plaster(s, x, y, a, l=246, w=66):
    kx, ky = rot((7, 5), -a); lx, ly = rot((-3, -4), -a)
    def f():
        s.path(capsule(-l/2 + kx, -w/2 + ky, l, w), '#4a51b4', .55)
        d = capsule(-l/2, -w/2, l, w); s.solid(d, '#ffb183', '#e07f62', (lx*1.3, ly*1.3)); rim(s, d, '#ffdcb8', (-lx, -ly))
        p = rr(-36, -w/2 + 5, 72, w - 10, 7); s.solid(p, '#ffd3ac', '#eb9a76', (lx, ly))
        for i in range(4):
            for j in range(3): s.dot(-21 + 14*i, -14 + 14*j, 2.9, '#e08a68')
        for e in (-1, 1):
            for i in range(3):
                for j in ((-1, 0, 1) if i < 2 else (0,)): s.dot(e*(58 + 17*i), j*14, 2.9, '#dd7f60')
    s.g(f'translate({x} {y}) rotate({a})', f)
def lid(u, v): return u * (1 + .055*v), -3 - 182*v      # across, up the lid 0..1: it leans back and its top is nearer to us
def quad(x0, v0, x1, v1, r=0):
    """A rectangle on the screen, seen as the lid leans; r rounds its corners."""
    if not r: return poly([lid(x0, v0), lid(x1, v0), lid(x1, v1), lid(x0, v1)])
    q = r / 610; f = lambda *a: ' '.join(f'{n1(x)} {n1(y)}' for x, y in (lid(*z) for z in a))
    return f'M{f((x0+r, v0))}L{f((x1-r, v0))}Q{f((x1, v0), (x1, v0+q))}L{f((x1, v1-q))}Q{f((x1, v1), (x1-r, v1))}L{f((x0+r, v1))}Q{f((x0, v1), (x0, v1-q))}L{f((x0, v0+q))}Q{f((x0, v0), (x0+r, v0))}Z'
def macbook(s):
    w = DW/2
    # the lid
    a, b, c, e = lid(-w + 4, 0), lid(-w + 4, 1), lid(w - 4, 1), lid(w - 4, 0)
    shell = f'M{a[0]:.0f} {a[1]}L{b[0]:.0f} {b[1]+20}Q{b[0]-1:.0f} {b[1]} {b[0]+24:.0f} {b[1]}H{c[0]-24:.0f}Q{c[0]+1:.0f} {c[1]} {c[0]:.0f} {c[1]+20}L{e[0]:.0f} {e[1]}Z'
    s.path(shell, '#e9edff'); s.path(f'M{a[0]+5:.0f} {a[1]}L{b[0]+6:.0f} {b[1]+20}Q{b[0]+6:.0f} {b[1]+7} {b[0]+26:.0f} {b[1]+7}H{c[0]-26:.0f}Q{c[0]-6:.0f} {c[1]+7} {c[0]-6:.0f} {c[1]+20}L{e[0]-5:.0f} {e[1]}Z', INK)
    def scr():
        s.path(quad(-w, 0, w, 1), s.grad([(0, '#0c2f9c'), (.6, '#2f6bff'), (1, '#6cbcff')]))
        s.path(smooth([(-480, 0, 1), (-480, -78, 1), (-300, -100), (-90, -62), (130, -92), (330, -58), (480, -84, 1), (480, 0, 1)]), '#1c46cf'); s.path(smooth([(-480, 0, 1), (-480, -44, 1), (-250, -52), (20, -30), (260, -48), (480, -26, 1), (480, 0, 1)]), '#1431a0')
        s.path(quad(-w, .925, w, 1), '#0b1450', .55)
        def win(x0, v0, x1, v1, fill, bar, inside):
            s.path(quad(x0 + 9, v0 - .03, x1 + 9, v1 - .03, 14), '#0a1a78', .45); d = quad(x0, v0, x1, v1, 14); s.path(d, fill)
            def f():
                inside(); s.path(quad(x0, v1 - .075, x1, v1), bar)
                for i, q in enumerate(('#ff6b6b', '#ffc45e', '#3ddc97')): x, y = lid(x0 + 18 + 15*i, v1 - .037); s.add(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="5" ry="2.8" fill="{q}"/>')
            s.clip(d, f)
        win(-330, .3, 40, .84, '#fff', '#dfe4ff', lambda: [s.path(quad(-300, .66 - .095*i, -300 + 310*k, .695 - .095*i, 9), '#c3cbf5') for i, k in enumerate((.62, .86, .74, .5))])
        x, y = lid(312, .55)
        win(110, .22, 360, .74, '#ffb27c', '#d9e0ff', lambda: (s.add(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="22" ry="9" fill="#fff3cf"/>'), s.path(poly([lid(100, .2), lid(110, .36), lid(190, .52), lid(255, .34), lid(300, .44), lid(370, .3), lid(370, .2)]), '#8a3fb8')))
        s.path(quad(-168, .085, 164, .19, 16), '#a9c4ff', .45)
        for i, q in enumerate(('#ff7a6b', '#ffc45e', '#3ddc97', '#fff', '#ff70bd', '#7c8cff')): s.path(quad(-150 + 52*i, .105, -112 + 52*i, .17, 10), q)
    i, j = lid(-w + 16, .055), lid(-w + 16, .95); s.clip(poly([i, (j[0], j[1]), (-j[0], j[1]), (-i[0], i[1])]), scr); s.path(rr(-46, -179, 92, 10, (0, 0, 5, 5)), INK)
    # the base
    d = rr(-w, 0, DW, DH, (20, 20, 44, 44)); s.path(rr(-w + 5, 5, DW + 2, DH + 6, (20, 20, 46, 46)), '#6a72cc'); s.path(d, '#ccd4ff'); rim(s, d, '#fff', (6, 6)); 
    s.path(rr(-372, -13, 744, 19, 9), '#2b2068'); s.path(rr(-372, -13, 744, 7, (7, 7, 2, 2)), '#5a4fb0')
    ks, (x, y, a, b) = keys(); s.path(rr(x, y, a, b, 18), '#a2abea'); s.path(rr(x + 3, y + 4, a - 3, b - 4, 16), '#1e1452')
    s.path(''.join(key(x, y, a, b, 9 if b > 30 else 7) for x, y, a, b in ks), '#33297f'); s.path(''.join(key(x, y, a - 2, b - 5, 8 if b > 30 else 6) for x, y, a, b in ks), '#5044ac')
    for i in (4, 7): x, y, a, b = ks[42 + i]; s.path(rr(round(x + a/2 - 9), y + b - 14, 16, 3.5, 1.7), '#8d82e0')
    s.path(rr(-70, DH - 9, 140, 9, (9, 9, 0, 0)), '#98a2e6')
    # the trackpad, its cracks and its plasters
    X, Y, a, b = -205, 366, 410, 246; t = rr(X, Y, a, b, 24); s.path(rr(X, Y, a + 3, b + 3, 25), '#f1f3ff'); s.path(t, '#8791dd'); s.path(rr(X + 4, Y + 4, a - 4, b - 4, 21), '#b2bcf7')
    def glass():
        cx, cy = 12, Y + 120
        C1 = [([(0, 0), (52, 4), (70, -2), (118, 10), (146, 4), (200, 22)], 11), ([(0, 0), (46, -20), (74, -26), (100, -50), (132, -44), (190, -84)], 9), ([(0, 0), (-50, -8), (-84, 2), (-122, -12), (-160, 2), (-222, -14)], 11), ([(0, 0), (-60, 18), (-92, 14), (-122, 34), (-176, 40)], 8),
              ([(0, 0), (8, -40), (-4, -66), (12, -92), (4, -124)], 10), ([(0, 0), (-20, -50), (-18, -72), (-40, -104)], 7), ([(0, 0), (-8, 46), (4, 68), (-10, 96), (0, 130)], 11), ([(0, 0), (22, 50), (24, 76), (44, 106)], 7),
              ([(118, 10), (134, 34), (166, 46)], 5), ([(-122, -12), (-138, -38), (-170, -50)], 5), ([(100, -50), (104, -70), (122, -96)], 5), ([(-122, 34), (-134, 58), (-128, 82)], 4.5), ([(74, -26), (88, -14), (92, 5)], 4), ([(-84, 2), (-92, -16), (-84, -34)], 4)]
        for o, col in (((1.6, 2.2), '#eef1ff'), ((0, 0), '#4a4fb4')): s.path(''.join(crack([(cx + u + o[0], cy + v + o[1]) for u, v in p], w) for p, w in C1), col)
    s.clip(rr(X + 4, Y + 4, a - 4, b - 4, 21), glass); plaster(s, 12, Y + 121, -41); plaster(s, 14, Y + 119, 34)

# ---------------------------------------------------------------- the hand: a right one from above, 60 units to the centimetre
# Joints come from a posed skeleton (palm raised 15 degrees, index and middle finger down on the glass, ring and little finger folded).
# x, y, half width, height over the glass. The wrist is at 900 980; the knuckle row is the highest part.
INDEX = [(490, 693, 64, 348), (336, 487, 53, 252), (268, 411, 48, 138), (230, 377, 43, 42)]
MIDDLE = [(596, 618, 65, 348), (421, 376, 54, 282), (338, 283, 49, 150), (297, 250, 44, 42)]
RING = [(705, 570, 59, 318), (568, 360, 51, 186)]
LITTLE = [(815, 544, 54, 250), (731, 385, 45, 150)]
def rp(p):
    """A closed outline of straight sides; every corner (x, y, r) is rounded, starting r before it."""
    n = len(p); o = []
    for i in range(n):
        (ax, ay, *_), (x, y, r), (bx, by, *_) = p[i-1], p[i], p[(i+1) % n]; la, lb = math.hypot(ax-x, ay-y) or 1, math.hypot(bx-x, by-y) or 1; u, v = min(r, la*.5), min(r, lb*.5)
        o.append(f"{'L' if o else 'M'}{n1(x+(ax-x)/la*u)} {n1(y+(ay-y)/la*u)}Q{n1(x)} {n1(y)} {n1(x+(bx-x)/lb*v)} {n1(y+(by-y)/lb*v)}")
    return ''.join(o) + 'Z'
def frame(j):
    """For every joint the direction across the finger, to its right, halved between its two bones."""
    d = [math.atan2(b[1]-a[1], b[0]-a[0]) for a, b in zip(j, j[1:])]; m = [d[0]] + [(p+q)/2 for p, q in zip(d, d[1:])] + [d[-1]]; return [(-math.sin(q), math.cos(q)) for q in m], d
def finger(j, tip=.95, ext=90):
    """Straight bones, a little waisted, a corner at each joint, a blunt round tip. The root runs on into the hand."""
    N, d = frame(j); u, v = math.cos(d[0]), math.sin(d[0]); x, y, r = j[0][:3]; L, R = [(x+v*r-u*ext, y-u*r-v*ext, 1)], [(x-v*r-u*ext, y+u*r-v*ext, 1)]; m = len(j) - 1
    for i in range(1, m + 1):
        x, y, r = j[i][:3]; nx, ny = N[i]; p, q, o = j[i-1][:3]; w = (o+r)/2*(.98 if i == m else .94); mx, my = (p+x)/2, (q+y)/2; a, b = -math.sin(d[i-1]), math.cos(d[i-1])
        L.append((mx-a*w, my-b*w, 70)); R.append((mx+a*w, my+b*w, 70))
        if i < m: L.append((x-nx*r, y-ny*r, 22)); R.append((x+nx*r, y+ny*r, 22))
    x, y, r = j[-1][:3]; ux, uy = math.cos(d[-1]), math.sin(d[-1]); e = r*tip
    return rp(L + [(x+uy*r+ux*e, y-ux*r+uy*e, r), (x-uy*r+ux*e, y+ux*r+uy*e, r)] + R[::-1])
def side(j, end, f=.36):
    """The plane of a finger that turns away from the lamp: its right side, straight along each bone, a corner at each joint. It runs out in the valley at `end`."""
    N, d = frame(j); I, O = [(*end, 1)], [(*end, 1)]
    for i, (q, (nx, ny)) in enumerate(zip(j, N)):
        x, y, r = q[:3]; g = r*(1 - 2*f*(.7 if i == len(j)-1 else 1)); I.extend([((x+j[0][0])/2 - (x-j[0][0])*.12 + nx*g*1.1, (y+j[0][1])/2 - (y-j[0][1])*.12 + ny*g*1.1, 60)] if i == 1 else []); I.append((x+nx*g, y+ny*g, 14)) if i else 0; O.append((x+nx*r*1.4, y+ny*r*1.4, 1))
    x, y, r = j[-1][:3]; ux, uy = math.cos(d[-1]), math.sin(d[-1]); nx, ny = N[-1]; I.append((x+nx*r*.85+ux*r*.55, y+ny*r*.85+uy*r*.55, 10))
    return rp(I + O[:0:-1])
# back of the hand and thumb, clockwise from the wrist: x, y, corner, height
BACK = [(806, 1070, 30, 170), (650, 930, 60, 200), (520, 830, 40, 260), (448, 734, 34, 330), (438, 692, 24, 348), (556, 682, 10, 340), (560, 580, 30, 345), (672, 636, 10, 330), (690, 520, 40, 318), (782, 600, 10, 300), (800, 490, 40, 280), (862, 506, 40, 262), (920, 604, 60, 250), (1026, 820, 60, 150), (1034, 880, 50, 150), (1020, 946, 60, 150), (1110, 1080, 1, 100), (900, 1220, 1, 90)]
THUMB = [(228, 654, 44, 52), (364, 674, 12, 130), (446, 716, 50, 190), (640, 900, 40, 180), (880, 1040, 60, 170), (850, 1150, 1, 150), (806, 1080, 50, 150), (694, 1062, 90, 110), (590, 984, 90, 130), (494, 892, 50, 140), (440, 862, 14, 150), (386, 812, 50, 140), (322, 798, 12, 110), (206, 756, 46, 30), (176, 704, 44, 52)]
# the plane behind the knuckles falls away from the lamp: it starts in a scallop under each knuckle and runs to the wrist
FALL = [(1000, 440, 1), (838, 470, 1), (866, 548, 20), (872, 590, 20), (842, 608, 30), (784, 574, 6), (740, 640, 36), (672, 604, 6), (632, 700, 40), (564, 676, 6), (546, 764, 44), (640, 860, 90), (800, 1010, 70), (900, 1190, 1), (900, 1300, 1), (1200, 1300, 1)]
WEB = [(424, 704, 1), (446, 716, 20), (520, 812, 60), (650, 920, 60), (742, 1000, 1), (640, 938, 70), (500, 838, 60), (440, 760, 40)]
UNDER = [(170, 726, 1), (216, 730, 40), (332, 764, 8), (394, 784, 40), (456, 828, 8), (516, 866, 50), (612, 952, 90), (704, 1026, 90), (806, 1058, 60), (880, 1170, 1), (800, 1250, 1), (400, 1000, 1), (150, 800, 1)]
VALLEY = dict(I=(564, 676), M=(672, 604), R=(784, 574), L=(866, 532))
def nail(s, x, y, u, v, c='#ffd9c6'):
    """A nail on a surface that slopes: u is half its width, towards the shaded side, v half its length, towards the tip, as we see them.
    Rounded where it grows out, straight sides, a flatter free edge with a pale rim."""
    d = 'M-1-.3C-1-1.12 1-1.12 1-.3L.95.66Q.93.93.62 1Q0 1.13-.62 1Q-.93.93-.95.66Z'; i = s.id(); s.defs.append(f'<clipPath id="{i}"><path d="{d}"/></clipPath>')
    s.add(f'<g transform="matrix({u[0]} {u[1]} {v[0]} {v[1]} {x} {y})"><path d="{d}" fill="{c}"/><g clip-path="url(#{i})"><path d="M-1.1.72Q0 .92 1.1.72V1.3H-1.1Z" fill="#fff1e8"/><path d="M.42-1.2Q.68-.2.5 1.3H1.2V-1.2Z" fill="#e8a99f"/></g></g>')
def fold(s, j, i, at=0, n=2, w=.62):
    """The creases over joint i, square to the finger, on its lit side."""
    N, d = frame(j); x, y, r = j[i][:3]; a = math.degrees(math.atan2(N[i][1], N[i][0]))
    s.g(f'translate({x} {y}) rotate({a:.0f})', lambda: s.line(''.join(f'M{n1(-r*w*q-6)} {at+15*m-6*0}Q-6 {at+15*m+9} {n1(r*w*q*.6)} {at+15*m}' for m, q in zip(range(n), (1, .7))), SKINM, 5.5))
CUFF = [(-84, 58), (-46, 51), (0, 48), (46, 51), (86, 58), (97, 66), (101, 84), (102, 102), (94, 108), (50, 101), (0, 98), (-50, 101), (-91, 108), (-99, 102), (-98, 84), (-94, 66)]
SLEEVE = [(-94, 96, 1), (0, 86), (97, 96, 1), (110, 140), (118, 210), (126, 300), (134, 420, 1), (-134, 420, 1), (-126, 300), (-118, 210), (-109, 140)]
def hand(s, x, y, k):
    """x, y: where the wrist lands. Returns two functions: one draws the hand, one its shadow."""
    q3 = lambda p: [q[:3] for q in p]; fall = lambda p: [(q[0] + K[0]*q[3], q[1] + K[1]*q[3], q[2]) for q in p]; back, thumb = rp(q3(BACK)), rp(q3(THUMB)); idx, mid, rng, lit = (finger(q3(j)) for j in (INDEX, MIDDLE, RING, LITTLE))
    dark = rp(fall(BACK)) + rp(fall(THUMB)) + ''.join(finger(fall(j), ext=10) for j in (INDEX, MIDDLE, RING, LITTLE)); arm = 'rotate(-32) scale(1.72)'
    place = f'translate({n1(x - 900*k)} {n1(y - 980*k)}) scale({n1(k*1000)}e-3)'
    def f():
        # the folded parts of ring and little finger, under everything
        s.path(rp([(528, 350, 20), (546, 470, 20), (650, 620, 10), (700, 600, 10), (600, 380, 10)]) + rp([(696, 380, 20), (706, 480, 20), (760, 560, 10), (790, 520, 10), (750, 400, 10)]), SKIND)
        s.path(thumb, SKIN); s.clip(thumb, lambda: s.path(rp(UNDER), SKIND)); s.path(back, SKIN); whole = back + idx + mid + rng + lit
        for d, j in ((lit, LITTLE), (rng, RING), (mid, MIDDLE), (idx, INDEX)): s.path(d, SKIN)
        s.clip(whole, lambda: s.path(rp(FALL), BACKC)); s.clip(thumb + back, lambda: s.path(rp(WEB), SKIND))
        for d, j, v in ((lit, LITTLE, VALLEY['L']), (rng, RING, VALLEY['R']), (mid, MIDDLE, VALLEY['M']), (idx, INDEX, VALLEY['I'])): s.clip(d, lambda: s.path(side(j, v), SKIND))
        m = s.id(); a = thumb + back + idx + mid; s.defs.append(f'<mask id="{m}" maskUnits="userSpaceOnUse" x="0" y="0" width="1300" height="1400"><path d="{a}{rng}{lit}" fill="#fff"/><path d="{a}{rng}{lit}" transform="translate(9 4)"/><path d="{rp(UNDER)}M408 646L430 708 432 760H520V640ZM521 606L543 656 552 690 620 720V606Z"/></mask>'); s.path('M0 0H1300V1400H0Z', SKINL, extra=f'mask="url(#{m})"')
        for d, j, c in ((idx, INDEX, C), (mid, MIDDLE, P)):
            X, Y, r = j[-1][:3]; N, q = frame(j); ux, uy = math.cos(q[-1]), math.sin(q[-1]); e = r*.95
            s.clip(d, lambda: s.g(f'translate({X} {Y}) rotate({math.degrees(q[-1]):.0f})', lambda: s.path(f'M{n1(r*.2)} {n1(-r-6)}Q{n1(r*.62)} {n1(-r*.9)} {n1(r*.68)} 0T{n1(r*.2)} {n1(r+6)}H{n1(r*2)}V{n1(-r*2)}Z', c)))
            nail(s, n1(X - ux*3 + uy*6), n1(Y - uy*3 - ux*6), (n1(-uy*24), n1(ux*24)), (n1(ux*29), n1(uy*29))); fold(s, j, 1); fold(s, j, 2, 2, 1, .5)
        for j in (RING, LITTLE): fold(s, j, 1, 14)
        nail(s, 243, 702, (-4, 21), (-29, -4.5)); s.line('M340 694Q352 712 345 740M359 702Q367 716 362 738', SKINM, 5.5)
        s.g(f'translate(900 980) {arm}', lambda: (s.path(smooth(SLEEVE) + smooth(CUFF), '#a6f3ef'), s.solid(smooth(SLEEVE), '#2fb6c8', None, (0, 0), '#a6f3ef', (5, 0), lambda: s.path(smooth([(64, 80, 1), (74, 140), (80, 210), (86, 300), (90, 420, 1), (200, 420, 1), (200, 80, 1)]), '#1a6f9a').path(smooth([(q[0], q[1] + 11, *q[2:]) for q in CUFF]), '#1a6f9a')),
            s.solid(smooth(CUFF), '#3cc4d3', None, (0, 0), '#a6f3ef', (5, 4), lambda: s.path(smooth([(58, 40, 1), (70, 74), (74, 120, 1), (140, 120, 1), (140, 40, 1)]), '#1a6f9a'))))
    def g(): s.add('<g opacity=".55">'); s.path(dark, SH); s.g(f'translate({900 + K[0]*140:.0f} {980 + K[1]*140:.0f}) {arm}', lambda: s.path(smooth(CUFF), SH).path(smooth(SLEEVE), SH)); s.add('</g>')
    return (lambda: s.g(place, f)), (lambda: s.g(place, g))
BACKC = '#d47a5a'

def drag(p, c, n=6): return [(p[0], p[1] - .24*i/n, c, .8 - .05*i, 1 - .13*i) for i in range(n + 1)]
def trackpad():
    s = S(5)
    s.path('M0 0H1600V1000H0Z', s.grad([(0, '#7a3f9c'), (1, '#43197c')]))
    s.rings(330, 60, [1130, 790, 540], '#ffcf6b', .1)
    for y in (150, 405, 668, 952): s.line(f'M0 {y}Q500 {y+14} 900 {y-6}T1600 {y+4}', '#3f1878', 5, .45)
    LX, LY, LA, LK = 496, 268, -6, .93
    def desk(p): return [(LX + q[0]*LK, LY + q[1]*LK) for q in (rot(z, LA) for z in p)]
    w = DW/2; base = desk([(x, y + DH/2) for x, y in box(DW, DH, 44)]); top = desk([lid(-w, 1), *(lid(w - 26*(1-q)**2, 1 - .13*q*q) for q in (0, .2, .4, .6, .8, 1))]); foot = desk([(-w, 0), (w, 0)]); H1 = 120
    s.path(cast(base, 62), SH, .55); s.path(poly(hull(foot + [(x + K[0]*H1, y + K[1]*H1) for x, y in top])), SH, .55)
    s.g(f'translate({LX} {LY}) rotate({LA}) scale({LK})', lambda: macbook(s))
    PX, PY, PW, PA = 1168, 440, 248, 6; ph = box(PW - 4, PW*2.08 - 4, PW*.13, PA, PX, PY); HK = PW/7.15/60; HX, HY = 1502, 890
    s.path(cast(ph, 60), SH, .55)
    def fly(x, y, k, a, shade=False): s.g(f'translate({x} {y}) rotate({a}) scale({-k} {k})', lambda: s.path('M100-60L-104-4-34 18-20 78 -4 57 34 86Z', SH, .5) if shade else s.glider(0, 0))
    s.trail([(1400, 236), (1530, 190), (1450, 60), (1276, 86)], '#fff', 13, 5)
    fly(1188, 104, .66, -16, True); fly(1152, 90, .7, -16)
    draw, shadow = hand(s, HX, HY, HK); shadow()
    def at(j):                       # a fingertip, in fractions of the phone's screen
        q = rot((HX + (j[-1][0] - 900)*HK - PX, HY + (j[-1][1] - 980)*HK - PY), -PA); m = PW*.91; h = PW*2.08 - PW*.09; return q[0]/m + .5, q[1]/h + .5
    phone(s, PX, PY, PW, PA, pad(s, drag(at(INDEX), C) + drag(at(MIDDLE), P)))
    s.clip(poly(ph), shadow); draw()
    return s
if __name__ == '__main__': open('../public/img/art/trackpad.svg', 'w').write(trackpad().svg())
