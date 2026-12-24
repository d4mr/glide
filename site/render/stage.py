"""Present from your phone. Key light: the big slide (warm, right of the speaker, above the audience);
both spotlights hang on the screen's side of what they light, so every shadow falls away from it."""
from world import *

# ---- drawing helpers ---------------------------------------------------------------------------
def n(v): v = round(v, 1); return f'{int(v) if v == int(v) else v}'
def sp(pts, closed=True, t=.17):
    """A smooth outline through the points; a third item 'c' makes that point a corner."""
    if closed and sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) < 0: pts = pts[::-1]   # one winding for all
    P = [(p[0], p[1]) for p in pts]; K = [len(p) > 2 for p in pts]; N = len(P); d = f'M{n(P[0][0])} {n(P[0][1])}'
    def tan(i):
        if K[i] or (not closed and i in (0, N - 1)): return (0, 0)
        a, b = P[(i - 1) % N], P[(i + 1) % N]; return (b[0] - a[0], b[1] - a[1])
    for i in range(N if closed else N - 1):
        j = (i + 1) % N; a, b = P[i], P[j]; L = math.dist(a, b); q = []
        for (tx, ty), (px, py), g in ((tan(i), a, 1), (tan(j), b, -1)):
            m = math.hypot(tx, ty) or 1; f = min(L * .36, m * t * 1.4) * g; q.append((px + tx / m * f, py + ty / m * f))
        d += f'C{n(q[0][0])} {n(q[0][1])} {n(q[1][0])} {n(q[1][1])} {n(b[0])} {n(b[1])}'
    return d + ('Z' if closed else '')
def spine(J, R=30, m=7):
    """Joints -> a dense centre line with rounded bends. A joint is (x, y, width)."""
    out = [J[0]]
    for a, b, c in zip(J, J[1:], J[2:]):
        r1, r2 = min(R, math.dist(a[:2], b[:2]) * .48), min(R, math.dist(b[:2], c[:2]) * .48)
        p = [b[i] + (a[i] - b[i]) * r1 / math.dist(a[:2], b[:2]) for i in range(3)]; q = [b[i] + (c[i] - b[i]) * r2 / math.dist(b[:2], c[:2]) for i in range(3)]
        for k in range(m + 1): u = k / m; out.append([(1-u)**2 * p[i] + 2*u*(1-u) * b[i] + u*u * q[i] for i in range(3)])
    return out + [J[-1]]
def side(L, f, lo=0, hi=1):
    """The line running at f half-widths beside a centre line (+ is to the right of its direction)."""
    r = []
    for i, p in enumerate(L):
        a, b = L[max(0, i - 1)], L[min(len(L) - 1, i + 1)]; m = math.dist(a[:2], b[:2]) or 1; r.append((p[0] - (b[1] - a[1]) / m * p[2] / 2 * f, p[1] + (b[0] - a[0]) / m * p[2] / 2 * f))
    return r
def limb(J, R=30, cap0=False, cap1=True):
    L = spine(J, R, 3); a, b = side(L, -1), side(L, 1)[::-1]; w0, w1 = L[0][2] / 2, L[-1][2] / 2; pt = lambda p: f'{n(p[0])} {n(p[1])}'; q = sp(b, False)
    return sp(a, False) + (f'A{n(w1)} {n(w1)} 0 0 1 ' if cap1 else 'L') + pt(b[0]) + q[q.index('C'):] + (f'A{n(w0)} {n(w0)} 0 0 1 {pt(a[0])}' if cap0 else '') + 'Z'
def band(J, f0, f1, R=30):
    L = spine(J, R, 3); b = sp(side(L, f1)[::-1], False); return sp(side(L, f0), False) + 'L' + b[1:] + 'Z'
def form(s, d, base, *inner, rim=None, r=(0, 0), k=None, dark=None, union=False):
    """One solid form: base, whatever shades it (paths as (d, colour) or functions), then a rim, all clipped to it.
    dark + k: the lit area is the shape itself pushed by k. union: d is several overlapping shapes that make one body."""
    p, c = s.id(), s.id(); s.defs.append(f'<path id="{p}" d="{d}"/><clipPath id="{c}"><use href="#{p}"/></clipPath>'); tr = lambda v: f'transform="translate({n(v[0])} {n(v[1])})"'
    s.add(f'<g clip-path="url(#{c})"><use href="#{p}" fill="{dark or base}"/>'); dark and s.add(f'<use href="#{p}" fill="{base}" {tr(k)}/>')
    for f in inner: f() if callable(f) else s.path(*f)
    if rim and union: m = s.id(); s.defs.append(f'<mask id="{m}" maskUnits="userSpaceOnUse" x="-400" y="-400" width="800" height="800"><use href="#{p}" fill="#fff"/><use href="#{p}" {tr(r)}/></mask>'); s.add(f'<use href="#{p}" fill="{rim}" mask="url(#{m})"/>')
    elif rim: s.path('M-900-900H2500V2500H-900Z' + d, rim, extra='fill-rule="evenodd" ' + tr(r))
    return s.add('</g>')

