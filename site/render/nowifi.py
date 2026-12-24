"""It works without any Wi-Fi network: a camper on a log steers the laptop glowing inside the tent.
Key light: from the right and a little above (the open tent, with the moon behind it). Horizon (eye level) y=576.
Tent: front face L-R-T, vanishing to (-1663,576); its length runs back to the right, to (2476,576)."""
from world import *

# ---------------------------------------------------------------- shapes
def f1(v): v = f'{v:.1f}'; return v[:-2] if v.endswith('.0') else v
def pt(p): return f'{f1(p[0])} {f1(p[1])}'
def sm(P, closed=True):
    """A smooth curve through points; a point with a third value is a sharp corner."""
    n = len(P); T = []
    for i, p in enumerate(P):
        a, b = P[i - 1] if closed or i else p, P[(i + 1) % n] if closed or i < n - 1 else p
        if len(p) > 2 or a is p or b is p: T.append(None); continue
        la, lb = math.dist(a[:2], p[:2]) or 1, math.dist(b[:2], p[:2]) or 1
        x = (p[0]-a[0])/la*lb + (b[0]-p[0])/lb*la; y = (p[1]-a[1])/la*lb + (b[1]-p[1])/lb*la; m = math.hypot(x, y) or 1; T.append((x/m, y/m))
    d = 'M' + pt(P[0])
    for i in range(n if closed else n - 1):
        p, q, t, u = P[i], P[(i + 1) % n], T[i], T[(i + 1) % n]; l = math.dist(p[:2], q[:2]) * .36
        if not t and not u: d += 'L' + pt(q); continue
        c = (p[0]+t[0]*l, p[1]+t[1]*l) if t else (p[0]+(q[0]-p[0])*.3, p[1]+(q[1]-p[1])*.3)
        e = (q[0]-u[0]*l, q[1]-u[1]*l) if u else (q[0]-(q[0]-p[0])*.3, q[1]-(q[1]-p[1])*.3)
        d += f'C{pt(c)} {pt(e)} {pt(q)}'
    return d + ('Z' if closed else '')
def poly(*P): return 'M' + 'L'.join(pt(p) for p in P) + 'Z'
def lerp(a, b, t): return (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)
def form(s, d, base, *layers):
    """A shape and the flat tones that lie inside it."""
    s.path(d, base); c = s.id(); s.defs.append(f'<clipPath id="{c}"><path d="{d}"/></clipPath>'); s.add(f'<g clip-path="url(#{c})">')
    for l in layers: l() if callable(l) else s.path(*l)
    return s.add('</g>')
class Limb:
    """A limb from its joints and its widths there. Side +1 is on the right of the direction of travel (down/left), -1 on its left."""
    def __init__(l, J, Wd, rho=1.5, cap=(0, 0)):
        P = [(J[0], Wd[0])]
        for i in range(1, len(J) - 1):
            a, b, c = J[i-1], J[i], J[i+1]; la, lc = math.dist(a, b), math.dist(b, c); r = min(rho * Wd[i] * .5, la * .48, lc * .48)
            p0, p2 = lerp(b, a, r/la), lerp(b, c, r/lc); w0, w2 = Wd[i]+(Wd[i-1]-Wd[i])*r/la, Wd[i]+(Wd[i+1]-Wd[i])*r/lc
            for t in (0, .33, .67, 1): q = 1-t; P.append(((q*q*p0[0]+2*q*t*b[0]+t*t*p2[0], q*q*p0[1]+2*q*t*b[1]+t*t*p2[1]), q*w0+t*w2))
        P.append((J[-1], Wd[-1])); q = []
        for u, v in zip(P, P[1:]):
            q.append(u); m = int(math.dist(u[0], v[0]) // (Wd[0] * .8)); q += [(lerp(u[0], v[0], k/(m+1)), u[1]+(v[1]-u[1])*k/(m+1)) for k in range(1, m+1)]
        P = q + [P[-1]]; l.P = P; l.N = []; l.cap = cap
        for i in range(len(P)):
            a, b = P[max(i-1, 0)][0], P[min(i+1, len(P)-1)][0]; m = math.dist(a, b) or 1; l.N.append((-(b[1]-a[1])/m, (b[0]-a[0])/m))
    def off(l, k): return [(p[0]+n[0]*w*.5*k, p[1]+n[1]*w*.5*k) for (p, w), n in zip(l.P, l.N)]
    def d(l):
        a, b = l.off(1), l.off(-1); (p0, w0), (p1, w1) = l.P[0], l.P[-1]; n0, n1 = l.N[0], l.N[-1]; o = list(a)
        if l.cap[1]: k = l.cap[1]*w1*.5; o += [(p1[0]+n1[1]*k, p1[1]-n1[0]*k)]
        else: o[-1] = (*o[-1], 0); b[-1] = (*b[-1], 0)
        o += b[::-1]
        if l.cap[0]: k = l.cap[0]*w0*.5; o += [(p0[0]-n0[1]*k, p0[1]+n0[0]*k)]
        else: o[0] = (*o[0], 0); o[-1] = (*o[-1], 0)
        return sm(o)
    def band(l, a, b, i0=0, i1=None, taper=0):
        """The strip between two offsets, following the limb. taper 1: starts from nothing, 2: ends in nothing, 3: both."""
        x, y = l.off(a)[i0:i1], l.off(b)[i0:i1]
        if taper & 1: x[0] = y[0]; x[1] = lerp(y[1], x[1], .62)
        if taper & 2: x[-1] = y[-1]; x[-2] = lerp(y[-2], x[-2], .7)
        x[0] = (*x[0][:2], 0); x[-1] = (*x[-1][:2], 0); y[0] = (*y[0][:2], 0); y[-1] = (*y[-1][:2], 0); return sm(x + y[::-1])
    def seam(l, i, h):
        """A line across the limb at sample i, bowed by h along it."""
        p, n = l.P[i][0], l.N[i]; a, b = l.off(1.1)[i], l.off(-1.1)[i]; return f'M{pt(a)}Q{pt((p[0]+n[1]*h, p[1]-n[0]*h))} {pt(b)}'

# ---------------------------------------------------------------- landscape
SKY = [(0, 440), (190, 430), (300, 440), (492, 206), (640, 360), (700, 440), (960, 440), (1050, 330), (1150, 220), (1262, 350), (1390, 430), (1500, 390), (1600, 380)]
def stars(s, n, moon, avoid):
    r = s.r; put = []
    while len(put) < n:
        x, y = r.uniform(10, 1590), 10 + 470 * r.random() ** 1.25
        top = next(a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0]) for a, b in zip(SKY, SKY[1:]) if x <= b[0])
        if y > top - 14 or math.dist((x, y), moon) < 196 or any(math.dist((x, y), q[:2]) < q[2] for q in avoid) or any(math.dist((x, y), q) < 34 for q in put): continue
        put.append((x, y)); c = r.choice(('#fff', '#ffd9a0', '#a8d8ff'))
        if len(put) % 9 == 0: q = r.uniform(7, 12); s.path(f'M{x:.0f} {y-q:.0f}Q{x:.0f} {y:.0f} {x+q:.0f} {y:.0f}Q{x:.0f} {y:.0f} {x:.0f} {y+q:.0f}Q{x:.0f} {y:.0f} {x-q:.0f} {y:.0f}Q{x:.0f} {y:.0f} {x:.0f} {y-q:.0f}', c)
        else: s.dot(x, y, r.choice((1.4, 1.8, 2.3, 3)), c, r.choice((.45, .65, .9)))
