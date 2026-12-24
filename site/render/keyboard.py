"""Mac keys leap out of an iPhone's keyboard. The phone lies on a night hill, its keyboard end towards us.
Light: the moon, high, behind and to the left. So tops are lit, faces towards us are in shade, faces to the right darkest."""
from world import *
pi = math.pi

# ---------- geometry
def f1(v): return f'{v:.1f}'.rstrip('0').rstrip('.')
def poly(pts): return 'M' + 'L'.join(f'{f1(x)} {f1(y)}' for x, y in pts) + 'Z'
def corners(x0, y0, x1, y1, r):
    """A rounded rectangle as four corner curves (each start, two handles, end). r: one radius, or (far right, far left, near left, near right)."""
    r = r if isinstance(r, tuple) else (r,)*4; K = .5523; out = []
    for cx, cy, sx, sy, q, turn in ((x1, y1, -1, -1, r[0], 0), (x0, y1, 1, -1, r[1], 1), (x0, y0, 1, 1, r[2], 0), (x1, y0, -1, 1, r[3], 1)):
        a, b, c, d = (cx, cy+sy*q), (cx, cy+sy*q*(1-K)), (cx+sx*q*(1-K), cy), (cx+sx*q, cy); out.append((d, c, b, a) if turn else (a, b, c, d))
    return out
def curved(cs): return 'M' + 'L'.join(f'{f1(a[0])} {f1(a[1])}C' + ' '.join(f'{f1(x)} {f1(y)}' for x, y in (b, c, d)) for a, b, c, d in cs) + 'Z'
def rpts(x0, y0, x1, y1, r, n=20):
    """The same outline as points, for hulls."""
    out = []
    for a, b, c, d in corners(x0, y0, x1, y1, r):
        for i in range(n + 1): v = i/n; q = 1-v; out.append(tuple(q**3*a[j]+3*q*q*v*b[j]+3*q*v*v*c[j]+v**3*d[j] for j in (0, 1)))
    return out
def far(o, a, k): return o[0]+(a[0]-o[0])*k, o[1]+(a[1]-o[1])*k
def mix(a, b, t): return '#' + ''.join(f'{round(int(a[i:i+2], 16)*(1-t) + int(b[i:i+2], 16)*t):02x}' for i in (1, 3, 5))
def hull(p):
    p = sorted(set((round(x, 2), round(y, 2)) for x, y in p)); half = []
    for q in (p, p[::-1]):
        h = []
        for a in q:
            while len(h) > 1 and (h[-1][0]-h[-2][0])*(a[1]-h[-2][1]) - (h[-1][1]-h[-2][1])*(a[0]-h[-2][0]) <= 0: h.pop()
            h.append(a)
        half += h[:-1]
    return half
def smooth(p):
    """A curve through points, as cubic segments (no M)."""
    d = ''
    for i in range(len(p) - 1):
        a, b, c, e = p[max(i-1, 0)], p[i], p[i+1], p[min(i+2, len(p)-1)]
        d += 'C' + ' '.join(f1(v) for v in (b[0]+(c[0]-a[0])/6, b[1]+(c[1]-a[1])/6, c[0]-(e[0]-b[0])/6, c[1]-(e[1]-b[1])/6, *c))
    return d

# ---------- the phone's plane: u across (-.5 to .5), v up the phone from its near edge, t out of the glass. Unit: phone width.
CX, CY, F, D, TH, YAW = 790, 868, 690, 3.2, math.radians(25), math.radians(-7)
LEN, THICK, BZ = 2.08, .105, .042
def P(u, v, t=0):
    v -= .9; x = u*math.cos(YAW) - v*math.sin(YAW); y = u*math.sin(YAW) + v*math.cos(YAW) + .9
    k = D / (D + y*math.cos(TH) - t*math.sin(TH)); return CX + F*x*k, CY - F*(y*math.sin(TH) + t*math.cos(TH))*k
