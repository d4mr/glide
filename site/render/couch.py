"""Control your Mac from the couch: seen from behind the sofa, a film on, the remote in one hand.

Skeleton (head = 228 units, chin to crown)
  head centre 496 588, leaning 5 degrees and turned to the right, to the phone    neck base 501 722    sofa top y 787
  right shoulder 690 770 > elbow 800 830, behind shoulder and sofa > cuff 759 690 > phone 680 576, 76 wide, in front of her, turned to her face
Key light: the film, in front of everybody. Rims face it, everything turned towards us is in its shade.
It is the RIGHT hand, screen towards us: thumb on the right edge, four fingertips round the left one."""
import world
from world import *

def sm(pts, closed=True, t=.5):
    """A smooth line through points. A third element makes a point a corner."""
    n = len(pts); P = [p[:2] for p in pts]; cor = [len(p) > 2 for p in pts]
    def tan(i):
        if cor[i] or (not closed and i in (0, n - 1)): return None
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]; u, v = math.dist(a, b) or 1, math.dist(b, c) or 1
        x, y = (b[0] - a[0]) / u * v + (c[0] - b[0]) / v * u, (b[1] - a[1]) / u * v + (c[1] - b[1]) / v * u; l = math.hypot(x, y) or 1
        return x / l, y / l
    T = [tan(i) for i in range(n)]; d = f'M{P[0][0]:.1f} {P[0][1]:.1f}'
    for i in range(n if closed else n - 1):
        j = (i + 1) % n; a, b = P[i], P[j]; q = math.dist(a, b) * .36
        c = (a[0] + T[i][0] * q, a[1] + T[i][1] * q) if T[i] else (a[0] + (b[0] - a[0]) * .33, a[1] + (b[1] - a[1]) * .33)
        e = (b[0] - T[j][0] * q, b[1] - T[j][1] * q) if T[j] else (b[0] - (b[0] - a[0]) * .33, b[1] - (b[1] - a[1]) * .33)
        d += f'C{c[0]:.1f} {c[1]:.1f} {e[0]:.1f} {e[1]:.1f} {b[0]:.1f} {b[1]:.1f}'
    return d + ('Z' if closed else '')

def form(s, d, base, dark=None, k=(0, 0), rim=None, r=(0, 0), inner=None):
    """Base, shadow and rim. k pushes the lit part towards the light, r pushes the body away from its rim."""
    def body(): s.path(d, dark or base); dark and s.path(d, base, extra=f'transform="translate({k[0]} {k[1]})"'); inner and inner()
    def all_():
        if not rim: return body()
        s.path(d, rim); c = s.id(); s.defs.append(f'<clipPath id="{c}"><path d="{d}" transform="translate({r[0]} {r[1]})"/></clipPath>'); s.add(f'<g clip-path="url(#{c})">'); body(); s.add('</g>')
    return s.clip(d, all_)

def bones(pts, closed=True):
    """An outline of straight runs with rounded corners: x, y, radius. Bones are straight, only joints turn."""
    n = len(pts); d = ''
    for i, (x, y, r) in enumerate(pts):
        a, b = pts[i - 1], pts[(i + 1) % n]; u, v = math.dist(a[:2], (x, y)), math.dist(b[:2], (x, y)); p, q = min(r, u * .5), min(r, v * .5)
        x0, y0, x1, y1 = x + (a[0] - x) * p / u, y + (a[1] - y) * p / u, x + (b[0] - x) * q / v, y + (b[1] - y) * q / v; f = .56
        d += f'{"L" if d else "M"}{x0:.0f} {y0:.0f}' + (f'C{x0+(x-x0)*f:.0f} {y0+(y-y0)*f:.0f} {x1+(x-x1)*f:.0f} {y1+(y-y1)*f:.0f} {x1:.0f} {y1:.0f}' if r else '')
    return d + 'Z'