def mountain(s, out, ridge, snow, lit, dark, facets=(), sl='#eef0ff', sd='#a7a3f0'):
    """Lit from the right of the ridge line; the snow has the same two sides."""
    side = poly(*ridge, (ridge[-1][0] + 900, ridge[-1][1]), (ridge[-1][0] + 900, ridge[0][1] - 40), (ridge[0][0], ridge[0][1] - 40))
    top = min(p[1] for p in out) - 20; x0, x1 = snow[0][0], snow[-1][0]; sn = poly(*snow, (x1 + 60, top), (x0 - 60, top))
    form(s, poly(*out), dark, (sn, sd), lambda: s.clip(side, lambda: (s.path(poly(*out), lit), [s.path(poly(*f), dark) for f in facets], s.path(sn, sl))))
def spires(s, x0, x1, y, h, c, seed):
    """A far shore of firs, as one silhouette."""
    r = random.Random(seed); x = x0; d = f'M{x0} {y+40}V{y}'
    while x < x1:
        w = r.uniform(19, 30); q = h * r.uniform(.55, 1); b = y + r.uniform(-3, 3); d += f'L{x+w*.27:.1f} {b-q*.34:.0f}H{x+w*.14:.1f}L{x+w*.38:.1f} {b-q*.64:.0f}H{x+w*.28:.1f}L{x+w*.5:.1f} {b-q:.0f} {x+w*.72:.1f} {b-q*.64:.0f}H{x+w*.62:.1f}L{x+w*.86:.1f} {b-q*.34:.0f}H{x+w*.73:.1f}L{x+w:.1f} {b:.0f}'; x += w
    s.path(d + f'V{y+40}Z', c)
def pine(s, x, y, h, seed, c=('#1f8590', '#135268', '#0d3b57'), n=5):
    """A fir: drooping tiers, each shading the one below it, lit from the right."""
    r = random.Random(seed); s.add(f'<ellipse cx="{x-h*.08:.0f}" cy="{y+3}" rx="{h*.17:.0f}" ry="{h*.022:.0f}" fill="#190e66"/>'); s.path(f'M{x-h*.022:.0f} {y-h*.2:.0f}H{x+h*.022:.0f}L{x+h*.032:.0f} {y+3}Q{x} {y+8} {x-h*.032:.0f} {y+3}Z', '#4a2468')
    for i in range(n - 1, -1, -1):
        t = (i + 1) / n; w = h * (.05 + .17 * t ** .9); yb = y - h * (1 - (.2 + .72 * t)) ; yt = y - h if i == 0 else y - h * (1 - (.72 * (t - .24)))
        a, b = w * r.uniform(.92, 1.08), w * r.uniform(.92, 1.08); m = r.uniform(-.1, .1) * w; dr = h * .02
        d = f'M{x} {yt:.0f}Q{x+b*.32:.0f} {yb-h*.075:.0f} {x+b:.0f} {yb:.0f}Q{x+b*.72:.0f} {yb+dr*.6:.0f} {x+b*.5:.0f} {yb-dr*.1:.0f}Q{x+b*.3:.0f} {yb+dr*1.5:.0f} {x+m:.0f} {yb+dr*.4:.0f}Q{x-a*.25:.0f} {yb+dr*1.6:.0f} {x-a*.5:.0f} {yb:.0f}Q{x-a*.72:.0f} {yb+dr*.7:.0f} {x-a:.0f} {yb+dr*.1:.0f}Q{x-a*.32:.0f} {yb-h*.075:.0f} {x} {yt:.0f}Z'
        up = yb - h * .115
        form(s, d, c[0], (f'M{x} {yt:.0f}Q{x+w*.02:.0f} {yb-h*.06:.0f} {x+w*.26:.0f} {yb+dr*2:.0f}H{x-w*1.2:.0f}V{yt:.0f}Z', c[1]), *([(f'M{x-w} {up-20:.0f}H{x+w}L{x+w*.72:.0f} {up+h*.012:.0f}Q{x+w*.3:.0f} {up+h*.05:.0f} {x} {up+h*.035:.0f}Q{x-w*.4:.0f} {up+h*.05:.0f} {x-w*.8:.0f} {up:.0f}Z', c[2])] if i else []))