def flat(u0, v0, u1, v1, r, t=0): return curved([[P(u, v, t) for u, v in c] for c in corners(u0, v0, u1, v1, r)])

def phone3d(s, tiles):
    out = rpts(-.5, 0, .5, LEN, .165); top = [P(*p) for p in out]; bot = [P(*p, -THICK) for p in out]; whole = poly(hull(top + bot))
    # shadow on the grass: thrown towards us and to the right
    s.path(poly(hull(bot + [P(u + .075, v - .085, -THICK) for u, v in out])), '#2a1262')
    # the edge: front in shade, the left corner turns to the moon, the right corner away from it
    def edge():
        s.path(whole, '#8d98f0'); m = P(0, 1); K = .165*.302
        for sg, c in ((-1, '#b3bdff'), (1, '#5c63cf')): u = sg*(.5 - K); s.path(poly([m, P(u, K), P(u, K, -THICK), P(u, K, -THICK*3), (m[0] + sg*700, 1100), (m[0] + sg*700, 300)]), c)
    s.clip(whole, edge)
    # port and speaker, in the middle of the near edge
    def pill(u0, u1, a, b, c): q = (b - a)/2*THICK; s.path(curved([[P(u, 0, -v) for u, v in k] for k in corners(u0, a*THICK, u1, b*THICK, q)]), c)
    pill(-.062, .062, .34, .66, '#2a2272')
    for sg in (-1, 1):
        for i in range(4): c = sg*(.125 + i*.034); pill(c - .0085, c + .0085, .42, .58, '#2a2272')
    s.path(flat(-.5, 0, .5, LEN, .165), '#e4e9ff'); s.path(flat(-.5+.016, .016, .5-.016, LEN-.016, .15), '#0d0833')
    S0, S1, V0, V1 = -.5+BZ, .5-BZ, BZ, LEN-BZ; w = S1 - S0
    s.path(flat(S0, V0, S1, V1, .127), '#231a6b')
    # the note being typed, above the keyboard
    s.path(flat(S0+.05, .93, S1-.05, 1.72, .06), '#32278a')
    for v, a, b in ((1.60, 0, .52), (1.44, 0, .70), (1.28, 0, .62)): s.path(flat(S0+.11, v-.028, S0+.11+b, v+.028, .028), '#8f8be8')
    s.path(flat(S0+.11, 1.12-.028, S0+.11+.30, 1.12+.028, .028), '#fff'); s.path(flat(S0+.445, 1.12-.062, S0+.463, 1.12+.062, .008), C)
    s.path(flat(-.12, 1.86, .12, 1.935, .037), '#000')
    # keyboard tray, then rows measured from the near edge
    s.path(flat(S0, V0, S1, .865, (.004, .004, .127, .127)), '#171050')
    M, G = .022, .015; pitch = (w - 2*M + G)/10; kw = pitch - G; H = .108; rows = (.565, .430, .295, .160)
    x = lambda i: S0 + M + i*pitch
    def cap(u0, u1, v0, h=H, c='#6a63dc', d='#3a329c'): s.path(poly(hull([P(*p, z) for p in rpts(u0, v0, u1, v0+h, .022, 7) for z in (0, -.0085)])), d); s.path(flat(u0, v0, u1, v0+h, .022), c)
    for i in range(10): cap(x(i), x(i)+kw, rows[0])
    for i in range(9): cap(x(i+.5), x(i+.5)+kw, rows[1])
    for i in range(7): cap(x(i+1.5), x(i+1.5)+kw, rows[2])
    side = 1.5*pitch - G - .012; q = ('#4c44b8', '#2b2480')
    cap(x(0), x(0)+side, rows[2], H, *q); cap(S1-M-side, S1-M, rows[2], H, *q)
    cap(x(0), x(2.5)-G, rows[3], H, *q); cap(x(2.5), x(7.5)-G, rows[3])
    def ink(pts, lw=3.2, close=False): s.line('M' + 'L'.join(f'{f1(a)} {f1(b)}' for a, b in (P(*p) for p in pts)) + ('Z' if close else ''), '#fff', lw)
    a, b = x(0)+side/2, rows[2]+H/2; ink([(a+i*.026, b+j*.026) for i, j in ((0, 1.25), (1.25, 0), (.6, 0), (.6, -1.1), (-.6, -1.1), (-.6, 0), (-1.25, 0))], close=True)
    a = S1-M-side/2; ink([(a+i*.026, b+j*.026) for i, j in ((-1.6, 0), (-.7, 1.05), (1.4, 1.05), (1.4, -1.05), (-.7, -1.05))], close=True); ink([(a+.0-.01, b+.012), (a+.022, b-.012)], 2.8); ink([(a-.01, b-.012), (a+.022, b+.012)], 2.8)
    s.path(flat(-.14, .082, .14, .096, .007), '#fff')
    # the sockets the big keys came from; the last two tiles of the bar stay
    bp = (w - 2*M + G)/6; out = []
    for i in range(6):
        u0 = S0 + M + i*bp; u1 = u0 + bp - G; v0, h = .722, .108
        if i > 3: cap(u0, u1, v0, h, *q); continue
        socket(s, u0, v0, u1, v0+h, tiles[i]); out.append((u0, u1, v0, v0+h))
    u0, u1 = x(7.5), S1-M; socket(s, u0, rows[3], u1, rows[3]+H, tiles[4]); out.append((u0, u1, rows[3], rows[3]+H)); return out
