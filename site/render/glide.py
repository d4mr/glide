"""What is Glide?  One paper glider over a sea of clouds at dawn.
Light: the sun, low on the right at SUN. Everything lit is lit on the side that faces it."""
from world import *
from math import sin, cos, acos, radians, sqrt, hypot
SUN = (1236, 696)

# ---------------------------------------------------------------- the glider: a sheet folded in 3D, then projected
def dart(al=17, be=25, op=9, di=11, crease=.56, lift=9):
    """A real dart. Every fold is a ray from the nose and the tail edge is the straight edge of the sheet, so it unfolds flat.
    al: keel depth, be: wing width, op: half the opening of the centre fold, di: how far the wings rise. The wing has one more
    crease at `crease` of its width; beyond it the paper lifts by `lift`. All angles in degrees, all lengths in keel lengths."""
    a, b, o, d, l = map(radians, (al, be, op, di, lift))
    def tail(v, ang): return tuple(c / cos(ang) for c in v)                       # where the ray meets the tail edge of the sheet
    root = (-cos(o), sin(o), 0); out = (sin(o), cos(o), 0); up = (0, 0, 1)
    side = tuple(out[i] * cos(d) + up[i] * sin(d) for i in range(3)); q = b * crease
    mid = tuple(root[i] * cos(q) + side[i] * sin(q) for i in range(3))            # the wing's own crease
    along = tuple(-root[i] * sin(q) + side[i] * cos(q) for i in range(3)); n = cross(mid, along); n = n if n[2] > 0 else tuple(-c for c in n)
    s2 = tuple(along[i] * cos(l) + n[i] * sin(l) for i in range(3)); tip = tuple(mid[i] * cos(b - q) + s2[i] * sin(b - q) for i in range(3))
    t = acos(cos(a) / cos(o)); m = lambda v: (v[0], -v[1], v[2])
    P = dict(N=(0, 0, 0), K=(-cos(t), 0, -sin(t)), R=tail(root, a), M=tail(mid, a + q), T=tail(tip, a + b))
    P.update(r=m(P['R']), m=m(P['M']), t=m(P['T'])); return P
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def unit(v): l = sqrt(sum(c * c for c in v)); return tuple(c / l for c in v)
def turn(p, yaw, pitch, roll):
    """Camera looks along +y; x is right, z is up."""
    x, y, z = p; x += .55; c, w = cos(radians(roll)), sin(radians(roll)); y, z = y*c - z*w, y*w + z*c
    c, w = cos(radians(pitch)), sin(radians(pitch)); x, z = x*c - z*w, x*w + z*c
    c, w = cos(radians(yaw)), sin(radians(yaw)); return x*c - y*w, x*w + y*c, z
def glider3d(s, x, y, k, cam=(40, 28, 19)):
    P = {a: turn(p, *cam) for a, p in dart().items()}; D = 4.2
    q = {a: (x + k * u * D / (D + v), y - k * w * D / (D + v)) for a, (u, v, w) in P.items()}
    def tri(names, c): s.path('M' + 'L'.join(f'{q[a][0]:.1f} {q[a][1]:.1f}' for a in names) + 'Z', c, extra=f'stroke="{c}" stroke-width=".8" stroke-linejoin="round"')
    def on(a, b, t): return tuple(q[a][i] + (q[b][i] - q[a][i]) * t for i in (0, 1))
    tri('NRK', '#5b82ff')                                                         # the far half of the centre fold, inside
    q['s'] = on('K', 'R', .3); tri('NsK', '#456bf4')                              # the near half keeps the sun off the bottom of the fold
    tri('NrK', '#2b43dc')                                                         # near half of the keel, from outside: turned from the sky
    tri('NRM', '#dfe8ff'); tri('NMT', '#ffffff')                                  # far wing
    tri('Nrm', '#a9c2ff'); tri('Nmt', '#c8d8ff')                                  # near wing
    e, a, b = on('t', 'm', .06), q['N'], q['t']                                   # the lit edge: the near wing's leading edge looks at the sun
    s.path(f'M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f} {e[0]:.1f} {e[1]:.1f}Z', '#ffdca6', extra='stroke="#ffdca6" stroke-width="1" stroke-linejoin="round"')
    return q

# ---------------------------------------------------------------- clouds
def away(x, y, sky=.35):
    """From the sun to (x, y), with a little of the sky's own light from above."""
    dx, dy = x - SUN[0], y - SUN[1]; l = hypot(dx, dy) or 1; dx, dy = dx / l, dy / l + sky; l = hypot(dx, dy); return dx / l, dy / l