def tuft(s, x, y, k, c, seed=1):
    """A few blades from one root, leaning their own way."""
    r = random.Random(seed); d = ''
    for a in (-.9, -.45, 0, .4, .85):
        a += r.uniform(-.15, .15); h = 34 * k * r.uniform(.65, 1) * (1 - .35 * abs(a)); tx, ty = x + math.sin(a) * h * 1.1, y - math.cos(a) * h; bx = x + a * 9 * k; w = 3 * k
        m = bx + a * h * .25; d += f'M{bx-w:.1f} {y}Q{m-w:.1f} {y-h*.55:.1f} {tx:.1f} {ty:.1f}Q{m+w:.1f} {y-h*.5:.1f} {bx+w:.1f} {y}Z'
    s.path(d, c)
def stone(s, x, y, k, c=('#6a57c8', '#41329a')):
    s.add(f'<ellipse cx="{x-8*k:.0f}" cy="{y}" rx="{42*k:.0f}" ry="{6*k:.0f}" fill="#190e66"/>')
    form(s, sm([(x-30*k, y, 0), (x-27*k, y-15*k), (x-10*k, y-27*k), (x+13*k, y-24*k), (x+28*k, y-10*k), (x+31*k, y, 0)]), c[0], (f'M{x-34*k:.0f} {y+4}V{y-34*k:.0f}H{x-2*k:.0f}Q{x-12*k:.0f} {y-12*k:.0f} {x+12*k:.0f} {y+4}Z', c[1]))

def land(s):
    moon = (1392, 194); s.path('M0 0H1600V1000H0Z', s.grad([(0, '#0b0b4d'), (.38, '#2b2aa8'), (.62, '#7a49d0'), (.74, '#d873b4')]))
    stars(s, 74, moon, [(772, 330, 118), (650, 350, 40), (600, 380, 40), (690, 165, 130), (690, 135, 90), (118, 262, 150), (118, 230, 100)]); s.rings(*moon, [172, 126], '#ffe9b0', .13)
    s.solid(ci(*moon, 80), '#ffe7a8', '#f6bf6b', (-16, -12)); s.dot(1366, 174, 13, '#f6cf85'); s.dot(1412, 222, 8, '#f6cf85'); s.dot(1404, 158, 6, '#f6cf85')
    cloud(s, 690, 172, .5, '#5546cc', '#4335b0'); cloud(s, 118, 262, .62, '#5a4ad8', '#4638b6')
    # the far range, then the near one
    s.path(poly((-20, 760), (-20, 500), (60, 452), (120, 486), (190, 440), (520, 520), (700, 480), (760, 500), (842, 424), (878, 458), (906, 452), (972, 526), (1040, 492), (1300, 520), (1390, 452), (1432, 480), (1500, 408), (1540, 440), (1620, 400), (1620, 760)), '#5a47cf')
    s.path(poly((842, 424), (878, 458), (906, 452), (972, 526), (1036, 640), (896, 620), (860, 540), (872, 490), (848, 462)), '#7159e0')
    s.path(poly((1500, 408), (1540, 440), (1620, 400), (1620, 700), (1530, 640), (1512, 540), (1526, 490), (1504, 450)), '#7159e0')
    mountain(s, [(780, 760), (858, 630), (900, 596), (960, 500), (1010, 456), (1050, 380), (1092, 340), (1128, 262), (1150, 244), (1176, 280), (1222, 312), (1262, 384), (1330, 430), (1392, 520), (1450, 556), (1600, 760)],
        [(1150, 244), (1158, 300), (1138, 352), (1176, 430), (1150, 520), (1210, 620), (1190, 760)],
        [(1060, 392), (1082, 372), (1098, 398), (1118, 366), (1132, 424), (1150, 392), (1170, 436), (1186, 376), (1212, 398), (1226, 362), (1250, 388), (1290, 400)], '#6450dc', '#3b2ba8', [[(1262, 384), (1330, 430), (1392, 520), (1320, 700), (1290, 590), (1310, 500), (1268, 440)]])
    mountain(s, [(20, 760), (160, 620), (224, 572), (290, 470), (336, 440), (402, 340), (440, 312), (492, 226), (516, 252), (538, 262), (586, 344), (640, 380), (688, 462), (752, 510), (808, 600), (870, 640), (960, 760)],
        [(492, 226), (502, 290), (478, 340), (520, 430), (492, 500), (560, 600), (536, 760)],
        [(384, 366), (410, 350), (428, 384), (452, 356), (470, 420), (492, 380), (512, 416), (526, 356), (550, 386), (566, 346), (584, 366), (604, 356)], '#6450dc', '#3b2ba8', [[(640, 380), (688, 462), (752, 510), (808, 600), (740, 740), (696, 640), (710, 560), (656, 470)]])
    # forest, lake, near shore
    spires(s, -10, 1610, 690, 58, '#33249a', 5)
    s.path('M0 688H1600V790H0Z', '#6a4ed0'); s.path('M0 688H1600V699H0Z', '#2a1d86')
    for x, y, w in ((610, 716, 90), (724, 727, 60), (560, 740, 120), (700, 752, 84), (170, 722, 46), (1510, 716, 70), (1550, 734, 50)): s.path(rr(x, y, w, 4, 2), '#a78cf0')
    s.path(sm([(-20, 752, 0), (120, 742), (330, 758), (560, 776), (760, 768), (980, 746), (1240, 738), (1440, 742), (1620, 730, 0), (1620, 1020, 0), (-20, 1020, 0)]), '#32209a')
    s.path(sm([(-20, 806, 0), (180, 790), (420, 806), (640, 830), (860, 816), (1160, 790), (1420, 788), (1620, 776, 0), (1620, 1020, 0), (-20, 1020, 0)]), '#271783')