def socket(s, u0, v0, u1, v1, c):
    s.path(flat(u0, v0, u1, v1, .022), c); s.path(flat(u0+.008, v0+.008, u1-.008, v1-.016, .016), '#0b0630')

# ---------- one projection for all keycaps: seen from above at the same angle, spun about their own axis only
SQ, UP = math.sin(math.radians(60)), math.cos(math.radians(60))
def keycap(s, x, y, k, spin, cols, glyph):
    """(x, y): middle of the top face. Unit: 100 = half the foot of a key."""
    lit, base, dish, shade, deep = cols; ca, sa = math.cos(math.radians(spin)), math.sin(math.radians(spin)); top, ht = 83, 60
    def pr(a, b, z): X, Y = a*ca - b*sa, a*sa + b*ca; return X, Y*SQ + z*UP*1.1
    foot = rpts(-100, -100, 100, 100, 32); A = [pr(a, b, 0) for a, b in rpts(-top, -top, top, top, 28)]; whole = poly(hull(A + [pr(a, b, ht) for a, b in foot]))
    m = f'matrix({ca:.4f} {sa*SQ:.4f} {-sa:.4f} {ca*SQ:.4f} 0 0)'
    def f():
        def sides():
            s.path(whole, shade)
            for sg, c in ((-1, mix(shade, base, .45)), (1, deep)):
                a, b = pr(sg*(top-9), top-9, 0), pr(sg*91, 91, ht); s.path(poly([(0, 0), a, b, far(a, b, 3), (sg*400, 400), (sg*400, -400), pr(0, -300, 0)]), c)
        s.clip(whole, sides); s.path(curved([[pr(a, b, 0) for a, b in c] for c in corners(-top, -top, top, top, 28)]), lit)
        def face():
            o = rr(-75, -75, 150, 150, 26); s.path(o, base)
            # the dish: its wall next the moon is in shade, the wall across from it catches light
            s.path(o + rr(-64, -63, 150, 150, 30), dish, 1, f'clip-path="url(#dish)" fill-rule="evenodd"')
            glyph()
        s.g(m, face)
    s.g(f'translate({x} {y}) scale({k})', f)