# ---- the slide -----------------------------------------------------------------------------------
SW, SH = 780, 440
def slide(s, laser=True):
    s.path(f'M0 0H{SW}V{SH}H0Z', s.grad([(0, '#ffcf8a'), (.75, '#ff7a9c')]))
    s.rings(560, 232, [128, 96], '#fff3cf', .22); s.dot(560, 232, 64, '#fff3cf')
    s.path('M0 440V262L176 158 300 262 352 226 470 316 560 268 690 176 780 236V440Z', '#b455c8')
    s.path('M176 158L300 262 262 262 214 330 150 252 128 268 104 200.500Z', '#c974d4'.replace('.5', ''), 0)
    s.path('M176 158L300 262 380 330 250 440H196L236 330 182 262Z', '#9440b8'); s.path('M690 176L780 236V440H640L722 300 684 246Z', '#9440b8')
    s.path('M0 440V352L150 290 330 372 520 318 640 362 780 306V440Z', '#6a2fa8'); s.path('M150 290L330 372 450 440H210L236 372Z', '#5a2496'); s.path('M520 318L640 362 700 440H560L570 372Z', '#5a2496')
    s.trail([(44, 196), (70, 90), (170, 44), (270, 96)], '#fff', 11, 6); s.glider(396, 100, .98, 6)
    if laser: s.dot(138, 238, 15, '#ff4d73', .5); s.dot(138, 238, 7.5, '#ff1f4b')

# ---- hands: 44 units to the centimetre, traced from a posed skeleton -------------------------------------
HK = .098   # units -> picture: a hand is as long as the face, chin to hairline
def rnd(pts, closed=True):
    """Straight bones, rounded corners: each point is (x, y, radius)."""
    d = ''; N = len(pts)
    for i, (x, y, r) in enumerate(pts):
        q = []
        for a, b, _ in (pts[i - 1], pts[(i + 1) % N]): m = math.dist((a, b), (x, y)) or 1; f = min(r, m * .5) / m; q.append((x + (a - x) * f, y + (b - y) * f))
        d += f'{"L" if d else "M"}{n(q[0][0])} {n(q[0][1])}Q{n(x)} {n(y)} {n(q[1][0])} {n(q[1][1])}'
    return d + 'Z'
def finger(J):
    """One closed outline round the joints (x, y, half width): straight along each bone, a corner at each joint, a blunt pad."""
    u = [(lambda m: ((b[0] - a[0]) / m, (b[1] - a[1]) / m))(math.dist(a[:2], b[:2])) for a, b in zip(J, J[1:])]; A, B = [], []
    for i, (x, y, r) in enumerate(J[:-1]):
        p, q = u[max(0, i - 1)], u[i]; h = math.hypot(p[0] + q[0], p[1] + q[1]); ux, uy = (p[0] + q[0]) / h, (p[1] + q[1]) / h; c = r / (ux * q[0] + uy * q[1]); v = r * .9 if i else 2; A.append((x + uy * c, y - ux * c, v)); B.append((x - uy * c, y + ux * c, v))
    (x, y, r), (ux, uy) = J[-1], u[-1]; return rnd(A + [(x + (uy + ux) * r, y + (uy - ux) * r, r), (x + (ux - uy) * r, y + (uy + ux) * r, r)] + B[::-1])