# ---------------------------------------------------------------- tent
L, R, T, R2, T2, L2 = (770, 868), (1270, 928), (1015, 392), (1525, 853), (1315, 430), (1083, 814)
def tent(s):
    # light on the grass, thrown out of the door
    s.path(sm([(786, 872, 0), (640, 886), (470, 930), (420, 968), (520, 992), (760, 1004), (980, 996), (1150, 962), (1256, 926, 0)]), '#40239a')
    s.path(sm([(800, 872, 0), (700, 892), (598, 930), (590, 956), (700, 976), (880, 974), (1080, 946), (1230, 922, 0)]), '#6c369f')
    s.path('M1262 930L1270 926Q1396 900 1524 853L1510 875Q1400 926 1286 952Z', '#190e66')
    # ropes at the back
    s.line('M1315 430L1580 838', '#d9b0b8', 3); s.path('M1574 826l12 4-6 26-8-2Z', '#c9b8ff')
    # long side: sagging a little between the poles
    side = f'M{pt(T)}Q1165 420 {pt(T2)}Q1408 650 {pt(R2)}Q1396 902 {pt(R)}Q1130 640 {pt(T)}Z'
    form(s, side, '#dc5478',
         (sm([(1000, 520, 0), (1130, 470), (1250, 520), (1330, 640), (1330, 780), (1290, 960, 0), (1200, 960, 0)]), '#ee6c74'),
         (sm([(1020, 640, 0), (1130, 590), (1210, 650), (1244, 760), (1236, 960, 0)]), '#ff8a6e'),
         (f'M{pt(R)}Q1396 902 {pt(R2)}L1514 830Q1390 872 1256 898Z', '#b13a72'),
         ('M1165 396L1405 900 1399 901 1160 396Z', '#b13a72'),
         (f'M1012 388L1318 424 1322 440Q1165 428 1018 402Z', '#ffd9a0'))
    # inside: far-side wall, floor, a little of the back wall
    door = poly(L, T, R)
    def inside():
        s.path(poly(L, T, T2, L2), '#f58a55'); s.path(poly(L2, T2, R2), '#d9606a'); s.path(ci(1032, 566, 250), '#ffa75c'); s.path(ci(1032, 566, 150), '#ffc56c'); s.path(poly(L2, T2, R2), '#e2655f'); s.clip(poly(L2, T2, R2), lambda: s.path(ci(1032, 566, 190), '#f58a55'))
        s.path(poly(L, L2, R2, R), '#a23e7e'); s.path(poly((830, 875), (1064, 830), (1300, 850), (1238, 924)), '#c4567f')
        # lantern on the ridge
        s.path(ci(1032, 566, 62), '#ffda8c'); s.line('M1032 400V526', '#8a3a68', 3)
        s.line('M1018 544Q1018 526 1032 526T1046 544', '#5a2c74', 4); s.path(rr(1014, 543, 36, 9, 4), '#5a2c74'); s.path(rr(1017, 552, 30, 34, 4), '#fff7d8'); s.path(rr(1027, 558, 10, 24, 5), '#ffd257'); s.path(rr(1012, 585, 40, 10, 4), '#5a2c74')
        crate(s, 1004, 884)
    s.clip(door, inside)
    flaps(s)
def crate(s, x, y):
    """A wooden crate and the laptop on it, turned like the door."""
    s.path(poly((x-122, y-17), (x+122, y+12), (x+164, y), (x+176, y+11), (x+128, y+27), (x-130, y-4)), '#7f2f70')
    def f():
        w, h = 122, 58; dx, dy = 42, -17
        s.path(poly((w, -h), (w+dx, -h+dy), (w+dx, dy), (w, 0)), '#8f3f6a'); s.path(poly((-w, -h), (-w+dx, -h+dy), (w+dx, -h+dy), (w, -h)), '#ffd08a')
        s.path(poly((-w, -h), (w, -h), (w, 0), (-w, 0)), '#6b2a5e')
        for i in range(3): s.path(rr(-w, -h+i*20, 2*w, 17, 2), ('#d9803f', '#cc7240', '#bb6242')[i])
        for a in (-w, w-17): s.path(rr(a, -h, 17, h-1, 2), '#e8964c'); [s.dot(a+8.5, -h+8.5+i*20, 2.2, '#8f3f4a') for i in range(3)]
        for i in range(3): s.path(poly((w+4, -h+i*20), (w+dx, -h+dy+i*20), (w+dx, -h+dy+i*20+16), (w+4, -h+i*20+16)), '#a84d55')
        s.path(rr(-104, -h-5, 214, 5, 2), '#b9694f')
        laptop(s, 6, -h-14, 188)
    s.g(f'matrix(1 .12 0 1 {x} {y})', f)