GW = 13
def g_cmd(s): s.line('M-16-16H16V16H-16ZM-16-16H-31A15 15 0 1 1-16-31ZM16-16V-31A15 15 0 1 1 31-16ZM16 16H31A15 15 0 1 1 16 31ZM-16 16V31A15 15 0 1 1-31 16Z', '#fff', GW)
def g_opt(s): s.line('M-42-26H-18L16 26H42M14-26H42', '#fff', GW)
def g_ctl(s): s.line('M-36 16L0-20 36 16', '#fff', GW)
def g_shf(s): s.line('M0-42L42 0H20V34H-20V0H-42Z', '#fff', GW)
def g_ret(s): s.line('M-42 12H20A21 21 0 0 0 20-30H5M-21-9L-42 12-21 33', '#fff', GW)

def taper(p, w, t0=0, t1=1, off=0, n=6, lens=False):
    """A streak along a cubic, a point at t0 and w wide at t1, `off` to the side (as a share of the way up)."""
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = p; A = []; B = []
    for i in range(n + 1):
        v = i/n; t = t0 + (t1-t0)*v; q = 1-t; X = q**3*x0+3*q*q*t*x1+3*q*t*t*x2+t**3*x3; Y = q**3*y0+3*q*q*t*y1+3*q*t*t*y2+t**3*y3
        dx = 3*q*q*(x1-x0)+6*q*t*(x2-x1)+3*t*t*(x3-x2); dy = 3*q*q*(y1-y0)+6*q*t*(y2-y1)+3*t*t*(y3-y2); l = math.hypot(dx, dy); nx, ny = -dy/l, dx/l
        h = w*(v**.8 if not lens else math.sin(pi*v**.75))/2; o = off*(.25+.75*t); A.append((X+nx*(o+h), Y+ny*(o+h))); B.append((X+nx*(o-h), Y+ny*(o-h)))
    return f'M{f1(A[0][0])} {f1(A[0][1])}' + smooth(A) + f'L{f1(B[-1][0])} {f1(B[-1][1])}' + smooth(B[::-1]) + 'Z'
def trail(s, p, k, base, core):
    s.path(taper(p, 112*k), base); s.path(taper(p, 38*k, .16), core)
    for sg, t0 in ((-1, .58 if k != .88 else .4), (1, .42)): s.path(taper(p, 13*k, t0, 1, sg*78*k), base)

#        x    y    size spin  lit        base       dish       shade      deep       trail core, glyph
KEYS = [(262, 380, .84, -17, '#ffb3c4', '#ff5f8a', '#ee4a7c', '#c22f78', '#8f2169', '#ff9ab8', g_cmd),
        (520, 185, 1.04, 11, '#9defff', '#22b4d6', '#169fc6', '#1470b4', '#12508f', '#8fe6ff', g_opt),
        (764, 322, .88, -8, '#c3b8ff', '#7a66ff', '#6a54f2', '#4532bd', '#321f93', '#b9acff', g_ctl),
        (1056, 174, 1.2, 12, '#ffdca0', '#ff9d3c', '#f58a2a', '#cf5a36', '#a03a3c', '#ffd08a', g_shf),
        (1290, 372, .94, 19, '#a4f7cf', '#1fbd8a', '#14a97c', '#0d7d75', '#0b5b62', '#8cf0c4', g_ret)]
TUFTS = [(150, 712, .8, '#7a45bd'), (335, 604, .55, '#7a45bd'), (236, 925, 1.15, '#6c3aae'), (92, 890, .8, '#6c3aae'), (1200, 640, .6, '#7a45bd'), (1556, 880, .85, '#6c3aae'), (1222, 962, .9, '#6c3aae')]
def leap(i, src):
    """The path of key i, from its socket up and out to under the key."""
    x3, y3, k = KEYS[i][:3]; u0, u1, v0, v1 = src[i]; y3 += 45*k; a, b = P(u0 + (u1-u0)*(.36 if i == 4 else .5), (v0+v1)/2)
    return [(a, b), (a + (x3-a)*.1, b - (b-y3)*.55), (x3 - (x3-a)*.34, y3 + (b-y3)*.3), (x3, y3)]