CR = '#c4684f'   # creases and the hollow of the palm, softer than a shadow
def digit(s, J, k, r): form(s, finger(J), SKIN, dark=SKIND, k=k, rim=SKINL, r=r)
def hand_phone(s):
    """His right hand from outside: the phone's back to us, four fingers wrapped across it, the thumb behind it. The wrist is at (200, 750)."""
    form(s, rnd([(80, 640, 10), (170, 580, 60), (286, 452, 50), (326, 404, 20), (352, 350, 40), (380, 262, 30), (460, 250, 30), (470, 420, 40), (420, 520, 40), (200, 760, 10), (80, 760, 10)]), SKIN, (rnd([(60, 720, 10), (330, 470, 60), (396, 380, 30), (420, 240, 10), (500, 240, 10), (500, 800, 10)]), SKIND), rim=SKINL, r=(10, 12))
    w, h = 356, 740; d = rr(-w/2, -h/2, w, h, 62); F = [[(434, 470, 48), (620, 334, 45), (750, 294, 41)], [(505, 536, 47), (680, 436, 45), (752, 418, 41)], [(530, 625, 46), (668, 566, 43), (724, 558, 39)], [(536, 715, 42), (640, 684, 39), (688, 684, 34)]]
    B = rnd([(60, 690, 10), (150, 640, 60), (300, 514, 60), (406, 431, 14), (454, 395.9, 1), (510, 422, 30), (562, 462, 26), (596, 560, 26), (602, 660, 26), (584, 760, 44), (500, 810, 60), (290, 872, 70), (170, 850, 60), (60, 850, 10)])
    def back():
        form(s, d, '#c3cdfb', (f'M{-w/2}-40L{w/2}-250V{h/2}H{-w/2}Z', '#a9b5f3'), rim='#eef1ff', r=(-20, 0))
        s.path(rr(-146, -338, 154, 160, 46), '#7c89e0'); [(s.dot(x, y, 29, INK), s.dot(x + 7, y - 7, 8, '#9fd0ff')) for x, y in ((-104, -296), (-104, -222), (-36, -259))]
        s.clip(d, lambda: s.g('rotate(-14) translate(-552 -418)', lambda: s.path(''.join(finger(J) for J in F) + B, '#7480da')))
    s.g('translate(540 448) rotate(14)', back)
    for J, k in zip(F, ((-9, -27), (-8, -28), (-6, -28), (-4, -25))): digit(s, J, k, (-4, 11))
    form(s, B, SKIN, (rnd([(40, 800, 10), (190, 800, 70), (300, 806, 70), (470, 742, 70), (560, 690, 30), (620, 640, 10), (640, 900, 10), (40, 900, 10)]), SKIND), lambda: s.line('M60 690L150 640 300 514 395 440Q406 431 417 423L458 393', SKINL, 14))
    s.line('M496 482Q516 472 530 486M534 572Q554 564 566 580M546 662Q564 656 574 670', CR, 11)
def hand_open(s):
    """His left hand, palm to us and up, presenting the slide. The wrist is at (250, 650)."""
    for J, k in (([(559, 467, 47), (754, 352, 45), (856, 275, 42), (912, 224, 38)], (-8, -28)), ([(546, 365, 47), (680, 268, 45), (764, 193, 42), (818, 138, 38)], (-10, -27)), ([(580, 622, 42), (726, 566, 39), (786, 522, 36), (820, 476, 32)], (-6, -25)), ([(576, 549, 47), (756, 434, 44), (842, 354, 41), (888, 300, 37)], (-9, -27))): digit(s, J, k, (-5, 11))
    # palm, ball of the thumb and thumb are one outline: tip, end joint, knuckle, ball, wrist, heel, the crease the fingers bend from, web
    P = rnd([(346, 84, 38), (398, 56, 24), (440, 84, 38), (448, 160, 40), (464, 234, 18), (440, 300, 40), (426, 376, 22), (452, 418, 44), (518, 327, 14), (566, 292.4, 1), (590, 344, 20), (612, 388, 20), (650, 476, 24), (664, 552, 20), (670, 618, 34), (590, 674, 50), (450, 726, 80), (300, 764, 60), (110, 770, 10), (110, 590, 10), (186, 548, 50), (206, 470, 60), (270, 392, 60), (322, 334, 24), (348, 280, 40), (364, 228, 22), (350, 160, 40)])
    form(s, P, SKIN, (rnd([(60, 720, 10), (250, 700, 60), (330, 700, 60), (480, 668, 80), (600, 628, 40), (700, 592, 10), (700, 800, 10), (60, 800, 10)]), SKIND),
         (rnd([(388, 40, 10), (378, 160, 30), (396, 232, 20), (374, 300, 40), (346, 352, 24), (286, 424, 60), (236, 506, 40), (196, 552, 20), (130, 594, 10), (60, 560, 10), (300, 40, 10)]), SKIND), ('M440 420Q430 545 326 640Q470 570 440 420Z', CR),
         lambda: s.line('M362 54Q440 50 443 104L449 160 463 234 440 300 427 376 439 397Q452 418 478 382L510 338Q518 327 529 319L570 289.5', SKINL, 14))
    s.line('M594 440Q524 452 478 500M602 532Q546 542 500 582', CR, 11); s.line('M408 238L440 232M396 366L412 372', CR, 9)