def flaps(s):
    O, D, S1 = '#ff9a5e', '#e8644f', '#ffe3a6'
    # door curtains, tied back to the poles at two thirds of their height
    left = [(1015, 392, 0), (1004, 452), (956, 572), (884, 672), (872, 694, 0), (876, 730), (882, 790), (858, 880, 0), (770, 868, 0)]
    right = [(1015, 392, 0), (1034, 470), (1086, 590), (1148, 706), (1160, 726, 0), (1156, 770), (1158, 830), (1186, 918, 0), (1270, 928, 0)]
    form(s, sm(left), O, (sm([(1008, 392, 0), (960, 520), (880, 650), (858, 694, 0), (830, 780), (806, 884, 0), (740, 880, 0), (980, 392, 0)]), D),
         (sm([(872, 694, 0), (856, 760), (836, 884, 0), (824, 884, 0), (840, 770)]), D), (sm([(874, 694, 0), (868, 780), (850, 884, 0), (900, 884, 0), (900, 780), (880, 700, 0)]), '#ffbd78'),
         (sm([(1016, 392, 0), (1004, 452), (956, 572), (884, 672), (870, 696, 0), (864, 690, 0), (944, 570), (994, 450)]), S1))
    form(s, sm(right), '#f07a58', (sm([(1160, 726, 0), (1172, 800), (1206, 930, 0), (1224, 930, 0), (1186, 800)]), '#cf4f62'), (sm([(1020, 400, 0), (1100, 590), (1172, 726, 0), (1216, 810), (1250, 940, 0), (1290, 940, 0)]), '#cf4f62'),
         (sm([(1158, 720, 0), (1156, 770), (1158, 830), (1186, 918, 0), (1194, 922, 0), (1168, 830), (1166, 770)]), '#ffbd78'), (sm([(1015, 392, 0), (1034, 470), (1086, 590), (1148, 706), (1160, 728, 0), (1166, 720, 0), (1096, 584), (1046, 470)]), S1))
    for a, b in (((848, 700), (880, 692)), ((1154, 724), (1186, 734))): s.line(f'M{pt(a)}L{pt(b)}', '#8a2f6e', 8)
    # poles along the front edges, and the lip of the groundsheet
    s.line(f'M{pt(L)}L{pt(lerp(L, T, 1.05))}', '#fff0c8', 8); s.line(f'M{pt(R)}L{pt(lerp(R, T, 1.05))}', '#ffcf8f', 8)
    s.path(poly((764, 866), (1274, 927), (1274, 936), (764, 875)), '#7a2f78')
    s.line('M1015 392L805 936', '#ffe3b0', 3); s.path('M795 928l13 4-8 28-9-3Z', '#d9ccff')
    s.path(poly((762, 860), (772, 862), (766, 886), (758, 884)), '#d9ccff'); s.path(poly((1268, 920), (1279, 922), (1276, 950), (1267, 948)), '#d9ccff')

# ---------------------------------------------------------------- the camper. Head = 116 high
SK, SD, SL = SKIN, SKIND, SKINL
def hull(P):
    P = sorted(P); o = []
    for S_ in (P, P[::-1]):
        h = []
        for p in S_:
            while len(h) > 1 and (h[-1][0]-h[-2][0])*(p[1]-h[-2][1]) - (h[-1][1]-h[-2][1])*(p[0]-h[-2][0]) <= 0: h.pop()
            h.append(p)
        o += h[:-1]
    return o
def log(s):
    s.path(sm([(300, 946), (180, 936), (30, 880), (20, 846), (120, 842), (300, 900)]), '#190e66')
    a, b, ra, rb = (296, 878), (150, 806), 64, 49
    pts = [(c[0]+rr_*.89*math.cos(k*math.pi/30), c[1]+rr_*math.sin(k*math.pi/30)) for c, rr_ in ((a, ra), (b, rb)) for k in range(60)]
    form(s, poly(*hull(pts)), '#6b3a86', (poly((60, 800), (150, 818), (290, 904), (290, 960), (60, 960)), '#472268'), (poly((90, 750), (150, 757), (300, 814), (300, 824), (140, 768), (90, 768)), '#c08ac0'),
         (sm([(168, 760, 0), (190, 790), (240, 818), (300, 832, 0), (320, 800, 0), (200, 740, 0)]), '#472268'),
         lambda: [s.line(d, '#472268', 4) for d in ('M150 784L212 814', 'M176 812L262 856', 'M118 794L150 810', 'M232 806L262 820')])
    s.path(ci(*a, 57, ra), '#5a2c74'); s.path(ci(*a, 50, 57), '#ffb98a'); s.clip(ci(*a, 50, 57), lambda: s.path(sm([(230, 800, 0), (270, 822), (258, 880), (290, 930), (340, 944, 0), (230, 944, 0)]), '#e88a6a'))
    for r in (38, 25, 12): s.add(f'<ellipse cx="{a[0]+2}" cy="{a[1]-2}" rx="{r*.88:.0f}" ry="{r}" fill="none" stroke="#c9654f" stroke-width="3.5"/>')
    s.line('M312 836L306 852M264 900L276 892', '#c9654f', 3.5)
PANT, PANTD, PANTL = '#5870ee', '#3540b0', '#a9bcff'
def boot(s, x, y, far=False):
    """Side view, toe to the right; (x, y) is the back of the heel on the ground. 116 long."""
    c = ('#8c3552', '#6a2347', '#a07a9c') if far else ('#c9573f', '#8f3049', '#ffe0b8')
    def f():
        s.path(rr(10, -82, 45, 24, 6), '#c9a5b0' if far else '#ffe9cf')
        form(s, sm([(5, -64, 0), (58, -64, 0), (62, -48), (84, -36), (106, -27), (115, -10, 0), (2, -10, 0), (3, -34)]), c[0], (sm([(0, -70, 0), (24, -70, 0), (27, -44), (46, -23), (90, -16), (118, -14, 0), (118, 0, 0), (0, 0, 0)]), c[1]))
        s.path(rr(3, -67, 57, 8, 4), c[1])
        s.path('M2-12H115Q119-12 118-6L117-3Q116 0 112 0H52L46-4H38L34 0H5Q1 0 1-4Z', c[2])
        for i in range(3): s.line(f'M{50+i*9}{-51+i*7}L{61+i*10}{-48+i*6}', c[2], 3.4)
    s.g(f'translate({x} {y})', f)