# ---------------------------------------------------------------- the hand: 50 units to the centimetre, drawn over a posed skeleton
# The phone is turned 27 degrees about its long axis, to her face; hand and phone are seen in that same turned view.
# joints (knuckle, middle, end, tip): index 642 420, 440 322, 333 290, 271 281; middle 578 492, 371 357, 285 349, 285 380; ring 525 577, 344 430,
# 278 438, 293 487; little 483 670, 368 532, 314 533, 303 578; thumb (base, knuckle, end joint, tip) 790 690, 734 539, 684 398, 640 282; wrist 781 825
PHONE, TURN, SIDE = (490.5, 431, 357, -8), .891, 21     # how much the turn narrows it, and the side it shows
def edge(y): return 331 + (y - 431) * .1405              # the phone's left edge
INDEX = bones([(360, 247, 0), (264, 246, 34), (232, 282, 40), (262, 318, 34), (360, 336, 0)])
MIDDLE = bones([(370, 316, 0), (266, 316, 32), (236, 354, 40), (254, 408, 36), (300, 418, 32), (326, 392, 14), (370, 392, 0)])
RING = bones([(380, 398, 0), (264, 402, 34), (232, 442, 40), (262, 510, 36), (306, 520, 30), (334, 482, 16), (380, 480, 0)])
LITTLE = bones([(390, 500, 0), (302, 502, 30), (278, 540, 36), (276, 590, 32), (312, 606, 28), (340, 572, 16), (390, 568, 0)])
HAND = bones([(600, 252, 42), (676, 230, 42), (698, 292, 40), (746, 368, 22), (752, 424, 36), (812, 508, 30), (842, 610, 80), (872, 710, 70), (880, 790, 60), (940, 960, 0), (790, 1010, 0),
              (728, 936, 60), (650, 886, 70), (540, 780, 0), (560, 660, 0), (690, 606, 0), (666, 486, 60), (630, 412, 24), (618, 326, 50)])
def fingers(s):
    for d, fold in ((INDEX, ''), (MIDDLE, 'M330 352Q300 344 276 358Q302 352 330 362Z'), (RING, 'M340 440Q306 430 274 450Q306 440 342 451Z'), (LITTLE, 'M356 540Q326 532 304 546Q328 542 356 551Z')):     # the fold where the tip turns to us
        form(s, d, SKIN, SKIND, (-3, -15), SKINL, (6, 7), lambda: (s.path(f'M{edge(200)-13:.0f} 200L{edge(640)-13:.0f} 640H600V200Z', SKIND), fold and s.path(fold, SKIND)))
def hand(s, front=False):
    def planes():
        if front: s.path('M600 390H676L712 610H600Z', SKIN)
        s.path('M830 180H680Q676 270 722 350Q722 412 790 498L800 540H900Z', SKIND)                       # the far side of the thumb, segment by segment
        s.path('M880 480L798 486Q774 540 800 640Q826 730 790 800Q764 836 742 846Q812 900 850 1010H980V480Z', SKIND)      # the ball of the thumb turning away
        if not front: s.path('M560 560H680L696 604L722 730Q716 790 662 806L520 828Z', SKIND)                    # the phone's shade on palm and heel
    form(s, HAND, SKIN, SKIND, (-4, -18), SKINL, (7, 7), planes)
    if not front: s.path('M680 600H696L704 645H680Z', SKIND)      # no rim where the thumb goes behind the phone
    s.line('M682 388Q700 392 714 380M692 408Q708 411 722 400', SKIND, 5)

def remote(s):
    """What the phone shows: the film's still, play between back and forward, how far along it is."""
    def f(w, h):
        s.path(f'M0 0H{w}V{h}H0Z', s.grad([(0, '#2a1f78'), (1, '#120b3e')])); m = w * .13; a = w - 2 * m; y = h * .125
        def art():
            s.path(f'M{m} {y}h{a}v{a}h{-a}z', s.grad([(0, '#1551c8'), (1, '#59d3f2')])); s.g(f'translate({w/2} {y+a*.48}) scale({a/490})', lambda: planet(s))
        s.clip(rr(m, y, a, a, w * .08), art)
        s.path(rr(m, h * .54, a, h * .018, h * .009), '#5a50b8'); s.path(rr(m, h * .54, a * .42, h * .018, h * .009), '#fff'); s.dot(m + a * .42, h * .549, h * .018, '#fff')
        q = h * .725; s.dot(w / 2, q, w * .185, '#2f6bff'); u = w * .1; s.path(f'M{w/2-u*.62:.1f} {q-u:.1f}L{w/2+u*1.05:.1f} {q}L{w/2-u*.62:.1f} {q+u:.1f}Z', '#fff', extra=f'stroke="#fff" stroke-width="{u*.3:.1f}" stroke-linejoin="round"')
        for d in (-1, 1):
            x = w / 2 + d * w * .325; u = w * .055
            for o in (-.5, .5): c = x + d * u * o * 1.7; s.path(f'M{c-d*u*.7:.1f} {q-u:.1f}L{c+d*u*.8:.1f} {q}L{c-d*u*.7:.1f} {q+u:.1f}Z', '#d5defF')
    return f

