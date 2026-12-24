"""Run a Mac mini without a mouse or keyboard.
Everything stands in one measured space, in centimetres: X right, Y up from the desk top, Z away from us.
The camera looks straight ahead from HC above the desk (verticals stay vertical, one vanishing point).
Light: the moon in the window, upper left; shadows fall to the right and a little towards us."""
from world import *
import re
VX, VY, F, HC = 930, 40, 2130, 42            # vanishing point, focal length in px, eye height above the desk
ZF, ZB = 150, 206                            # front edge of the desk, wall
LX, LZ = .62, -.22                           # shadow offset on the desk for each cm of height
def pt(X, Y, Z): return VX + F * X / Z, VY + F * (HC - Y) / Z
def sc(Z): return F / Z
def lin(ps): return 'M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in ps) + 'Z'
def P3(*ps): return lin([pt(*p) for p in ps])
def curve(ps, closed=False, t=1 / 6):
    """Smooth path through 2D points."""
    n = len(ps); g = (lambda i: ps[i % n]) if closed else (lambda i: ps[max(0, min(n - 1, i))]); d = f'M{ps[0][0]:.1f} {ps[0][1]:.1f}'
    for i in range(n if closed else n - 1):
        a, b, c, e = g(i - 1), g(i), g(i + 1), g(i + 2); d += f'C{b[0]+(c[0]-a[0])*t:.1f} {b[1]+(c[1]-a[1])*t:.1f} {c[0]-(e[0]-b[0])*t:.1f} {c[1]-(e[1]-b[1])*t:.1f} {c[0]:.1f} {c[1]:.1f}'
    return d + ('Z' if closed else '')
def hull(ps):
    ps = sorted(set((round(x, 1), round(y, 1)) for x, y in ps))
    def half(q):
        h = []
        for p in q:
            while len(h) > 1 and (h[-1][0]-h[-2][0])*(p[1]-h[-2][1]) - (h[-1][1]-h[-2][1])*(p[0]-h[-2][0]) <= 0: h.pop()
            h.append(p)
        return h[:-1]
    return half(ps) + half(ps[::-1])
def rect(X0, X1, Z0, Z1, r, n=14):
    """Rounded rectangle lying flat, as (X, Z) points."""
    o = []
    for cx, cz, a in ((X1-r, Z1-r, 0), (X0+r, Z1-r, 90), (X0+r, Z0+r, 180), (X1-r, Z0+r, 270)):
        for i in range(n + 1): b = math.radians(a + 90 * i / n); o.append((cx + r * math.cos(b), cz + r * math.sin(b)))
    return o
def disc(X, Z, r, n=60): return [(X + r * math.cos(i * math.tau / n), Z + r * math.sin(i * math.tau / n)) for i in range(n)]
def at(plan, Y): return [pt(X, Y, Z) for X, Z in plan]
def cast(s, plan, h, c='#d9694f', y0=0, op=1):
    """The shadow a solid of this plan and height throws on the desk."""
    s.path(lin(hull(at(plan, 0) + [pt(X + LX * h, 0, Z + LZ * h) for X, Z in plan])), c, op)
def box(s, X0, X1, Y0, Y1, Z0, Z1, front, top, side):
    if X0 > 0: s.path(P3((X0 + .06, Y0, Z0), (X0 + .06, Y1, Z0), (X0, Y1, Z1), (X0, Y0, Z1)), side)
    if X1 < 0: s.path(P3((X1, Y0, Z0), (X1, Y1, Z0), (X1, Y1, Z1), (X1, Y0, Z1)), side)
    if Y1 < HC: s.path(P3((X0, Y1, Z0), (X1, Y1, Z0), (X1, Y1, Z1), (X0, Y1, Z1)), top)
    s.path(P3((X0, Y0, Z0), (X1, Y0, Z0), (X1, Y1, Z0), (X0, Y1, Z0)), front)