def leg(s, J, Wd, c, rim=None):
    l = Limb(J, Wd, 2.3); form(s, l.d(), c[0], (l.band(.15, 1.3), c[1]), *([(l.band(-.86, -1.2, 2), rim)] if rim else []))
    e = Limb([lerp(J[-1], J[-2], .06), lerp(J[-1], J[-2], -.03)], [Wd[-1]+5]*2); form(s, e.d(), c[0], (e.band(.15, 1.3), c[1])); return l
SEAM = '#c9653f'
def arm(): return Limb([(280, 624), (330, 742), (442, 658)], [72, 62, 36], 2.2, (1, 0))
def torso(s):
    d = sm([(268, 574, 0), (232, 604), (206, 660), (198, 728), (206, 788, 0), (262, 796), (330, 784, 0), (352, 764, 0), (356, 712), (352, 656), (336, 606), (326, 576, 0)])
    form(s, d, '#ffc45e', (sm([(262, 560, 0), (276, 610), (264, 680), (256, 750), (268, 810, 0), (180, 810, 0), (180, 560, 0)]), '#e58a45'),
         lambda: s.g('translate(5 11)', lambda: s.path(arm().d(), '#d0743a')), lambda: [s.line(q, SEAM, 4) for q in ('M190 668Q220 684 256 678T370 650', 'M188 730Q218 746 256 742T370 712')])
    s.line('M205 789Q262 803 330 785L351 766', SEAM, 9)
def head(s):
    # hair behind, neck, face to the right
    s.path(sm([(270, 470, 0), (256, 505), (252, 540), (242, 568), (262, 590), (310, 580), (320, 500, 0)]), '#3b1c5e')
    s.path(sm([(292, 530, 0), (336, 545, 0), (334, 600, 0), (284, 600, 0)]), SD)
    face = sm([(292, 470, 0), (364, 462, 0), (370, 480), (369, 497), (377, 508), (386, 517), (383, 524), (375, 526, 0), (379, 533), (374, 538, 0), (377, 543), (372, 549), (373, 559), (362, 567), (342, 565), (316, 555), (298, 538), (288, 516)])
    form(s, face, SD, (sm([(322, 440, 0), (318, 510), (327, 540), (350, 555), (372, 568, 0), (400, 560, 0), (400, 440, 0)]), SK))
    form(s, sm([(272, 470, 0), (352, 460, 0), (352, 474, 0), (334, 482), (325, 500), (316, 512), (312, 534), (300, 556), (280, 572), (258, 570, 0), (268, 540), (266, 510)]), '#3b1c5e', (sm([(290, 470, 0), (296, 510), (282, 556), (268, 580, 0), (274, 580, 0), (290, 556), (304, 510), (300, 470, 0)]), '#6b4a94'))
    s.path(sm([(306, 512), (312, 501), (323, 502), (327, 512), (321, 525), (313, 532), (307, 524)]), SK); s.line('M312 512Q317 506 321 511T315 523', SD, 3)
    s.add(f'<ellipse cx="359.5" cy="505" rx="3.7" ry="5.8" fill="{INK}"/>'); s.dot(361, 502.6, 1.4, '#fff'); s.line('M353 500.6Q357 497.4 363 498.8', INK, 2.2); s.line('M349 489.4Q356 484.6 365 487.4', '#3b1c5e', 3.4)
    s.path('M374.4 537.7Q369.6 536.9 366.7 532.9Q366.1 532.3 365.6 532.7Q365.1 533.2 365.4 533.9Q368.6 538.4 374.4 538.5Z', '#8d3a4a'); s.path(ci(345, 523, 8, 5.4), '#ff8f7a', .55)   # the mouth starts where the lips meet
    # beanie
    s.solid(ci(304, 407, 17), '#ffd9e6', '#e08fc0', (6, -5))
    form(s, sm([(262, 478, 0), (262, 446), (282, 422), (314, 413), (344, 421), (363, 444), (368, 468, 0)]), '#ff6f91', (sm([(250, 490, 0), (300, 490, 0), (292, 446), (306, 408, 0), (250, 408, 0)]), '#c43f84'), lambda: [s.line(q, '#c43f84', 3.5) for q in ('M326 470Q330 440 314 414', 'M350 470Q352 442 332 418')])
    b = Limb([(264, 476), (316, 470), (366, 458)], [25, 26, 24], 3, (.6, .6)); form(s, b.d(), '#ff9ab0', (sm([(240, 440, 0), (298, 440, 0), (296, 470), (300, 500, 0), (240, 500, 0)]), '#d9558f'), lambda: [s.line(f'M{x} {469-(x-264)*.115-max(0, x-316)*.125:.1f}l1 13', '#d9558f' if x > 296 else '#b8407f', 3) for x in range(264, 372, 12)])
def collar(s):
    form(s, sm([(240, 604), (229, 584), (240, 565), (264, 558), (286, 566), (292, 596), (268, 612)]), '#e58a45', (sm([(222, 586, 0), (240, 594), (266, 588), (290, 590, 0), (290, 620, 0), (222, 620, 0)]), '#c9703f'))
    form(s, sm([(272, 560, 0), (304, 573), (337, 562, 0), (344, 582), (340, 604, 0), (302, 614), (266, 604, 0), (264, 582)]), '#ffd27a', (sm([(250, 550, 0), (284, 562, 0), (282, 584), (292, 620, 0), (250, 620, 0)]), '#d47c3f'), lambda: s.line('M331 562Q337 582 332 612', SEAM, 3.5))