def sky(s):
    """Stars, none touching a key, a trail, the moon, a cloud, the glider or the hill."""
    busy = [(x, y + 25*k, 150*k) for x, y, k, *_ in KEYS] + [(150, 140, 85), (232, 200, 130), (1530, 330, 135), (1430, 145, 90), (1300, 245, 60), (215, 440, 90), (350, 470, 90), (570, 390, 100), (640, 440, 60), (920, 390, 90), (1130, 470, 110)]; put = []
    for _ in range(900):
        if len(put) == 34: break
        x = s.r.uniform(20, W-20); y = s.r.uniform(18, 400 + abs(x-800)*.15)
        if any(math.hypot(x-a, y-b) < q for a, b, q in busy) or any(math.hypot(x-a, y-b) < 52 for a, b in put): continue
        put.append((x, y)); c = s.r.choice(('#fff', '#ffd9a0', '#a8d8ff'))
        if len(put) % 6 == 0: q = s.r.uniform(8, 13); s.path(f'M{x:.0f} {y-q:.1f}Q{x:.0f} {y:.0f} {x+q:.1f} {y:.0f}Q{x:.0f} {y:.0f} {x:.0f} {y+q:.1f}Q{x:.0f} {y:.0f} {x-q:.1f} {y:.0f}Q{x:.0f} {y:.0f} {x:.0f} {y-q:.1f}', c)
        else: s.dot(x, y, s.r.uniform(1.4, 3), c, s.r.uniform(.5, 1))
def keyboard():
    s = S(21); s.defs.append(f'<clipPath id="dish"><path d="{rr(-75, -75, 150, 150, 26)}"/></clipPath>'); s.path(f'M0 0H{W}V{H}H0Z', s.grad([(0, '#150d57'), (.42, '#4a24a6'), (.72, '#c9529f')]))
    s.rings(800, 470, [760, 570, 390], '#ff9ecb', .09)
    s.solid(ci(150, 140, 62), '#fff0cf', '#e9c3b4', (-10, -8)); s.path(ci(132, 122, 11) + ci(168, 152, 8) + ci(130, 162, 6), '#efd3bb')
    cloud(s, 232, 214, .42, '#6a42c4', '#5633ac'); cloud(s, 1545, 345, .52, '#5f3cc0', '#4c2fa8')
    sky(s)
    s.path('M0 690C260 540 460 640 700 610S1200 560 1600 640V1000H0Z', '#8a3aa6')
    s.path('M-40 700C260 500 540 452 800 452S1340 510 1640 700V1000H-40Z', '#5a2c9e')
    s.path('M-40 850C120 780 270 850 380 1000H-40ZM1110 1000C1220 830 1420 790 1640 800V1000Z', '#4a2390')
    for x, y, k, c in TUFTS: s.g(f'translate({x} {y}) scale({k})', lambda: s.path('M-8 0Q-10-14-24-24Q-6-20-3-10Q-5-28 2-42Q6-24 4-10Q10-22 26-27Q12-14 9 0Q0 3-8 0Z', c))
    src = phone3d(s, [k[5] for k in KEYS])
    for i, (_, _, k, _, _, base, _, _, _, core, _) in enumerate(KEYS): trail(s, leap(i, src), k, base, core)
    for x, y, k, spin, *c, core, g in KEYS: keycap(s, x, y, k, spin, c, lambda: g(s))
    s.path(ci(1396, 886, 108, 15), '#331776'); s.cat(1385, 880, .86, True, 'curl')
    s.path(taper([(1222, 226), (1262, 262), (1330, 240), (1398, 170)], 8, n=9, lens=True), '#c9b6f2'); s.glider(1430, 142, .58, -4); return s
if __name__ == '__main__': open('../public/img/art/keyboard.svg', 'w').write(keyboard().svg())