def window(s):
    x, y, w, h = 58, 66, 290, 276
    s.path(rr(x - 16, y - 16, w + 32, h + 32, 10), '#8a5ae0'); s.path(f'M{x+w+16} {y-6}V{y+h+16}H{x-6}L{x} {y+h}H{x+w}V{y}Z', '#6a3fc4')
    def sky():
        s.path(f'M{x} {y}h{w}v{h}h-{w}z', s.grad([(0, '#141a78'), (.6, '#2b3aa8'), (1, '#5b57c8')]))
        for a, b, r in ((30, 40, 2.2), (118, 26, 1.6), (52, 118, 1.8), (196, 34, 2), (300, 38, 2.4), (24, 178, 2), (112, 108, 1.6), (306, 170, 1.8), (90, 74, 1.5)): s.dot(x + a, y + b, r, '#dfe6ff', .9)
        s.rings(x + 218, y + 62, [84, 62], '#ffe7a8', .12); s.dot(x + 218, y + 62, 40, '#ffe7a8')
        s.clip(ci(x + 218, y + 62, 40), lambda: (s.path(f'M{x+236} {y+18}C{x+252} {y+58} {x+232} {y+92} {x+186} {y+96}V{y+110}H{x+270}V{y+18}Z', '#f5c987'), s.dot(x + 204, y + 52, 6.5, '#f5c987'), s.dot(x + 221, y + 72, 4, '#f5c987')))
        cloud(s, x + 74, y + 214, .42, '#8f8af0', '#6a62d6'); cloud(s, x + 262, y + 252, .5, '#a9a2ff', '#7d74e2')
    s.clip(rr(x, y, w, h, 4), sky)
    s.path(f'M{x} {y}h{w}v9H{x+9}V{y+h}h-9z', '#4a2799')                                # the reveal: in shade above and at the side
    s.path(rr(x + w/2 - 7, y, 14, h, 0), '#8a5ae0'); s.path(f'M{x+w/2+2} {y}h5v{h}h-5z', '#6a3fc4')
    s.path(rr(x, y + h*.42, w, 13, 0), '#8a5ae0'); s.path(f'M{x} {y+h*.42+8}h{w}v5h-{w}z', '#6a3fc4')
    s.path(f'M{x-34} {y+h+34}L{x-22} {y+h+16}H{x+w+22}L{x+w+30} {y+h+34}Z', '#b48cff'); s.path(rr(x - 34, y + h + 34, w + 64, 15, (0, 0, 5, 5)), '#7448d0')
    s.path(f'M{x-20} {y+h+49}H{x+w+30}L{x+w+44} {y+h+66}H{x-4}Z', '#1d1163', .45)

def shelf(s):
    Y = 23.5; X0, X1 = 30, 57; Z0 = ZB - 15
    a = pt(X0 + 2, Y - 1.6, ZB); b = pt(X1 + 3, Y - 1.6, ZB); s.path(f'M{a[0]:.0f} {a[1]:.0f}H{b[0]:.0f}L{b[0]+16:.0f} {b[1]+34:.0f}H{a[0]+22:.0f}Z', '#1d1163', .45)
    box(s, X0, X1, Y - 1.6, Y, Z0, ZB, '#7448d0', '#b48cff', '#9468ea')
    x = X0 + 2.6; s.path(P3((x, Y, Z0 + 1), (x + 15, Y, Z0 + 1), (x + 18, Y, Z0 + 3.5), (x + 18, Y, ZB), (x, Y, ZB)), '#8a5ae0'); books = []
    for w, h, d, *c in ((3.4, 14.5, 11, '#ffc45e', '#ffdc92', '#e0923c'), (4.2, 17, 12, '#ff7a6b', '#ffa394', '#cf4a60'), (2.8, 13, 10.5, '#4fd0d9', '#93e8ec', '#2a94b5'), (3.6, 15.5, 11.5, '#8f7bff', '#b5a7ff', '#5d48cf')): books.append((x, w, h, d, c)); x += w
    for x, w, h, d, c in books[::-1]:                                                    # each hides the side of the next one
        q = Z0 + 1.2; box(s, x, x + w, Y, Y + h, q, q + d, c[0], '#fff1d6', c[1])
        s.path(P3((x + w*.72, Y, q), (x + w, Y, q), (x + w, Y + h, q), (x + w*.72, Y + h, q)), c[2])
        for u, v, e in ((x, x + w*.72, c[1]), (x + w*.72, x + w, c[0])): s.path(P3((u, Y + h*.76, q), (v, Y + h*.76, q), (v, Y + h*.83, q), (u, Y + h*.83, q)), e)
    a, b = pt(52.6, Y, Z0 + 5); s.path(ci(round(a) + 12, round(b), 26, 4), '#8a5ae0'); s.glider(round(a), round(b) - 33, .4, -4)