# ---- the speaker: 5.8 heads of 100; (0, 0) is the floor under the neck -----------------------------------
JK, JD, JR = '#36c5d8', '#1a7fb8', '#d4fbff'
TR, TD, TL = '#3d3aa6', '#28247c', '#8f8cf2'
HR, HD, HL = '#ffb648', '#dd6f45', '#ffe9b8'
JC = '#125f9e'   # what the near arm casts on the jacket
def shoe(s, x, y, k, L=1, rot=0):
    def f():
        s.path(ci(16, 2, 52, 6), '#2c1266', .6); d = sp([(-21, -38, 'c'), (15, -38, 'c'), (28, -25), (52, -18), (66, -8), (68, 0, 'c'), (-29, 0, 'c'), (-28, -16)])
        form(s, d, '#ff7599', (sp([(-34, -44, 'c'), (-8, -40), (-8, -18), (24, -10), (70, -9, 'c'), (70, 4, 'c'), (-34, 4, 'c')]), '#c23a78'), rim='#ffd0d8', r=(-2, 3)); s.path('M-30-7H69Q73 2 64 2H-26Q-32 2-30-7Z', '#f3efff'); s.path('M-30-7H-4Q-2-2 4 2H-26Q-32 2-30-7Z', '#b9aeea')
        for i in (0, 1): s.line(f'M{25+i*10} {-27+i*5}l-9 8', '#fff', 3)
    s.g(f'translate({x} {y}) rotate({rot}) scale({k*L} {k})', f)
def head(s):
    form(s, sp([(30, -36), (38, -20), (37, -8), (35, 0), (38, 11), (36, 28), (25, 45), (11, 49), (-8, 41), (-24, 24), (-31, 0), (-32, -26), (-10, -48), (15, -48)]), SKIND,
         (sp([(-12, -60, 'c'), (-12, -30), (-8, 0), (-10, 18), (-2, 34), (16, 46), (24, 60, 'c'), (70, 60, 'c'), (70, -60, 'c')]), SKIN), rim=SKINL, r=(-2.2, .8))
    s.path(sp([(23, -2), (30, 10), (32, 15), (27, 19), (19, 17), (22, 9)]), SKIND); s.path(sp([(24, -3), (30.5, 9), (32, 14), (27, 16), (23, 12)]), '#f0a079')
    for x, w in ((7, 4.2), (30.5, 3.2)): s.path(ci(x, -2, w, 5.8), INK); s.dot(x + 1.3, -4.2, 1.3, '#fff')
    s.line('M-1-14Q6-19 14-15', '#a84a3c', 3.6); s.line('M27-16Q31-18 34.5-15', '#a84a3c', 3)
    form(s, sp([(6, 25, 'c'), (17, 28), (30, 24, 'c'), (27, 34), (17, 38), (9, 33)]), '#5c1440', (sp([(4, 22), (17, 25), (32, 21), (30, 28), (17, 32), (7, 29)]), '#fff'))
    form(s, sp([(34, -30, 'c'), (45, -42), (42, -60), (22, -72), (-8, -72), (-36, -60), (-51, -36), (-51, -8), (-45, 14), (-38, 30), (-25, 38, 'c'), (-26, 4), (-20, -8), (-13, 0), (-10, 10, 'c'), (-5, -6), (-2, -22), (12, -26), (24, -34)]), HR,
         (sp([(-60, -60), (-36, -42), (-36, -14), (-18, -8), (-2, -28), (18, -38), (50, -34), (30, -10), (-20, 50), (-70, 50)]), HD), lambda: s.line(sp([(46, -40), (42, -60), (22, -72), (-8, -72), (-30, -64)], False), HL, 7))
    s.line('M34-46Q12-61-16-49', HD, 3)
    form(s, sp([(-24, -8), (-15, -9), (-11, 0), (-14, 12), (-21, 14), (-27, 4)]), '#c96a58', ('M-22-4Q-14-2-19 8Q-24 4-22-4', SKIND))