def num(v): return f'{v:.1f}'.rstrip('0').rstrip('.')
def mass(cs):
    """One body of cloud: the union of the puffs, and everything under the line that joins their middles. Neighbours must overlap."""
    for i, ((x, y, r), (X, Y, R)) in enumerate(zip(cs, cs[1:])):
        if hypot(X - x, Y - y) > r + R - 3: print(f'puffs {i} and {i+1} do not meet: x {x:.0f} and {X:.0f}, short by {hypot(X - x, Y - y) - r - R + 3:.0f}')
    d = f'M{num(cs[0][0])} {H+40}' + ''.join(f'L{num(x)} {num(y)}' for x, y, r in cs) + f'V{H+40}Z'
    return d + ''.join(f'M{num(x-r)} {num(y)}a{num(r)} {num(r)} 0 1 1 {num(2*r)} 0a{num(r)} {num(r)} 0 1 1 {num(-2*r)} 0Z' for x, y, r in cs)
def inset(cs, t):
    """The same puffs in their own shade: each shrinks by t(r) towards the side turned from the sun, so what is left is a crescent."""
    o = []
    for x, y, r in cs: k = t(r); dx, dy = away(x, y); o.append((x + dx * k, y + dy * k, r - k))
    return o
def bank(s, tops, rim, lit, body, f=.15, w=1.3):
    """A plane of cloud from (x, top, radius) of its puffs, left to right. The wide swells get a thinner crescent."""
    shade = lambda r: min(r * f, 13) if r < 78 else max(7, 13 - (r - 78) * .2); cs = [(x, y + r, r) for x, y, r in tops]
    def meet(a, b): (x, y, r), (X, Y, R) = inset([a, b], shade); return hypot(X - x, Y - y) < r + R - .3 * min(r, R)
    for _ in range(60):                                                           # a swell too short to tuck under its neighbour grows wider, its top stays
        for i in range(len(cs) - 1):
            if not meet(cs[i], cs[i+1]): j = max(i, i + 1, key=lambda k: cs[k][2]); x, y, r = cs[j]; cs[j] = (x, y + r * .04, r * 1.04)
    s.path(mass(cs), rim); s.path(mass(inset(cs, lambda r: w)), lit); s.path(mass(inset(cs, shade)), body)
def haze(s, y0, y1, c, op): s.path(f'M-9 {y0}H{W+9}V{H}H-9Z', s.grad([(0, c, 0), (round((y1 - y0) / (H - y0), 3), c, op), (1, c, op)]))
def spline(segs, step):
    """Points along a chain of cubic curves, `step` apart along its length."""
    pts = []
    for p in segs:
        for i in range(200): u = i / 200; q = 1 - u; pts.append(tuple(q**3*p[0][j] + 3*q*q*u*p[1][j] + 3*q*u*u*p[2][j] + u**3*p[3][j] for j in (0, 1)))
    pts.append(segs[-1][3]); o = [pts[-1]]; run = 0
    for a, b in zip(pts[::-1], pts[-2::-1]):
        run += hypot(a[0] - b[0], a[1] - b[1])
        if run >= step: o.append(b); run -= step
    return o                                                                      # from the glider backwards
def stars(s, n, dots):
    """The last stars: thinning out and fading towards the light, never crowded, never near the glider or its trail."""
    box = (350, 170, 960, 520); kept = []; tries = 0
    while len(kept) < n and tries < 9000:
        tries += 1; x, y = s.r.uniform(20, W - 20), 20 + 500 * s.r.random() ** 1.5
        if box[0] < x < box[2] and box[1] < y < box[3] or any(hypot(x - a, y - b) < 58 for a, b in kept) or any(hypot(x - a, y - b) < 46 for a, b in dots): continue
        kept.append((x, y)); f = 1 - y / 560; c = s.r.choice(('#fff', '#ffe2b8', '#b9dcff'))
        if y < 330 and len(kept) % 9 == 4: q = s.r.uniform(8, 13); s.path(f'M{x:.0f} {y-q:.1f}Q{x:.0f} {y:.0f} {x+q:.1f} {y:.0f}Q{x:.0f} {y:.0f} {x:.0f} {y+q:.1f}Q{x:.0f} {y:.0f} {x-q:.1f} {y:.0f}Q{x:.0f} {y:.0f} {x:.0f} {y-q:.1f}', c, round(.5 + .5 * f, 2))
        else: s.dot(x, y, s.r.uniform(1.3, 3), c, .2 + .75 * f)