def monitor(s, X, Z):
    k = sc(Z); W2, Hm, Y0 = 27.4, 33, 9.2
    foot = rect(X - 12, X + 12, Z - 10, Z + 7, 3); cast(s, foot, 1, '#d9694f'); cast(s, rect(X - 5, X + 5, Z + 1.5, Z + 3, .5), 9, '#d9694f')
    s.path(lin(hull(at(foot, 0) + at(foot, .9))), '#7f8bea'); s.path(lin(at(foot, .9)), '#dfe5ff')
    # neck: a flat aluminium blade; the panel's shadow falls on it
    q = Z + 1.5; s.clip(lin(at(foot, .9)), lambda: s.path(P3((X - 5, .9, q), (X + 5, .9, q), (X + 13, .9, q - 2.8), (X + 3, .9, q - 2.8)), '#a4aff5'))
    s.path(P3((X - 5, .9, q), (X + 5, .9, q), (X + 5, 14, q), (X - 5, 14, q)), '#b9c4ff'); s.path(P3((X + 2.6, .9, q), (X + 5, .9, q), (X + 5, 14, q), (X + 2.6, 14, q)), '#8d99ee'); s.path(P3((X - 5, 6.6, q), (X + 5, 5.4, q), (X + 5, 14, q), (X - 5, 14, q)), '#6673d8')
    s.path(P3((X - 5, .9, q), (X - 4.6, .9, q), (X - 4.6, 6.5, q), (X - 5, 6.6, q)), '#f4f6ff')
    x, y = pt(X - W2, Y0 + Hm, Z); w, h = 2 * W2 * k, Hm * k
    s.solid(rr(x, y, w, h, 17), '#dfe5ff', '#7f8bea', (-6, -7), '#ffffff', (2.5, 2.5)); s.path(rr(x + 9, y + 9, w - 20, h - 21, 10), INK)
    a, b = x + 18, y + 18; ww, hh = w - 38, h - 39
    s.clip(rr(a, b, ww, hh, 4), lambda: s.g(f'translate({a:.1f} {b:.1f})', lambda: screen(s, ww, hh)))
def screen(s, w, h):
    desktop(s, w, h); n = 7
    for i in range(n): t = i / n; s.dot(w*(.50 + .27*t), h*(.72 - .13*t - .05*math.sin(t*3.1)), 2.4 + 3*t, '#ffffff', .25 + .7*t)
    pointer(s, round(w * .785), round(h * .575), 1.1)

def mini(s, X, Z, k=1.18):
    a = 6.35 * k; h = 5 * k; r = 2.5 * k; b = .45; p = rect(X - a, X + a, Z - a, Z + a, r); q = rect(X - a + 1.2, X + a - 1.2, Z - a + 1.2, Z + a - 1.2, r)
    cast(s, p, h + b); s.path(lin(hull(at(q, 0) + at(q, b + .2))), '#4a2a7a')
    body = lin(hull(at(p, b) + at(p, h + b))); zf = Z - a
    def shade():
        x1, _ = pt(X + a - r * .8, 0, zf); x0, yt = pt(X - a, h + b, zf); x2, yb = pt(X + a, b, zf); s.path(f'M{x1:.1f} {yt-60:.1f}H{x2+20:.1f}V{yb+6:.1f}H{x0-20:.1f}V{yb-6:.1f}H{x1-12:.1f}Q{x1:.1f} {yb-6:.1f} {x1:.1f} {yb-18:.1f}Z', '#8d99ee')
        xl, _ = pt(X - a + r * .55, 0, zf); s.path(f'M{x0-30:.1f} {yt-60:.1f}H{xl:.1f}V{yb-6:.1f}H{x0-30:.1f}Z', '#e9edff')
    s.clip(body, lambda: (s.path(body, '#c9d2ff'), shade())); s.path(lin(at(p, h + b)), '#ffffff'); i = .35; s.path(lin(at(rect(X-a+i, X+a-i, Z-a+i*1.6, Z+a-i, r-i), h + b)), '#eef1ff')
    z = sc(zf); x0, y = pt(X, b + h * .47, zf)
    for d in (-4.1, -2.1): s.path(rr(x0 + d*k*z - .22*z, y - .52*z, .44*z, 1.04*z, .22*z), '#3b3192')
    s.dot(x0 + 1.5*k*z, y, .2*z, '#ffffff'); s.dot(x0 + 3.0*k*z, y, .3*z, '#3b3192')