def rp(P):
    """A polygon with straight sides and rounded corners: (x, y, corner radius)."""
    n = len(P); d = ''
    for i, p in enumerate(P):
        a, b = P[i-1], P[(i+1) % n]; la, lb = math.dist(a[:2], p[:2]) or 1, math.dist(b[:2], p[:2]) or 1; r = min(p[2] if len(p) > 2 else 0, la*.5, lb*.5)
        d += ('L' if d else 'M') + (f'{pt(lerp(p, a, r/la))}Q{pt(p)} {pt(lerp(p, b, r/lb))}' if r else pt(p))
    return d + 'Z'
class Digit:
    """A finger from its joints (x, y, half width): straight bones, corners at the joints, a rounded tip. Side +1 is on the right of its direction."""
    def __init__(f, J):
        f.J = J; f.D = []
        for a, b in zip(J, J[1:]): m = math.dist(a[:2], b[:2]); f.D.append(((b[0]-a[0])/m, (b[1]-a[1])/m))
    def side(f, k):
        o = []
        for i, (x, y, r) in enumerate(f.J):
            u, v = f.D[max(i-1, 0)], f.D[min(i, len(f.D)-1)]; nx, ny = -u[1]-v[1], u[0]+v[0]; m = math.hypot(nx, ny); q = r*k/m/max(.6, m/2); o.append((x+nx*q, y+ny*q, r*(.75 if 0 < i < len(f.J)-1 else .4)))
        return o
    def tip(f, k, e): (x, y, r), (a, b) = f.J[-1], f.D[-1]; return (x+a*r*e-b*r*k, y+b*r*e+a*r*k, r*.7)
    def d(f): return rp(f.side(-1) + [f.tip(-.8, .95), f.tip(.8, .95)] + f.side(1)[::-1])
    def strip(f, a, b, i=0):
        """The part between two offsets, the whole length from joint i to the tip."""
        return rp([(*p[:2], p[2]*.5) for p in f.side(a)[i:]] + [f.tip(a, 1.3), f.tip(b, 1.3)] + [(*p[:2], p[2]*.5) for p in f.side(b)[i:][::-1]])
def hand(s):
    """The near (right) hand under the phone, seen from its thumb side: the ball, two joints and pad of the thumb in front,
    index, middle and ring finger behind, their pads on the phone's back. Ten times life in the picture; wrist at (290, 915)."""
    LINE, MID = '#b9614f', '#c66d59'
    # heel of the hand, then the fingers at the back, far to near
    s.path(rp([(120, 900), (200, 782, 40), (380, 640, 50), (480, 640), (420, 900)]), '#96405a')
    s.path(rp([(520, 700), (560, 400), (700, 170), (770, 170), (800, 420), (680, 640)]), '#7c2c4c')
    r = Digit([(556, 690, 56), (646, 418, 50), (664, 236, 46), (664, 90, 40)]); s.path(r.d(), '#96405a')
    m = Digit([(648, 650, 58), (784, 392, 54), (790, 200, 48), (752, 60, 42)]); form(s, m.d(), MID, (m.strip(-1.4, -.62), SD))
    # palm, back of the hand and index finger: one outline
    out = [(896, 401, 44), (746, 652, 50), (470, 884, 120), (350, 1016)]; inn = [(636, 592, 24), (785, 394, 24), (765, 268, 26), (716, 180)]
    form(s, rp([(150, 960), (420, 690), (560, 640)] + inn + [(748, 106), (790, 136), (856, 243, 36)] + out + [(240, 1060)]), SK,
         (rp([(560, 664), (560, 560), (700, 100), (740, 100), (742, 172), (799, 257, 30), (824, 404, 30), (680, 634, 60), (616, 676, 20)]), SD),
         (rp([(790, 120), (844, 246, 36), (882, 398, 44), (735, 643, 50), (461, 874, 120), (338, 1008), (380, 1050), (960, 700), (960, 120)]), SL))
    # phone, in steep view: its glass, its near edge
    s.path(rp([(142, 628, 26), (281, 744, 22), (844, 73, 22), (705, -43, 30)]), '#aab4ff'); s.path(rp([(142, 628, 26), (246, 715, 26), (809, 44, 26), (705, -43, 26)]), '#eef1ff')
    def glass():
        s.path('M0-100H900V800H0Z', '#2b6bff'); s.path(rp([(205, 578, 14), (268, 631, 14), (640, 188, 14), (577, 135, 14)]), '#8fe3ff')
        s.path(rp([(392, 330), (520, 480), (560, 430), (460, 270)]), '#3f9fe6')
    s.clip(rp([(156, 627, 18), (245, 701, 18), (795, 45, 18), (706, -29, 18)]), glass); s.path(rp([(712, 12, 9), (738, 34, 9), (703, 76, 9), (677, 54, 9)]), INK)
    s.path(rp([(690, 226, 5), (700, 234, 5), (640, 306, 5), (630, 298, 5)]), '#6a74d8')
    # thumb: ball, knuckle, end joint, pad on the glass
    ball = rp([(150, 960), (232, 806, 60), (340, 700, 60), (452, 590, 40), (484, 456, 40), (420, 342, 36), (428, 280, 40), (486, 268, 40), (604, 420, 60), (592, 580, 50), (604, 668, 60), (470, 812, 90), (400, 900, 60), (300, 1040)])
    def th():
        s.path(rp([(140, 980), (232, 806, 60), (452, 590, 40), (484, 456, 40), (420, 342, 36), (420, 260), (452, 262), (470, 330, 30), (532, 446, 40), (512, 596, 50), (420, 730, 90), (330, 850, 80), (250, 1000)]), SD)
        s.path(rp([(478, 250), (604, 420, 60), (592, 580, 50), (610, 680), (660, 680), (660, 250)]), SK)
    form(s, ball, SK, th, (rp([(360, 680), (452, 590, 40), (484, 456, 40), (420, 342, 36), (424, 284), (434, 340, 30), (497, 456, 40), (463, 600, 40)]), '#9fe6ff'))
    s.line('M598 640Q590 720 480 806', LINE, 7); s.line('M588 426Q574 432 560 428M592 450Q578 457 564 454', LINE, 6)