def grip(s):
    x, y, w, a = PHONE
    fingers(s); hand(s)
    def ph():
        s.path(world._rc(-w/2, -w*1.04, w + SIDE, w*2.08, w*.17), '#e3e8ff'); phone(s, 0, 0, w, 0, remote(s))       # its lit side, then its face
    s.g(f'translate({x} {y}) rotate({a}) scale({TURN} 1)', ph)
    s.path(bones([(626, 244, 0), (584, 256, 40), (600, 332, 50), (612, 418, 26), (648, 492, 50), (672, 566, 30), (691, 604, 0), (690, 520, 0), (660, 400, 0)]), '#0b0533', .5)     # the thumb's shadow on the glass
    m = s.id(); s.defs.append(f'<mask id="{m}" maskUnits="userSpaceOnUse" x="0" y="0" width="1000" height="1150"><path d="M540 150H720V602H540Z" fill="#fff"/></mask>')
    s.add(f'<g mask="url(#{m})">'); hand(s, True); s.add('</g>')                                            # the same hand again, where the thumb comes over the edge

# ---------------------------------------------------------------- the film
def planet(s):
    """A ringed planet, radius 100, at the origin."""
    ring = lambda a: f'M-212 {2*a-1}V0A212 50 0 0 {a} 212 0V{2*a-1}H172V0A172 33 0 0 {1-a}-172 0V{2*a-1}Z'
    def bands():
        for d, c in [('M-110-52Q0-20 110-58V-26Q0 12-110-20Z', '#ffc07a'), ('M-110 8Q0 46 110 4V22Q0 66-110 28Z', '#f0705f'), ('M-110 58Q0 96 110 54V66Q0 110-110 72Z', '#ffb070')]: s.path(d, c, .75)
    def f():
        s.path(ring(1), '#ffe9b0'); form(s, ci(0, 0, 100), '#ff9a5e', '#d94f7b', (-30, -26), '#ffe3a8', (7, 6), bands)
        s.clip(ci(0, 0, 100), lambda: s.path('M-172 12A172 33 0 0 0 172 12V2H212A212 50 0 0 1-212 2V12Z', '#a8386f', .55)); s.path(ring(0), '#ffe9b0')
    s.g('rotate(-15)', f)
def stars(s, pts):
    for i, (x, y, q) in enumerate(pts):
        c = ('#fff', '#ffd9a0', '#a8d8ff')[i % 3]
        if q > 5: s.path(f'M{x} {y-q}Q{x} {y} {x+q} {y}Q{x} {y} {x} {y+q}Q{x} {y} {x-q} {y}Q{x} {y} {x} {y-q}', '#fff')
        else: s.dot(x, y, q, c, .85)
def film(s):
    s.path('M320 130H1120V620H320Z', s.grad([(0, '#0a2a8f'), (.5, '#1c6fe0'), (1, '#6fe0f5')])); stars(s, [(372, 176, 3), (420, 160, 1.8), (352, 300, 2.4), (546, 158, 2.6), (622, 208, 9), (586, 268, 2), (700, 170, 1.8), (806, 164, 2.6), (884, 188, 9), (930, 160, 2), (1012, 214, 3), (1062, 176, 1.8), (1086, 268, 8), (1024, 318, 2.2), (912, 356, 2.4), (372, 368, 1.8), (398, 474, 2.2), (1080, 382, 2.4), (690, 452, 1.8), (880, 442, 2)])
    s.rings(752, 312, [212, 166], '#fff', .07)
    s.path('M320 560C440 516 560 524 690 556S960 566 1120 530V620H320Z', '#3d9be8'); s.path('M320 596C520 566 640 574 780 592S1000 598 1120 582V620H320Z', '#2f7fdc')
    s.trail([(346, 420), (384, 418), (416, 388), (438, 326)], '#fff', 8, 5); s.g('translate(752 312)', lambda: planet(s)); s.glider(470, 236, .78, 2)