def stand_phone(s, X, Z):
    """The phone leans back on a small aluminium stand."""
    k = sc(Z); base = rect(X - 5, X + 5, Z - 3.4, Z + 7, 2.4); cast(s, base, .7); cast(s, rect(X - 4.6, X + 4.6, Z - 1, Z + 3, .5), 17)
    s.path(lin(hull(at(base, 0) + at(base, .8))), '#7f8bea'); s.path(lin(at(base, .8)), '#dfe5ff'); s.path(P3((X + 2, .8, Z - .8), (X + 4.2, .8, Z - 1.4), (X + 5, .8, Z), (X + 5, .8, Z + 4.4), (X + 2, .8, Z + 4.4)), '#a4aff5')
    x, y = pt(X, 1.9, Z); w = 7.15 * 1.25 * k; h = w * 2.08
    phone(s, round(x), round(y - h / 2), round(w), 0, pad(s, [(a, b, c, 1.5 * d, e) for a, b, c, d, e in swipe(.72, .40, .44, -.13, C, 6)], step=8.4)); tx, ty = round(x - w*.455 + w*.91*.72), round(y - h + w*.045 + (h - w*.09)*.40)
    s.rings(tx, ty, [19, 12], C, .28); s.dot(tx, ty, 5.5, '#ffffff')
    a, b = pt(X - 3, 2.9, Z - .8), pt(X + 3, .8, Z - .8); s.solid(rr(a[0], a[1], b[0]-a[0], b[1]-a[1], (6, 6, 2, 2)), '#c3cdff', '#7f8bea', (-7, 0), '#fff', (0, 2.5))

# the drawer ------------------------------------------------------------
DX0, DX1, DT, DB, OUT, DF = -1, 35, -4.2, -11.8, 25, -8.4      # sides, top and bottom of its front, how far it is out, its floor
def desk_top(s):
    y = pt(0, 0, ZB)[1]; f = pt(0, 0, ZF)[1]; s.path(f'M0 {y:.1f}H1600V{f+2:.1f}H0Z', '#ffa06b')
    s.path(lin(at([(-5 + 40*math.cos(i*math.pi/48), 206 - 42*math.sin(i*math.pi/48)) for i in range(49)], 0)), '#ffb47c'); s.path(f'M0 {y:.1f}H1600V{y+5:.1f}H0Z', '#d9694f')
def desk_front(s):
    f = pt(0, 0, ZF)[1]; b = pt(0, -2.6, ZF)[1]; Z = ZF + 1.2; k = sc(Z)
    x = lambda X: pt(X, 0, Z)[0]; y = lambda Y: pt(0, Y, Z)[1]
    s.path(f'M0 {f:.1f}H1600V1000H0Z', '#a93a72')
    # knee hole
    a, m, c = x(-32), pt(-32, 0, ZB)[0], x(-6); s.path(f'M{a:.1f} {b:.1f}H{c:.1f}V1000H{a:.1f}Z', '#1f0d4a'); s.path(f'M{a:.1f} {b:.1f}H{m:.1f}V1000H{a:.1f}Z', '#4b1c66'); s.path(f'M{a:.1f} {b:.1f}h12V1000h-12Z', '#7a2f78')
    for X0, X1 in ((-66, -35), (DX0 - 1, DX1 + 1), (DX1 + 4, 62)):
        for Y0, Y1 in ((-12, -4.3), (-23.4, -13), (-36, -24.4)):
            if Y0 > -13 and X0 == DX0 - 1: continue
            p, q, u, v = x(X0), x(X1), y(Y1), y(Y0); s.path(rr(p - 3, u - 3, q - p + 6, v - u + 6, 8), '#7d2763'); s.solid(rr(p, u, q - p, v - u, 6), '#c74c7e', '#a93a72', (0, -5), '#ee7f94', (0, 2.5))
            m = (p + q) / 2 if X0 != DX1 + 4 else p + 210; handle(s, m, (u + v) / 2 - 4, 78)
    s.path(f'M0 {b-1:.1f}H1600V{b+13:.1f}H0Z', '#5c1c58', .55); s.path(f'M0 {f:.1f}H1600V{b:.1f}H0Z', '#e8677c'); s.path(f'M0 {f-1:.1f}H1600V{f+4:.1f}H0Z', '#ffd9b0')