def camper(s):
    # far leg and far arm
    s.rings(478, 606, [84, 58], '#8fe3ff', .12)
    s.path(ci(566, 902, 74, 9), '#190e66'); boot(s, 504, 902, True); leg(s, [(280, 750), (464, 710), (530, 838)], [80, 66, 50], ('#3a47b8', '#2b3192'))
    a = Limb([(314, 690), (336, 716), (418, 693.5)], [48, 46, 36]); form(s, a.d(), '#d9803f', (a.band(.2, 1.2), '#b85a3c')); farhand(s); a = Limb([(411, 695.5), (429, 690.5)], [40, 38]); form(s, a.d(), '#c9653f', (a.band(.2, 1.2), '#a3493f'))
    # near leg
    s.path(ci(436, 928, 84, 10), '#190e66'); boot(s, 384, 928); leg(s, [(256, 762), (424, 734), (414, 866)], [84, 72, 54], (PANT, PANTD), PANTL); s.path('M356 784Q387 779 388 812L402 800 396 762 356 768Z', PANTD)
    s.path(sm([(200, 740), (290, 730), (306, 770), (296, 804), (240, 808), (206, 800)]), PANTD)
    torso(s); head(s); collar(s)
    s.g('translate(417 563.5) scale(.1)', lambda: hand(s))
    a = arm(); n = len(a.P)
    form(s, a.d(), '#ffc45e', (a.band(.2, 1.3, 0, None, 1), '#e58a45'), (a.band(-.82, -1.2, 1, None, 1), '#fff0b8'), lambda: [s.line(a.seam(i, h), SEAM, 4) for i, h in ((1, 14), (n-3, 12))])
    c = Limb([(430, 667), (446, 655)], [41, 39]); form(s, c.d(), '#ff9a4d', (c.band(.2, 1.3), '#d9653f'))
def farhand(s):
    """The far (left) hand lying on the far knee, thumb side to us, the fingers bent over the kneecap."""
    a, b, c, e = '#c06a5c', '#8c3a55', '#a4505a', '#dd9276'
    def f():
        s.path(poly((800, 1640), (850, 1640), (915, 1720), (900, 1800), (840, 1800)), '#3a47b8')
        for J, x in (([(629, 1289, 46), (742, 1359, 41), (740, 1435, 37), (712, 1494, 32)], b), ([(687, 1353, 51), (846, 1455, 47), (850, 1540, 42), (850, 1580, 36)], c), ([(724, 1430, 54), (904, 1546, 50), (912, 1650, 45), (918, 1720, 34)], a)):
            g = Digit(J); form(s, g.d(), x, (g.strip(-.3 if x == a else .1, 1.5), b))
        form(s, rp([(230, 1310), (560, 1235, 70), (668, 1252, 60), (786, 1470, 30), (930, 1590, 44), (956, 1728, 40), (930, 1846, 26), (876, 1836, 26), (868, 1725, 30), (846, 1664, 30), (700, 1580, 20), (560, 1620), (230, 1580)]), a,
             (rp([(200, 1500), (520, 1530, 40), (740, 1540, 30), (882, 1636, 36), (908, 1728, 30), (890, 1870), (800, 1870), (780, 1680), (560, 1660), (200, 1660)]), b),
             (rp([(800, 1470), (924, 1597, 40), (947, 1728, 40), (920, 1850), (990, 1850), (990, 1500)]), e))
        t = Digit([(230, 1470, 74), (584, 1596, 60), (700, 1692, 54), (756, 1786, 46)]); form(s, t.d(), a, (t.strip(.1, 1.5), b))
    s.g('translate(404 546) scale(.1)', f)

def nowifi():
    s = S(12); land(s)
    for x, y, h, k in ((1572, 812, 330, 1), (1470, 806, 210, 2), (92, 812, 380, 3), (12, 826, 300, 4), (176, 806, 240, 5)): pine(s, x, y, h, k)
    tent(s); log(s); camper(s)
    s.path(ci(684, 938, 66, 8), '#40239a'); s.cat(700, 938, .5, tail='curl')
    for i, (x, y, k, c) in enumerate(((52, 966, 1.2, '#4630b0'), (96, 976, .8, '#4630b0'), (596, 986, 1, '#5b34a8'), (1330, 982, 1.2, '#4630b0'), (1492, 936, .9, '#4630b0'), (1558, 962, 1.1, '#4630b0'), (884, 990, .9, '#8f4fb8'), (1016, 984, .8, '#5b34a8'))): tuft(s, x, y, k, c, i)
    stone(s, 1396, 958, 1); stone(s, 1440, 966, .6)
    s.trail([(520, 552), (600, 430), (622, 276), (698, 310)], '#fff', 12, 7); s.glider(772, 332, .78, 46)
    return s
if __name__ == '__main__': open('../public/img/art/nowifi.svg', 'w').write(nowifi().svg())