# ---------------------------------------------------------------- the room
def room(s):
    s.path(f'M0 0H{W}V{H}H0Z', s.grad([(0, '#1b1464'), (.55, '#3a1d8a'), (1, '#4d2196')])); s.rings(720, 370, [900, 720, 560], '#7a4dff', .12, 1.12)
    # window
    def out():
        s.path('M70 130H262V470H70Z', s.grad([(0, '#0b0f55'), (1, '#2b3bb8')])); stars(s, [(92, 160, 2.4), (132, 188, 8), (104, 236, 1.8), (142, 262, 2), (88, 316, 2.2), (134, 330, 1.8), (190, 152, 2), (246, 268, 2.2), (196, 318, 1.8), (238, 344, 2)])
        s.rings(217, 208, [40], '#ffe9b0', .14); s.solid(ci(216, 208, 27), '#ffe7a8', '#f6bf6b', (-8, -5))
        for x, y, w, c, wins in [(112, 356, 60, '#20278c', [(122, 372, 1), (140, 372, 0), (122, 398, 0), (140, 398, 1), (122, 424, 0), (140, 424, 0)]), (212, 376, 56, '#20278c', [(224, 392, 1), (242, 392, 0), (224, 418, 1), (242, 418, 0), (224, 444, 0), (242, 444, 1)]),
                               (66, 400, 50, '#13165f', [(80, 416, 0), (98, 416, 1), (80, 440, 1), (98, 440, 0)]), (166, 412, 50, '#13165f', [(180, 428, 1), (198, 428, 0)])]:
            s.path(f'M{x} {y}h{w}v200h{-w}z', c)
            for a, b, on in wins: s.path(f'M{a} {b}h8v11h-8z', '#ffcf6b', 1 if on else .16)
    s.solid(rr(54, 114, 224, 372, 16), '#6a3fc4', '#4a2799', (0, -10)); s.clip(rr(70, 130, 192, 340, 6), out); s.path('M160 130h12v340h-12zM70 284h192v12H70z', '#5a33b0')
    s.solid(rr(40, 482, 252, 24, 9), '#8a5ae0', '#5a33b0', (0, -10))
    # shelf: books, and a glider somebody folded
    s.solid(rr(1196, 322, 330, 20, 8), '#8a5ae0', '#4a2799', (0, -9)); x = 1218
    for w, h, c, d in [(34, 120, '#ff7a6b', '#d14a5e'), (26, 98, '#ffc45e', '#e08c3a'), (40, 132, '#4fd0d9', '#2a94b5'), (24, 108, '#ff9ecb', '#d15f9e')]:
        s.solid(rr(x, 322 - h, w, h, 5), c, d, (-9, 0)); s.path(f'M{x} {322-h+18}h{w}v8h{-w}z', '#fff', .45); x += w + 4
    s.glider(1440, 279, .52, -4)
    # lamp
    s.rings(1470, 566, [212, 158], '#ffcf7a', .09); s.path('M1464 610h13v300h-13z', '#8a5ae0')
    s.solid('M1428 494h84l42 122h-168z', '#ffd06b', '#ff9a4a', (-30, 0), '#fff2c4', (0, 7)); s.path(ci(1470, 616, 84, 10), '#fff3cf')
    # console and television
    s.solid(rr(392, 694, 660, 150, 16), '#6433b8', '#4a2799', (0, -24), '#a77cf5', (0, 6))
    s.path('M676 620h112l10 72H666z', '#241362'); s.path(rr(622, 684, 220, 12, 6), '#150b45')
    s.path(rr(320, 114, 816, 516, 28), '#150b45'); s.clip(rr(336, 130, 784, 484, 14), lambda: film(s))