def handle(s, x, y, w):
    s.path(rr(x - w/2 + 5, y + 5, w, 13, 6.5), '#6e2058', .6); s.solid(rr(x - w/2, y, w, 13, 6.5), '#ffc45e', '#e08c3a', (0, -5), '#fff0c4', (0, 2.5))
def drawer(s):
    Z0, Z1, t = ZF - OUT, ZF + 1.2, 1.1; I0, I1 = DX0 + .9, DX1 - .9; T = DT - .5; k = sc(Z0)
    YB = HC - (pt(0, -2.6, ZF)[1] - VY) * Z1 / F - .01
    # what the open drawer throws on the front below it
    a, b, c = pt(DX0, 0, Z1)[0], pt(DX1, 0, Z1)[0], pt(DX1 + 5.5, 0, Z1)[0]; y0, y1 = pt(0, YB, Z1)[1], 1000; s.path(f'M{a:.0f} {y0:.0f}H{b:.0f}L{c:.0f} {y0+92:.0f}V{y1:.0f}H{a+60:.0f}L{a:.0f} {y1-70:.0f}Z', '#5c1c58', .75)
    # the opening, then floor and sides
    s.path(P3((DX0 + .6, YB, Z1), (DX1 - .6, YB, Z1), (DX1 - .6, DB, Z1), (DX0 + .6, DB, Z1)), '#1f0d3e')
    s.path(P3((I0 + t, DF, Z0), (I1 - t, DF, Z0), (I1 - t, DF, Z1 + 12), (I0 + t, DF, Z1 + 12)), '#3a1450'); s.path(P3((I0 + t, DF, Z0), (I1 - t, DF, Z0), (I1 - t, DF, Z1), (I0 + t, DF, Z1)), '#7a2f78')
    s.path(P3((I0 + t, DF, Z0), (I0 + 4.5, DF, Z0), (I0 + 4.5, DF, Z1 - 4), (I1 - t, DF, Z1 - 4), (I1 - t, DF, Z1), (I0 + t, DF, Z1)), '#541d62')
    s.path(P3((I1 - t, DF, Z0), (I1 - t, T, Z0), (I1 - t, T, Z1), (I1 - t, DF, Z1)), '#a84480'); s.path(P3((I0 + t, DF, Z0), (I0 + t, T, Z0), (I0 + t, T, Z1), (I0 + t, DF, Z1)), '#451858')
    if I0 > 0: s.path(P3((I0, DF, Z0), (I0, T, Z0), (I0, T, Z1), (I0, DF, Z1)), '#93326c')
    s.path(P3((I0, T, Z0), (I0 + t, T, Z0), (I0 + t, T, Z1), (I0, T, Z1)), '#f08a90'); s.path(P3((I1 - t, T, Z0), (I1, T, Z0), (I1, T, Z1), (I1 - t, T, Z1)), '#f08a90')
    keyboard(s, 2.6, 137.6); mouse3(s, 21, DF + 1.6, 141)
    # the front of the drawer
    p, q, u, v = *[pt(X, 0, Z0)[0] for X in (DX0, DX1)], pt(0, DT, Z0)[1], pt(0, DB, Z0)[1]
    s.path(P3((DX0, DT, Z0), (DX1, DT, Z0), (DX1, DT, Z0 + 1.6), (DX0, DT, Z0 + 1.6)), '#ffc09a')
    s.solid(rr(p, u, q - p, v - u, (3, 3, 9, 9)), '#dc5a80', '#a93a72', (-7, -8)); s.path(f'M{p:.1f} {u-.5:.1f}H{q:.1f}v4H{p:.1f}Z', '#ffd9b0')
    handle(s, (p + q) / 2, (u + v) / 2 - 6, 110); cable(s)
def keyboard(s, X, Z, w=27.5, d=11.4):
    Y = DF; h = 1.3; s.path(P3((X + .6, Y, Z - .8), (X + w + 1.6, Y, Z - .8), (X + w + 1.6, Y, Z + d), (X, Y, Z + d)), '#541d62')
    p = rect(X, X + w, Z, Z + d, 1, 10); s.path(lin(hull(at(p, Y) + at(p, Y + h))), '#4636a8'); s.path(lin(at(p, Y + h)), '#7a6be0')
    n, m = 13, 5; cw, cd = (w - 1.2) / n, (d - 1.2) / m
    for j in range(m):
        for i in range(n):
            if j == 0 and 3 < i < 9: continue
            c = cw * (6 if j == 0 and i == 3 else 1); a, b = X + .6 + i*cw + .16, Z + .6 + j*cd + .2; s.path(P3((a, Y+h+.25, b), (a+c-.32, Y+h+.25, b), (a+c-.32, Y+h+.25, b+cd-.4), (a, Y+h+.25, b+cd-.4)), '#b3a8ff')