def speaker(s):
    s.path(sp([(-190, 4), (-120, -8), (20, -6), (112, 0), (100, 12), (-20, 18), (-140, 16)]), '#43177e', .5); s.rings(80, -352, [92, 64], '#9fe4ff', .12)
    # legs: the far one relaxed, the near one carries him
    shoe(s, 74, 2, 1); shoe(s, -26, 11, 1, .88, 3)
    for J, rim in (([(20, -276, 74), (62, -150, 52), (68, -24, 42)], 1), ([(-26, -284, 78), (-25, -150, 54), (-30, -16, 44)], 0)):
        form(s, limb(J, 60, False, False), TR, (band(J, 0, 1.2, 60), TD), ('M-80-300H80V-246Q30-232-6-236T-80-244Z', TD), *([(band(J, -.86, -1.1, 60), TL)] if rim else []))
    s.path('M-4-290H40V-246L11-230 8.5-240Z', TD); s.line('M54-160l20 6M56-38l26-3M-46-32l26 3', TD, 3)
    # far arm, up to the slide
    s.g(f'translate(226 -471) scale({HK}) translate(-250 -650)', lambda: hand_open(s))
    J = [(44, -408, 54), (136, -404, 45), (222, -468, 29)]; form(s, limb(J, 40, True, False), JK, (band(J, .1, 1.2, 40), JD), (band(J, -.84, -1.1, 40), JR), lambda: s.line('M207-486L235-448M126-385Q140-396 142-410M136-376Q148-386 151-399', JC, 3))
    # shirt, neck, jacket
    s.path('M-24-440H46L50-264 4-262Z', '#2a1766')
    form(s, sp([(-17, -500, 'c'), (28, -500, 'c'), (29, -454), (36, -436), (14, -420), (-14, -432), (-17, -456)]), SKIN, ('M-30-510H40V-468Q18-452 4-420H-30Z', SKIND))
    form(s, sp([(32, -446, 'c'), (48, -438), (66, -424), (72, -400), (66, -350), (60, -306), (64, -252, 'c'), (36, -250, 'c'), (36, -330, 'c')]), JK, ('M32-450L36-330 54-392 46-404 56-420 42-442Z', JD), ('M44-388Q58-404 80-404V-300L36-330Z', JD), lambda: s.line('M72-382Q66-350 61-306L65-250', JR, 7))
    s.line('M72-401V-380', JD, 3)
    form(s, sp([(-16, -452, 'c'), (-34, -444.8), (-46, -438.8), (-58, -424), (-70, -396), (-68, -340), (-66, -300), (-70, -250, 'c'), (10, -244, 'c'), (12, -340, 'c')]), JK,
         (sp([(-90, -400), (-60, -390), (-48, -360), (-50, -300), (-48, -240), (-100, -240)]), JD), ('M-90-310L30-312V-280Q-10-268-34-270T-90-276Z', JC), ('M-16-452L12-340-18-394-8-410-28-428Z', JD), lambda: s.line('M-74-259L14-254', JC, 3))
    s.g('translate(11 -508) rotate(-4)', lambda: head(s))
    # near arm and the phone
    s.g(f'translate(39 -318) scale({HK}) translate(-200 -750)', lambda: hand_phone(s))
    A = sp([(-36, -443.8, 'c'), (-50, -437.5), (-66, -426), (-80, -402), (-88, -356), (-92, -312), (-88, -292), (-70, -285), (-20, -293), (35, -305, 'c'), (31, -332, 'c'), (-6, -329), (-42, -333, 'c'), (-37, -362), (-34, -400, 'c')])
    form(s, A, JK, (sp([(-100, -404), (-82, -400), (-73, -350), (-73, -318), (-60, -306), (-20, -309), (40, -317), (40, -270), (-110, -270)]), JD), lambda: s.line('M22-340L28-295', JD, 3)); s.line('M-43-332Q-54-324-62-326M-44-341Q-55-343-63-339', JD, 3); s.line('M-41-336Q-36-366-34-398', JD, 3); s.line('M-37-331Q-6-327 20-329', JR, 3)

# ---- the audience, from behind --------------------------------------------------------------------
RIM = '#ffc9a3'
def person(s, x, y, k, rot, cloth, hair, skin, style, stripes=()):
    """(x, y) is the middle of the head; the head is 130 tall, light comes from the slide."""
    a = math.atan2(300 - y, 965 - x); lx, ly = math.cos(a), math.sin(a)
    def loc(r): q = -math.radians(r); return lx * math.cos(q) - ly * math.sin(q), lx * math.sin(q) + ly * math.cos(q)
    def F(d, c, rt=0, *inner, w=4, sh=15, rim=RIM): u, v = loc(rt); form(s, d, c[0], *inner, dark=c[1], k=(u * sh, v * sh), rim=rim, r=(-u * w, -v * w))
    def f():
        s.g(f'rotate({rot*.5})', lambda: F(sp([(-24, 30, 'c'), (24, 30, 'c'), (27, 70), (50, 100), (0, 120), (-50, 100), (-27, 70)]), skin, rot * .5))
        F(sp([(-32, 74), (0, 82), (32, 74), (66, 90), (98, 112), (112, 155), (120, 300, 'c'), (-120, 300, 'c'), (-112, 155), (-98, 112), (-66, 90)]), cloth, 0, lambda: s.line('M-52 74Q0 106 52 74', cloth[1], 5), *(lambda y=y: s.line(f'M-130 {y+8}Q0 {y+22} 130 {y+8}', cloth[1], 11) for y in stripes), sh=22)
        s.g(f'rotate({rot} 0 60)', lambda: style(F, rot, hair, skin))
    s.g(f'translate({x} {y}) scale({k})', f)