# ---------------------------------------------------------------- the viewer
TEAL, TEALD, TEALL = '#2fb9cf', '#1a6fae', '#c9fbff'
JUMPER = sm([(273, 900), (289, 808), (319, 764), (384, 736), (457, 706, 1), (545, 706, 1), (606, 725), (664, 731), (716, 735), (772, 746), (814, 770), (836, 808), (842, 900)])
def viewer(s):
    # farthest first: the phone and the hand, the forearm, then the shoulder in front of its elbow
    k = 76 / PHONE[2]; s.g(f'translate({680-PHONE[0]*k:.1f} {576-PHONE[1]*k:.1f}) scale({k:.4f})', lambda: grip(s))
    form(s, sm([(736, 698, 1), (738, 730), (748, 780), (760, 840, 1), (824, 840, 1), (812, 780), (800, 730), (787, 688, 1)]), TEAL, TEALD, (-14, -4), TEALL, (4, 2))
    def cuff():
        form(s, 'M-25-8Q-26-15-19-14Q0-8 19-14Q26-15 26-8L28 9Q28 16 21 16Q0 23-21 16Q-28 16-28 9Z', '#4fd6e6', TEALD, (-11, -2), TEALL, (3, 2),
             lambda: [s.line(f'M{x*.95:.0f} {-6-abs(x)*.1:.0f}Q{x*1.03:.0f} 4 {x*1.05:.0f} {16-abs(x)*.1:.0f}', TEALD, 2, .5) for x in (-17, -8, 0, 8, 17)])
    s.g('translate(759 690) rotate(-19)', cuff)
    def folds():
        s.line('M668 732Q654 758 658 800', TEALD, 3.5); s.line('M341 754Q355 772 353 800', TEALD, 3.5)
    form(s, JUMPER, TEAL, TEALD, (-10, -6), TEALL, (2, 5), folds)
    def nape():
        s.path(sm([(561, 640, 1), (528, 676), (530, 704), (541, 740, 1), (571, 740, 1)]), SKIND)
        s.path(sm([(421, 640, 1), (571, 640, 1), (571, 702, 1), (537, 706), (495, 702), (459, 690), (421, 672, 1)]), '#8d3a55')
    form(s, sm([(441, 640, 1), (448, 686), (446, 710, 1), (501, 736), (559, 710, 1), (548, 686), (547, 640, 1)]), SKIN, None, (0, 0), None, (0, 0), nape)
    def head():  # turned to the right, towards the phone: an ear, the cheek, lashes and the tip of the nose
        form(s, sm([(74, -4), (86, 4), (98, 21), (98, 29), (90, 35), (76, 36), (66, 20)]), SKIN, None, (0, 0), SKINL, (-2.5, 1.5))
        s.path('M76-13Q90-8 101-15Q93-4 84-6Q92-2 99-7Q92 3 78-1Z', HAIRD)
        form(s, sm([(30, -80, 1), (72, -66), (84, -38), (81, -14), (87, 8), (89, 34), (82, 62), (66, 88), (44, 101), (18, 94), (-14, 70), (-20, 0, 1)]), SKIN, SKIND, (7, -12), SKINL, (-3.5, 1.5))
        s.path('M64-29Q74-38 83.5-34L83-29.5Q75-33 64-29Z', HAIRD)
        bun = sm([(-58, -110), (-72, -138), (-58, -170), (-24, -183), (12, -178), (35, -152), (30, -122), (12, -104), (-38, -100)])
        form(s, bun, HAIR, HAIRD, (0, -18), HAIRL, (3, 7), lambda: (s.line('M-52-120C-62-150-32-172-4-164S22-128 0-124-30-140-14-146', HAIRD, 4), s.line('M-24-108C-42-118-48-132-44-144', HAIRD, 4)))
        cap = sm([(-12, -118), (34, -112), (66, -92), (83, -58, 1), (69, -46), (60, -26), (53, -2, 1), (42, -4), (30, 30), (18, 58), (4, 80, 1), (-18, 77), (-46, 85, 1), (-70, 56), (-86, 22), (-94, -22), (-86, -70), (-56, -106)])
        def strands():
            s.path(sm([(-114, -40, 1), (-82, 10), (-52, 42), (-14, 48), (10, 22), (22, -6, 1), (60, 40, 1), (60, 110, 1), (-110, 110, 1)]), HAIRD)
            for d in ('M-90 0C-92-44-62-90-30-110', 'M-58 50C-74 8-60-60-24-108', 'M-20 60C-38 10-34-60-18-106', 'M16 40C6 4-4-60-10-106', 'M46-6C38-50 16-90-4-108', 'M70-54C54-84 28-102 2-112'): s.line(d, HAIRD, 3.2)
        form(s, cap, HAIR, None, (0, 0), HAIRL, (0, 6), strands)
        s.g('translate(-16 0) rotate(-3)', lambda: (s.path('M-30-124Q0-122 30-124Q36-116 32-104Q0-92-32-104Q-36-116-30-124Z', '#ff7599'), s.path('M-33-110Q0-98 33-110Q34-107 32-104Q0-92-32-104Q-34-107-33-110Z', '#c9447f')))
        form(s, sm([(32, -19), (45, -12), (48, 4), (44, 20), (38, 36), (28, 39), (21, 27), (15, 8), (19, -11)]), SKIN, SKIND, (3, -7), SKINL, (4, 4), lambda: s.line('M41-4Q32-12 27-1Q25 12 33 21', SKIND, 4))
        s.dot(33, 39, 4.2, '#ffd06b')
    s.g('translate(496 588) rotate(5)', head)
    collar = 'M448 701Q501 742 555 701Q564 704 566 714Q501 766 437 714Q439 704 448 701Z'
    s.path('M440 712Q501 763 564 712L564 720Q501 775 440 720Z', TEALD)
    form(s, collar, '#4fd6e6', None, (0, 0), None, (0, 0), lambda: s.path('M545 690Q545 716 527 750H591V690Z', '#2796bd'))