def mouse3(s, X, Y, Z, k=1.32, yaw=(-.77, -.64)):
    """A two-button mouse as a real surface: plan outline, a hump at the palm, low at the nose."""
    A, B = 5.6 * k, 3.15 * k; ux, uz = yaw; vx, vz = -uz, ux                               # u: to the nose, v: across
    sg = lambda a, n: math.copysign(abs(a) ** n, a)
    def surf(r, t):
        c, q = sg(math.cos(t), .78), sg(math.sin(t), .78); u = A * r * c; v = B * r * q * (1 - .07 * r * c); e = u / A
        top = (3.55 - .55 * (e + .25) ** 2 * (1 if e < -.25 else 2.0)) * k; side = 1.05 * k
        return u, v, side + (top - side) * max(0, 1 - r ** 3.0) ** .62
    def w(u, v, h): return X + ux*u + vx*v, Y + h, Z + uz*u + vz*v
    def sp(r, t): return pt(*w(*surf(r, t)))
    N = 96; T = [i * math.tau / N for i in range(N)]; rs = [1 - (1 - i / 30) ** 2.4 for i in range(31)]
    foot = [w(*surf(1, t)[:2], 0) for t in T]; ft = [pt(*p) for p in foot]
    s.path(lin(hull([(a + 3, b + 3) for a, b in ft] + [(a + 34, b + 5) for a, b in ft])), '#3d2f98')
    up = lin(hull([sp(r, t) for r in rs for t in T] + [pt(*w(*surf(1, t)[:2], .62 * k)) for t in T]))
    H = hull([sp(r, t) for r in rs for t in T] + ft); sil = lin(H)
    # light: terminator where the surface turns away from it
    L = (-.60, .70, -.40); n = math.hypot(*L); L = [a / n for a in L]
    def lit(r, t):
        e = 1e-3; f = lambda r, t: w(*surf(r, t)); a, b, c = f(r, t), f(min(r + e, .9995), t), f(r, t + e); p = [b[i]-a[i] for i in range(3)]; q = [c[i]-a[i] for i in range(3)]
        m = [p[1]*q[2]-p[2]*q[1], p[2]*q[0]-p[0]*q[2], p[0]*q[1]-p[1]*q[0]]; m = m if m[1] > 0 else [-z for z in m]; return sum(x*y for x, y in zip(m, L)) / (math.hypot(*m) or 1)
    edge = []
    for t in T:
        r = .3
        while r < .985 and lit(r, t) > .47: r += .015
        edge.append((r, t))
    R = [e[0] for e in edge]; edge = [(sum(R[(i + j) % N] for j in range(-8, 9)) / 17, T[i]) for i in range(0, N, 6)]
    s.clip(sil, lambda: (s.path(sil, '#5f6cd6'), s.path(up, '#98a4f2'), s.clip(up, lambda: s.path(curve([sp(r, t) for r, t in edge], True), '#eef1ff'))))
    
    # shell seams, wheel
    def hh(u, v): e = u / A; r = (abs(e) ** 2.56 + abs(v / (B * (1 - .07 * e))) ** 2.56) ** (1 / 2.56); top = (3.55 - .55 * (e + .25) ** 2 * (1 if e < -.25 else 2.0)) * k; side = 1.05 * k; return side + (top - side) * max(0, 1 - r ** 3) ** .62
    on = lambda u, v, up=0: pt(*w(u * A, v * B, hh(u * A, v * B) + up))
    def seen(u, v):
        u *= A; v *= B; e = .01; hu, hv = (hh(u + e, v) - hh(u - e, v)) / 2 / e, (hh(u, v + e) - hh(u, v - e)) / 2 / e; p = w(u, v, hh(u, v)); n = (-ux * hu - vx * hv, 1, -uz * hu - vz * hv); return n[0] * -p[0] + n[1] * (HC - p[1]) - n[2] * p[2] > 0
    seam = [on(.10 - .10 * (i / 20) ** 2, i / 20 * .97) for i in range(-12, 21) if seen(.10 - .10 * (i / 20) ** 2, i / 20 * .97)][::3] + [pt(*w(-.01 * A, .985 * B, .66 * k))]
    s.clip(sil, lambda: (s.line(curve([on(.97 - i * .106, 0) for i in range(9)]), '#5d69d4', 3), s.line(curve(seam), '#5d69d4', 3)))
    c = lambda a, b, up: curve([on(.58 + a * math.cos(i * math.tau / 20), b * math.sin(i * math.tau / 20), up) for i in range(20)], True)
    s.path(c(.19, .16, 0), '#3b3192'); 
    s.path(c(.15, .115, .1), '#d14a5e'); s.path(c(.14, .1, .36), '#ff8a6b')