def audience(s):
    ears = lambda F, t, sk: [F(sp([(a*44, -8), (a*56, -12), (a*60, 2), (a*54, 18), (a*46, 20)]), sk, t, w=3, sh=6) for a in (-1, 1)]
    skull = [(0, -65), (34, -56), (50, -26), (50, 8), (42, 36), (26, 56), (0, 60), (-26, 56), (-42, 36), (-50, 8), (-50, -26), (-34, -56)]
    def short(F, t, h, sk):
        ears(F, t, sk); F(sp(skull), sk, t); F(sp([(0, -72), (38, -62), (55, -28), (52, 0), (46, 6), (43, 24), (30, 38), (12, 36), (0, 42), (-12, 36), (-30, 38), (-43, 24), (-46, 6), (-52, 0), (-55, -28), (-38, -62)]), h, t)
        s.line('M2-40Q-15-37-15-22M15-31Q15-15 0-12', h[1], 4)
    def beanie(F, t, h, sk):
        ears(F, t, sk); F(sp(skull), sk, t); F(sp([(-46, 0), (46, 0), (43, 24), (28, 38), (0, 42), (-28, 38), (-43, 24)]), dk, t, rim=None); F(ci(0, -82, 17), h, t)
        F(sp([(0, -76), (36, -66), (54, -34), (54, -4, 'c'), (-54, -4, 'c'), (-54, -34), (-36, -66)]), h, t, lambda: s.line('M-30-14Q-32-46-12-68M0-10V-70M30-14Q32-46 12-68', h[1], 4)); F(sp([(-55, -14), (0, -10), (55, -14), (57, 8), (0, 14), (-57, 8)]), h, t, lambda: s.line('M-36-14V12M-18-12V14M0-10V14M18-12V14M36-14V12', h[1], 4))
    def long(F, t, h, sk):
        F(sp([(4, -74), (44, -58), (60, -20), (62, 24), (72, 70), (66, 112), (74, 150), (40, 142), (22, 160), (-6, 144), (-34, 158), (-48, 138), (-76, 146), (-66, 104), (-72, 62), (-60, 20), (-58, -24), (-38, -62)]), h, t, sh=18)
        s.line('M4-66Q0-40 4-16', h[1], 4); [s.line(p, h[1], 5) for p in ('M-34-20Q-46 30-38 70T-44 122', 'M-6 10Q-14 50-4 84T-10 130', 'M30-10Q44 40 34 76T44 124')]
    def afro(F, t, h, sk):
        q = [(80 * math.cos(i * math.pi / 7), -14 + 77 * math.sin(i * math.pi / 7)) for i in range(14)]; F(f'M{n(q[0][0])} {n(q[0][1])}' + ''.join(f'A22 22 0 0 1 {n(a)} {n(b)}' for a, b in q[1:] + q[:1]) + 'Z', h, t, sh=20)
        for x, y, r in ((-38, -46, 0), (12, -56, 20), (46, -22, 70), (-52, -2, -40), (-6, -14, 10), (30, 22, 60), (-22, 34, -20)): s.g(f'translate({x} {y}) rotate({r})', lambda: s.line('M-9 3Q-6-8 3-6T8 4', h[1], 4))
    def bald(F, t, h, sk):
        ears(F, t, sk); F(sp(skull), sk, t); F(sp([(-49, -24, 'c'), (-40, 2), (-20, 13), (0, 15), (20, 13), (40, 2), (49, -24, 'c'), (52, 6), (43, 26), (28, 42), (0, 46), (-28, 42), (-43, 26), (-52, 6)]), h, t, rim=None)
        s.line('M-16 58Q0 63 16 58', sk[1], 4)
    def bun(F, t, h, sk):
        ears(F, t, sk); F(sp(skull), sk, t); F(sp([(0, -120), (28, -108), (34, -84), (22, -62), (0, -56), (-22, -62), (-34, -84), (-28, -108)]), h, t); F(sp([(0, -70), (36, -60), (52, -26), (49, 2), (38, 18), (28, 40), (0, 46), (-28, 40), (-38, 18), (-49, 2), (-52, -26), (-36, -60)]), h, t)
        for x in (-26, 0, 26): s.line(f'M{x*1.1} 32Q{x*1.5}-20 {x*.35}-58', h[1], 4)
        s.line('M-20-62Q0-54 20-62', '#ff70bd', 7); s.line('M-12-104Q10-108 14-88', h[1], 4)
        for a in (-1, 1): s.dot(a * 52, 24, 5, '#ffc45e')
    def scarf(F, t, h, sk):
        F(sp([(0, -72), (38, -62), (57, -26), (56, 14), (48, 48), (62, 88), (96, 124), (60, 150), (0, 172), (-60, 150), (-96, 124), (-62, 88), (-48, 48), (-56, 14), (-57, -26), (-38, -62)]), h, t, ('M-64 34Q-4 86 64 32V46Q0 108-64 52Z', h[1]), lambda: s.line('M52 66Q30 116-40 150M66 90Q50 130 14 168', h[1], 5), sh=18)
    def braids(F, t, h, sk):
        ears(F, t, sk); F(sp(skull), sk, t)
        for a in (-1, 1):
            for i in range(5): F(ci(a * (56 + i * 3), 30 + i * 21, 14 - i * 1.2, 14), h, t, w=3, sh=6)
            F(sp([(a*62, 132, 'c'), (a*78, 134, 'c'), (a*80, 160), (a*70, 168), (a*60, 158)]), h, t, w=3, sh=6); s.line(f'M{a*63} 130L{a*77} 131', '#ff70bd', 7)
        F(sp([(0, -72), (38, -62), (55, -28), (56, 6), (50, 28), (28, 36), (0, 48), (-28, 36), (-50, 28), (-56, 6), (-55, -28), (-38, -62)]), h, t); s.line('M0-64Q3-10 0 40', skin_line, 3.5)
    def pony(F, t, h, sk):
        ears(F, t, sk); F(sp(skull), sk, t); F(sp([(0, -72), (38, -62), (55, -28), (50, 4), (34, 24), (0, 34), (-34, 24), (-50, 4), (-55, -28), (-38, -62)]), h, t)
        for p in ('M-40-6Q-22-26-8-22', 'M40-8Q24-28 8-22', 'M0-62V-32'): s.line(p, h[1], 4)
        F(sp([(-13, -28), (13, -28), (30, 6), (30, 60), (14, 112), (4, 134, 'c'), (-14, 104), (-28, 56), (-26, 6)]), h, t); s.line('M-13-25Q0-19 13-25', '#ffc45e', 10); s.line('M4 6Q12 50 2 100', h[1], 4)
    skin_line = '#b0644f'
    pk, or_, gr, bl, vi = ('#c7407e', '#7e2267'), ('#d9873f', '#94433f'), ('#1f9c8c', '#0f5a6e'), ('#3f6be0', '#2a399e'), ('#7a4fd6', '#472a94')
    dk, br, bk, rd, gd = ('#3a1c5c', '#210f42'), ('#6d3a34', '#3f1d2c'), ('#29205c', '#150f3c'), ('#a8443c', '#6a2338'), ('#c98a45', '#8a4a3c')
    s1, s2, s3 = ('#a85a55', '#6a2f4c'), ('#6b3a44', '#401f3a'), ('#c4785f', '#7e3c54')
    for a in ((214, 874, .8, 6, or_, gr, s2, beanie, (120, 146, 172)), (520, 872, .84, -5, bl, dk, s1, pony), (884, 876, .82, 6, gr, rd, s3, bun), (1160, 886, .78, -7, pk, gd, s3, braids), (1530, 872, .84, -6, or_, bk, s2, afro)): person(s, *a)
    s.cat(1040, 1000, .6, True, 'curl', rim=RIM)
    for a in ((62, 890, .98, 8, gr, dk, s1, bald), (368, 888, .95, 7, pk, br, s1, long), (704, 892, 1, 5, vi, bk, s1, short), (1346, 890, .96, -8, vi, bl, s1, scarf)): person(s, *a)