HAIR, HAIRD, HAIRL = '#4b2479', '#2a1252', '#cdb6ff'

# ---------------------------------------------------------------- the sofa
TOP = [(118, 802), (160, 790), (230, 787), (480, 787), (800, 787), (1100, 787), (1184, 800), (1262, 807), (1340, 799), (1390, 790), (1442, 789)]
def sofa(s):
    for x, k in ((38, 1), (1412, -1)): form(s, rr(x, 846, 150, 300, 60), '#e84a86', '#a82a78', (0, -26), '#ffb7cc', (0, 7))
    s.clip(JUMPER, lambda: s.path(sm([(x, y - 9) for x, y in TOP] + [(1500, 1000, 1), (100, 1000, 1)]), '#124f8a', .55))
    back = sm([(92, 1040, 1), (92, 940), (93, 864), (99, 824)] + TOP + [(1482, 802), (1501, 824), (1507, 864), (1508, 940), (1508, 1040, 1)])
    seam = [(90, 868, 1), (480, 860), (800, 860), (1130, 863), (1262, 872), (1380, 864), (1510, 868, 1)]
    def inner():
        s.path(sm(seam + [(1508, 1040, 1), (94, 1040, 1)]), '#d63f82'); s.path(sm([(p[0], p[1] + 4) + p[2:] for p in seam] + [(p[0], p[1] + 16) + p[2:] for p in seam[::-1]]), '#a82a78')
        for x in (566, 1034): s.line(f'M{x} 872V1000', '#a82a78', 6); s.line(f'M{x+6} 884V1000', '#ee5b96', 3)
        s.line(sm(seam, False), '#ff9dba', 7)
    form(s, back, '#ff5f8f', None, (0, 0), '#ffc6d6', (0, 6), inner)

def couch():
    s = S(7); room(s)
    # a cushion on the seat, its corner showing over the back
    s.g('translate(208 800) rotate(-12)', lambda: form(s, sm([(-88, -84, 1), (-40, -72), (0, -70), (40, -72), (88, -84, 1), (74, 0), (88, 84, 1), (0, 70), (-88, 84, 1), (-74, 0)]), '#ffc45e', '#e8864a', (10, -22), '#fff0b8', (-3, 7), lambda: (s.line('M-34-90Q-28 0-34 90', '#ff8a5e', 13), s.line('M-10-90Q-6 0-10 90', '#ff8a5e', 6))))
    viewer(s); sofa(s)
    s.path(ci(1262, 818, 104, 12), '#a82a78', .6); s.cat(1262, 802, 1, tail='hang') if 'tail' in S.cat.__code__.co_varnames else s.cat(1262, 802, 1)
    s.path('M0 0H1600V1000H0Z', s.grad([(0, '#0b0533', 0), (.8, '#0b0533', 0), (1, '#0b0533', .32)]))
    return s
if __name__ == '__main__': open('../public/img/art/couch.svg', 'w').write(couch().svg())