CAB = [(14.35, -5.9, 135.6), (12.6, -5.6, 134), (9.6, -3.4, 131), (6.9, -2.3, 127.5), (5.2, -3.4, 124.2), (4.6, -5.4, 123.2), (5.3, -7.4, 123), (5.6, -9, 123)]
def cable(s):
    p = [pt(*q) for q in CAB]; d = curve(p); s.clip(P3((DX0, 0, 125.6), (DX1, 0, 125.6), (DX1, DT, 126.6), (DX0, DT, 126.6)), lambda: s.line(curve([(p[0][0], p[0][1] + 8)] + [(x + 12, y + 17) for x, y in p[1:5]]), '#4a37a8', 8))
    s.clip(P3((DX0, DT, 125), (DX1, DT, 125), (DX1, -25, 125), (DX0, -25, 125)), lambda: s.line(curve([(x + 8, y + 5) for x, y in p[3:]]), '#8a2c66', 8)); s.line(d, '#8d99ee', 9); s.line(curve([(x - 1.2, y - 1.2) for x, y in p]), '#eef1ff', 5.5); a, b = p[0], p[1]; s.line(f'M{a[0]+2:.1f} {a[1]:.1f}L{a[0]*.7+b[0]*.3:.1f} {a[1]*.7+b[1]*.3:.1f}', '#5f6cd6', 11)
    x, y = p[-1]
    s.g(f'translate({x:.0f} {y-2:.0f}) rotate(8)', lambda: (s.path(rr(-4, 8, 24, 32, 6), '#8a2c66'), s.path(rr(1, 36, 15, 24, 2), '#8a2c66'), s.solid(rr(-11, 0, 22, 34, 6), '#dfe5ff', '#8d99ee', (-7, 0)), s.solid(rr(-8, 34, 16, 20, 1.5), '#aab4f4', '#6b78dc', (-5, 0)), s.path('M-5 40h4v5h-4zM2 40h4v5h-4z', '#3b3192')))

def desk():
    s = S(27); night(s, '#1a1160', '#40209c', '#6a2a9c'); s.rings(800, 250, [700, 560, 430], '#6fb4ff', .09)
    s.rings(460, 425, [190, 140], '#9fe4ff', .1); window(s); shelf(s); desk_top(s)
    x, y = pt(48.5, 0, 188); cast(s, disc(48.5, 188, 3.4), 8); plant(s, round(x), round(y) + 6, .86, ('#36c5d8', '#1a6fae'))
    hd = [pt(*q) for q in ((23, 0, 178), (17, 0, 179), (12.5, 0, 184), (8, 0, 191), (1, 0, 196))]; s.line(curve([(x + 1, y + 3) for x, y in hd]), '#e0835a', 5); s.line(curve(hd), '#5b3aa0', 4.5)
    monitor(s, -5, 192); mini(s, 28, 170); stand_phone(s, -36, 163)
    x, y = pt(-57, 0, 172); cast(s, disc(-57, 172, 3.6), 9.5); mug(s, round(x), round(y) + 6, 1.36)
    desk_front(s); drawer(s)
    s.o = [short(x) for x in s.o]; s.defs = [short(x) for x in s.defs]; return s
def short(x): return re.sub(r'\d+\.\d{2,}', lambda m: f'{float(m[0]):.{1 if float(m[0]) > 3 else 2}f}', x)
if __name__ == '__main__':
    v = desk().svg(); open('../public/img/art/desk.svg', 'w').write(v); print(len(v))