def glide():
    s = S(39)
    s.path(f'M-9 0H{W+9}V{H}H-9Z', s.grad([(0, '#120c52'), (.24, '#2a1784'), (.44, '#5a25a0'), (.58, '#a63fa6'), (.67, '#f0718f'), (.74, '#ffb070'), (.8, '#ffd992')]))
    trail = [((40, 770), (110, 690), (300, 730), (376, 604)), ((376, 604), (440, 498), (396, 404), (300, 404)), ((300, 404), (196, 404), (170, 540), (286, 584)), ((286, 584), (398, 626), (520, 530), (600, 452))]
    dots = spline(trail, 27.42)[1:]
    dots = [d for i, d in enumerate(dots) if d[1] < 730 and all(hypot(d[0] - e[0], d[1] - e[1]) > 19 for e in dots[:max(0, i-2)])]   # the older strand passes behind the newer one
    stars(s, 54, dots)
    s.rings(*SUN, [348, 252, 172], '#ffe0a8', .13)
    s.dot(*SUN, 104, '#ffe49c'); s.dot(*SUN, 84, '#fff4cf')
    for i, (x, y) in enumerate(dots):                                         # the trail comes up out of the clouds
        u = i / len(dots); s.dot(x, y, 8.2 - 5.2 * u, '#ffffff', 1 - .45 * u)
    bank(s, [(-10,744,40),(34,728,30),(74,740,24),(104,754,18),(190,762,90),(268,752,20),(296,738,26),(336,716,36),(384,704,42),(430,722,30),(464,740,22),(488,752,16),(570,758,90),(650,752,18),(676,742,22),(712,748,18),(738,758,14),(818,758,560),(910,756,18),(938,744,24),(970,750,18),(1126,764,1400),(1252,770,28),(1288,758,22),(1320,744,26),(1358,728,32),(1400,738,24),(1440,716,36),(1486,694,46),(1534,708,34),(1570,726,26),(1620,722,50)], '#fffae6', '#ffd391', '#ffb58c')
    haze(s, 768, 850, '#ffd9a0', .55)
    bank(s, [(-30,782,70),(34,756,54),(104,736,60),(176,752,46),(226,778,32),(258,800,24),(350,822,110),(446,812,30),(484,796,40),(536,806,32),(572,822,24),(680,832,120),(780,818,34),(826,800,46),(880,812,36),(920,830,26),(1030,838,130),(1140,830,30),(1176,820,34),(1214,832,24),(1290,826,70),(1350,806,46),(1410,790,50),(1466,800,38),(1520,770,58),(1590,742,72)], '#ffe4b8', '#ffa58c', '#ee7f97')
    haze(s, 830, 920, '#ff9f94', .5)
    bank(s, [(-20,806,90),(64,842,60),(124,874,40),(250,896,130),(352,886,40),(402,862,56),(470,852,62),(534,878,44),(578,902,30),(720,914,150),(850,900,46),(910,880,60),(985,870,66),(1052,892,46),(1096,912,30),(1210,916,130),(1318,898,40),(1370,878,54),(1436,872,56),(1500,846,70),(1590,818,96)], '#ffbf9e', '#d9689f', '#a848a4')
    haze(s, 890, 1000, '#c654a4', .45)
    bank(s, [(-30,890,130),(90,872,104),(190,914,72),(256,948,46),(420,972,190),(580,960,60),(650,944,66),(720,966,46),(880,980,200),(1050,968,60),(1120,946,70),(1200,940,76),(1280,956,56),(1350,924,80),(1440,886,100),(1550,862,120),(1650,890,100)], '#f58aa8', '#7a3bb0', '#4a2496')
    bank(s, [(-30,946,90),(52,938,58),(118,958,46),(176,980,40),(300,1012,160),(700,1030,260),(1100,1016,170),(1262,1000,60),(1330,974,56),(1404,952,64),(1480,962,48),(1560,926,90),(1660,940,80)], '#b05bc8', '#4a2aa6', '#2b1570')
    glider3d(s, 790, 304, 465)
    return s
if __name__ == '__main__': open('../public/img/art/glide.svg', 'w').write(glide().svg())