# ---- the hall ---------------------------------------------------------------------------------------------
def lamp(s, x, rot, on):
    s.path(rr(x - 5, 20, 10, 24, 2), '#0d0730')
    def f(): s.path('M-20-14H20L27 34H-27Z', '#1f1259'); s.path('M4-14H20L27 34H8Z', '#130a3f'); s.path(rr(-30, 30, 60, 9, 4), '#fff0c4' if on else '#2f1d78')
    s.g(f'translate({x} 50) rotate({rot})', f)
def cone(s, x, y, rot, px, py, rx, ry):
    a = math.radians(rot); q = lambda u, v: (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)); l, r = q(-26, 38), q(26, 38)
    g = s.grad([(0, '#ffe6b0', .42), (.6, '#ffd9a8', .2), (1, '#ffd0b0', .16)])
    s.path(f'M{n(l[0])} {n(l[1])}L{px-rx} {py}A{rx} {ry} 0 0 0 {px+rx} {py}L{n(r[0])} {n(r[1])}Z', g)
def lectern(s, x, y):
    s.path(sp([(x - 60, y - 2), (x + 20, y - 10), (x + 128, y - 2), (x + 110, y + 9), (x, y + 10)]), '#43177e', .5)
    form(s, rr(x - 62, y - 16, 124, 18, 5), '#6b56d8', (f'M{x+4} {y-20}H{x+80}V{y+9}H{x-10}Z', '#4636a8'))
    form(s, f'M{x-52} {y-282}H{x+52}L{x+36} {y-15}H{x-36}Z', '#7d68ea', (f'M{x+22} {y-290}H{x+70}V{y}H{x+12}Z', '#5140bd'), (f'M{x-60} {y-290}H{x+60}V{y-262}L{x-60} {y-272}Z', '#4636a8'), rim='#ffd9c4', r=(4, 0))
    s.glider(x - 12, y - 172, .22, 0); form(s, rr(x - 88, y - 300, 176, 22, 6), '#a394ff', (f'M{x-90} {y-288}H{x+90}V{y-270}H{x-90}Z', '#6b56d8'), rim='#ffe3cf', r=(2, 3))
    s.path(rr(x - 70, y - 301, 146, 4, 2), '#4636a8'); laptop(s, x, y - 306, 116, 0, lambda w, h: s.g(f'scale({w/SW:.4f} {h/SH:.4f})', lambda: slide(s, False)))
def stage():
    s = S(29); s.path('M0 0H1600V680H0Z', s.grad([(0, '#140a45'), (1, '#43208f')]))
    s.rings(965, 330, [610, 470], '#8f9bff', .09)
    for m in (1, -1):   # curtains
        X = (lambda v: v) if m > 0 else (lambda v: 1600 - v)
        s.path(f'M{X(0)} 0H{X(96)}Q{X(66)} 340 {X(84)} 676H{X(0)}Z', '#2a1166'); s.path(f'M{X(30)} 0Q{X(16)} 340 {X(26)} 676H{X(48)}Q{X(36)} 340 {X(52)} 0Z', '#1c0a4d'); s.path(f'M{X(80)} 0Q{X(54)} 340 {X(68)} 676H{X(84)}Q{X(66)} 340 {X(96)} 0Z', '#3d1c86')
    # stage floor and its front
    s.path('M0 674H1600V806H0Z', '#7431b4'); s.path('M0 674H1600V682H0Z', '#5a2496'); s.path('M470 682H1450L1560 806H360Z', '#8a41c4', .75); s.path('M0 806H1600V1000H0Z', '#2c1266'); s.path('M0 802H1600V811H0Z', '#c795ff')
    # the screen hangs from the rig
    for x in (700, 1230): s.path(f'M{x-2} 20h5v70h-5z', '#0d0730')
    s.path('M0 12H1600V26H0Z', '#0d0730'); s.path('M0 12H1600V16H0Z', '#38238a')
    form(s, rr(558, 82, SW + 32, SH + 32, 18), '#e8ecff', (f'M558 {SH+114}L574 {SH+98}H{SW+574}V98L{SW+590} 82V{SH+114}Z', '#a5afee')); s.clip(rr(574, 98, SW, SH, 2), lambda: s.g('translate(574 98)', lambda: slide(s)))
    s.path(ci(236, 758, 210, 32), '#b96fe0', .8); s.path(ci(1484, 720, 98, 15), '#b96fe0', .8)
    cone(s, 462, 50, 17, 236, 758, 210, 32); cone(s, 1444, 50, -4, 1484, 720, 98, 15)
    for x, r, on in ((462, 17, 1), (1444, -4, 1), (250, -10, 0)): lamp(s, x, r, on)
    lectern(s, 1484, 722); s.g('translate(232 750)', lambda: speaker(s)); audience(s); return s
if __name__ == '__main__': open('../public/img/art/stage.svg', 'w').write(stage().svg())
