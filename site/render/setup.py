"""Use your iPhone as a trackpad for your Mac.

Night, a desk in front of a wide window. The moon, upper left and outside, is the key light: rims are on the
upper left, form shadows on the lower right, cast shadows come towards us and to the right.
In the foreground a right hand holds the phone. Its thumb has just swept up and to the right; the paper glider
carries that move over to the Mac, where the pointer has made the same sweep."""
import re
from world import *

# ---------------------------------------------------------------- shapes from joints
def spline(pts, closed=False, n=8):
    """Dense points on a Catmull-Rom curve through pts."""
    m = len(pts); out = []
    at = (lambda i: pts[i % m]) if closed else (lambda i: pts[max(0, min(m - 1, i))])
    for i in range(m if closed else m - 1):
        a, b, c, d = at(i - 1), at(i), at(i + 1), at(i + 2)
        for k in range(n):
            t = k / n; out.append(tuple(.5 * (2*b[j] + (c[j]-a[j])*t + (2*a[j]-5*b[j]+4*c[j]-d[j])*t*t + (3*b[j]-a[j]-3*c[j]+d[j])*t**3) for j in range(len(b))))
    return out if closed else out + [tuple(pts[-1])]
def curve(pts, closed=True, start=True):
    """The same curve as a bezier path."""
    m = len(pts); at = (lambda i: pts[i % m]) if closed else (lambda i: pts[max(0, min(m - 1, i))])
    d = f'{"M" if start else "L"}{pts[0][0]:.1f} {pts[0][1]:.1f}'
    for i in range(m if closed else m - 1):
        a, b, c, e = at(i - 1), at(i), at(i + 1), at(i + 2)
        d += f'C{b[0]+(c[0]-a[0])/6:.1f} {b[1]+(c[1]-a[1])/6:.1f} {c[0]-(e[0]-b[0])/6:.1f} {c[1]-(e[1]-b[1])/6:.1f} {c[0]:.1f} {c[1]:.1f}'
    return d + ('Z' if closed else '')
def normals(p):
    out = []
    for i in range(len(p)):
        a, b = p[max(0, i - 1)], p[min(len(p) - 1, i + 1)]; l = math.hypot(b[0]-a[0], b[1]-a[1]) or 1; out.append((-(b[1]-a[1]) / l, (b[0]-a[0]) / l))
    return out
def band(pts, ws, side=1, n=8):
    """A crescent lying inside an outline: from the contour pts inwards by ws (interpolated). For form shadows and rims."""
    p = spline([(*a, w) for a, w in zip(pts, ws)], n=n)[::3]; q = normals(p)
    a = [(x - side*u*3, y - side*v*3) for (x, y, w), (u, v) in zip(p, q)]; b = [(x + side*u*w, y + side*v*w) for (x, y, w), (u, v) in zip(p, q)]
    return curve(a, False) + curve(b[::-1], False, False) + 'Z'
def turn(x, y, cx, cy, deg):
    a = math.radians(deg); return cx + x*math.cos(a) - y*math.sin(a), cy + x*math.sin(a) + y*math.cos(a)

# ---------------------------------------------------------------- the hand and the phone
PW = 232; PH = PW * 2.08; PX, PY, PR, PK = 402, 520, -5, .92      # the phone, and where, how tilted and how large it is held
SK, SD, SL, NAIL = SKIN, SKIND, SKINL, '#ffc3a0'
PIVOT, REACH = (178, 102), 178                                    # the thumb turns round its knuckle
def sweep(t):
    """The thumb tip's way over the glass, 0 to 1: an arc round the knuckle, upwards and to the right."""
    a = math.radians(-12 + 47 * t); return PIVOT[0] - REACH*math.cos(a), PIVOT[1] - REACH*math.sin(a)
def bones(P):
    """A closed outline that is straight along the bones and bends only at the joints: points are (x, y, how much the corner is rounded)."""
    m = len(P); d = ''
    for i, (x, y, c) in enumerate(P):
        o = []
        for u, v, *_ in (P[i-1], P[(i+1) % m]): l = math.hypot(u-x, v-y); k = min(c, l*.5) / l; o.append((x + (u-x)*k, y + (v-y)*k))
        (a, b), (e, f) = o; q = .6; d += f'{"L" if d else "M"}{a:.1f} {b:.1f}C{a+(x-a)*q:.1f} {b+(y-b)*q:.1f} {e+(x-e)*q:.1f} {f+(y-f)*q:.1f} {e:.1f} {f:.1f}'
    return d + 'Z'

# The hand, a right one, screen towards us. Origin: the middle of the phone; 32.45 to the centimetre. Joints from a posed skeleton.
THUMB = [(16, -14, 22), (32, -38, 24), (65, -34, 30), (99, -22, 40), (152, -11, 16), (179, 46, 40), (218, 90, 19), (229, 180, 60), (246, 248, 44), (234, 302, 30), (200, 372, 30), (146, 366, 40),
         (114, 296, 44), (124, 232, 44), (137, 172, 40), (147, 124, 16), (130, 77, 24), (110, 43, 9), (83, 30, 24), (54, 24, 24), (23, 16, 24)]
PALM = [(96, 30, 10), (150, 34, 10), (229, 180, 60), (246, 248, 44), (238, 304, 40), (258, 340, 40), (320, 500, 5), (166, 540, 5), (127, 432, 40), (112, 404, 26), (72, 388, 40), (28, 354, 60), (-24, 312, 50), (-64, 270, 36), (-84, 220, 20), (-60, 150, 20)]
FINGERS = [  # what shows of each past the phone's left edge: outline; the pad of the tip, turned to us and to the light; the crease of the end joint
    ('M-60-77H-120A21 21 0 0 0-130.300-37.700L-106-18.400-60 10Z', 'M-146-90H-121V-46C-126-42-134-42-146-48Z', ''),
    ('M-60 8L-79-7-126-28A25.500 25.500 0 0 0-152 16L-109 43-60 74Z', 'M-180-50H-122V-2C-126 8-138 14-154 9L-180 0Z', 'M-116-7Q-128-14-141-10Q-128-10.500-116-2Z'),
    ('M-60 77L-90 58-137 29A22.500 22.500 0 0 0-169.500 57.400L-161.600 72A21.500 21.500 0 0 0-138 84.200Q-126 83-116 80L-60 90Z', 'M-190 10H-122V56C-126 68-136 74-148 73L-190 62Z', 'M-116 48Q-130 41-145 46Q-130 44.500-116 53Z'),
    ('M-60 86H-122C-139 86-157 98-157 112C-157 123-148 130-138 130C-132 130-129 130-124 135L-60 199Z', 'M-170 76H-122V106C-126 117-134 121-146 119L-170 110Z', 'M-116 102Q-126 97-137 100Q-126 99.500-116 106Z')]
ARM = 'translate(197 392) rotate(-20) translate(-46 -352)'          # the sleeve's own frame, on the wrist

def nail(s, x, y, u, v, c='#ffd9c6'):
    """A nail on a surface that slopes: u is half its width, towards the shaded side, v half its length, towards the tip, as we see them.
    Rounded where it grows out, straight sides, a flatter free edge with a pale rim."""
    d = 'M-1-.3C-1-1.12 1-1.12 1-.3L.95.66Q.93.93.62 1Q0 1.13-.62 1Q-.93.93-.95.66Z'; i = s.id(); s.defs.append(f'<clipPath id="{i}"><path d="{d}"/></clipPath>')
    s.add(f'<g transform="matrix({u[0]} {u[1]} {v[0]} {v[1]} {x} {y})"><path d="{d}" fill="{c}"/><g clip-path="url(#{i})"><path d="M-1.1.72Q0 .92 1.1.72V1.3H-1.1Z" fill="#fff1e8"/><path d="M.42-1.2Q.68-.2.5 1.3H1.2V-1.2Z" fill="#e8a99f"/></g></g>')

def flat(s, d, fn):
    """Clip a finished group to one outline as a single layer, so that no colour underneath shows along its edge."""
    c = s.id(); s.defs.append(f'<clipPath id="{c}"><path d="{d}"/></clipPath>'); s.add(f'<g clip-path="url(#{c})" opacity=".999">'); fn(); s.add('</g>')

def hand(s):
    e = PW / 2; hinge = lambda x, y, deg, k, op=.75: s.g(f'translate({x} {y}) rotate({deg}) scale({k})', lambda: s.line('M-2-12Q-5 0-1 12M4-9Q2 0 5 10', SD, 2.6, op))
    turned = [(204, 64, 1), (194, 92, 16), (184, 134, 40), (190, 196, 40), (201, 252, 30), (200, 300, 30), (216, 344, 30), (270, 500, 1), (400, 500, 1), (330, 40, 1)]      # the thumb's bone and the arm, away from the light
    for d, lit, fold in FINGERS: flat(s, d, lambda: (s.path(d, SD), s.clip(lit, lambda: (s.path(d, SL), s.path(d, SK, 1, 'transform="translate(3 4.4)"'))), fold and s.path(fold, SD)))
    P = bones(PALM)
    def palm():
        s.path(P, SL); s.path(P, SK, 1, 'transform="translate(3.4 1.6)"')
        s.path(rr(-e + 13, -PH/2 + 22, PW, PH, PW*.17), SD)                                     # the phone's shadow
        s.path('M100 60H160V330L161 356C131 338 103 308 92 262Z', SD)                           # the hollow between the ball of the thumb and the heel
        s.path(f'M{e-20} 20H160L148 122C138 160 134 200 {e-14:.0f} 226H{e-30}Z', '#853049')                          # deepest where phone, thumb and palm meet
        s.path(bones([(-100, 236, 1), (-56, 262, 20), (-14, 304, 40), (34, 344, 50), (76, 377, 40), (116, 394, 20), (130, 436, 1), (110, 440, 1), (-60, 400, 1)]), SD)     # the heel turns under
        s.path(bones(turned), SD); s.g(ARM, lambda: s.path('M-60 355Q46 330 150 354V380H-60Z', SD))
    flat(s, P, palm)
    phone(s, 0, 0, PW, 0, pad(s, tips()))
    T = bones(THUMB); s.clip(rr(-e, -PH/2, PW, PH, PW*.17), lambda: s.path(T, '#0a0630', .7, 'transform="translate(5 15)"'))
    def thumb():
        s.path(T, SL); s.path(T, SK, 1, 'transform="translate(1.4 4.8)"'); s.path('M160 200H300V400H90V346H160Z', SK)
        s.path(bones([(-10, -2, 1), (24, 3, 10), (58, 9, 20), (102, 21, 14), (121, 37, 12), (141, 78, 20), (142, 126, 1), (60, 120, 1), (-10, 80, 1)]), SD)
        s.path(bones(turned), SD)
    flat(s, T, thumb)
    nail(s, 50, -17.4, (-2.9, 9.6), (-16.2, -5))
    hinge(133, 10, 154, .85)

def tips():
    b = PW * .045; w, h = PW - 2*b, PH - 2*b; out = []
    for i in range(9):
        t = 1 - i / 8; x, y = sweep(t); out.append(((x + w/2) / w, (y + h/2) / h, C, 1 - .055*i, 1 - .1*i))
    return out

def sleeve(s):
    B, D = '#3f63f2', '#2738a8'
    lft, rgt = [(-46, 376), (-56, 450), (-68, 530), (-82, 660)], [(140, 376), (156, 450), (172, 530), (186, 660)]
    d = curve(lft, False) + curve(rgt[::-1], False, False) + 'Z'
    s.clip(d, lambda: (s.path(d, B), s.path(band(rgt, [44, 50, 56, 60], 1), D), s.path('M-80 360H200V432Q46 398-80 432Z', D), s.path(band(lft, [0, 5, 7, 8], -1), '#9db8ff')))
    # the cuff: a ribbed band round the wrist, both edges bending away from us
    d = 'M-50 372C-49 362-42 360-34 358Q46 338 126 358C134 360 141 362 142 372L149 400C151 410 145 414 136 412Q46 391-44 412C-53 414-59 410-57 400Z'
    def f():
        s.path(d, '#6288ff'); s.path('M103 330Q117 370 112 420H200V330Z', '#3a54d6')
        for x in range(-38, 96, 14): y = 366 + (x - 46)**2 / 420; s.line(f'M{x} {y-28:.0f}L{x + (x-46)*.09:.0f} {y+44:.0f}', '#5076f4', 2.6)
        s.path(band([(-57, 402), (-50, 372), (-34, 358), (6, 350), (46, 348), (96, 351)], [0, 4, 5, 4, 3, 0], 1), '#d3e1ff')
    s.clip(d, f)

def held(s): s.g(f'translate({PX} {PY}) rotate({PR}) scale({PK})', lambda: (hand(s), s.g(ARM, lambda: sleeve(s))))

# ---------------------------------------------------------------- the room
WX, WY, WW, WH = 104, 44, 1392, 588; DESK, EDGE = 694, 912; MOON = (262, 184)
LX, LY, LW = 1030, 786, 660                                       # the laptop's hinge and width
FLIGHT = [(436, 458), (511, 388), (588, 296), (662, 196), (742, 160), (795, 190)]; GL = (868, 244, .95, 70)

def sky(s):
    """Stars where nothing passes in front of them."""
    n = 0; way = spline(FLIGHT); seen = []
    while n < 60:
        x, y = s.r.uniform(WX + 14, WX + WW - 14), WY + 14 + 350 * s.r.random() ** 1.3
        if math.dist((x, y), MOON) < 116 or math.dist((x, y), GL[:2]) < 150 or min(math.dist((x, y), p) for p in way) < 34 or min(abs(x - WX - k*WW/3) for k in (1, 2)) < 24 or (1150 < x < 1500 and 150 < y < 340) or (220 < x < 490 and y > 285) or (x > 680 and y > 345) or any(math.dist((x, y), p) < 26 for p in seen): continue
        s.stars(1, x, y, x, y); seen.append((x, y)); n += 1
def window(s):
    def view():
        s.path(f'M0 0H{W}V{H}H0Z', s.grad([(0, '#0f0b4a'), (.38, '#33209e'), (.6, '#b04fc0')])); sky(s); mx, my = MOON
        s.rings(mx, my, [214, 156, 108], '#ffe9b0', .11); s.solid(ci(mx, my, 62), '#ffe7a8', '#f6bf6b', (-14, -11)); s.dot(mx - 20, my - 14, 11, '#f6cf85'); s.dot(mx + 14, my + 18, 7, '#f6cf85'); s.dot(mx + 10, my - 30, 5, '#f6cf85')
        s.rings(LX, 580, [560, 440, 330], '#6fb4ff', .08)
        cloud(s, 1322, 270, .62, '#6a48cf', '#4f36b0'); cloud(s, 700, 430, .42, '#6a45c4', '#4f34a8')
        hills(s, 520, 46, '#5a2aa8', 2, 260); hills(s, 580, 30, '#431d90', 5, 220)
    s.clip(rr(WX, WY, WW, WH, 10), view)
def frame(s):
    B, D, R = '#5638b8', '#38218a', '#9d88f5'
    for x in (WX + WW/3, WX + 2*WW/3): s.path(f'M{x-9:.0f} {WY}h18V{WY+WH}h-18z', B); s.path(f'M{x+3:.0f} {WY}h6V{WY+WH}h-6z', D); s.path(f'M{x-9:.0f} {WY}h3.5V{WY+WH}h-3.5z', R)
    o, i = rr(WX - 24, WY - 24, WW + 48, WH + 36, 14), rr(WX, WY, WW, WH, 6)
    s.path(o + i, B, 1, 'fill-rule="evenodd"'); s.path(f'M{WX} {WY}H{WX+WW}V{WY+7}H{WX+7}V{WY+WH}H{WX}Z', D); s.path(f'M{WX+WW-4} {WY+7}H{WX+WW}V{WY+WH}H{WX+WW-4}Z', R)
    s.solid(rr(WX - 46, WY + WH - 4, WW + 92, 30, 9), '#7354dc', '#38218a', (0, -14), '#b6a4ff', (0, 4))
SH = '#a93a74'                                                    # shadows on the desk
def desk(s):
    s.path(f'M0 {DESK}H{W}V{EDGE}H0Z', '#d8557f')
    # moonlight through the three panes, falling towards us and to the right
    f = lambda x: 960 + (x - 800) * 1.22
    for a, b in [(WX + 12, WX + WW/3 - 18), (WX + WW/3 + 12, WX + 2*WW/3 - 18), (WX + 2*WW/3 + 12, WX + WW - 18)]: s.path(f'M{a:.0f} {DESK}H{b:.0f}L{f(b):.0f} {EDGE}H{f(a):.0f}Z', '#ee7288')
    s.path(f'M0 {DESK}H{W}V{DESK+7}H0Z', SH)
    s.path(f'M0 {EDGE}H{W}V{H}H0Z', '#8f2d70'); s.path(f'M0 {EDGE}H{W}V{EDGE+9}H0Z', '#ffa695'); s.path(f'M0 {EDGE+9}H{W}V{EDGE+22}H0Z', '#74205f')

def macscreen(s, w, h):
    """The Mac: wallpaper, one picture open, and the pointer at the end of the thumb's sweep."""
    s.path(f'M0 0H{w}V{h}H0Z', s.grad([(0, '#0a2a8f'), (.55, '#2f6bff'), (1, '#7ac8ff')])); s.path(f'M0 {h*.72}C{w*.25} {h*.5} {w*.4} {h*.95} {w*.62} {h*.7}C{w*.72} {h*.585} {w*.86} {h*.55} {w} {h*.62}V{h}H0Z', '#1c3fc4', .75); s.path(f'M0 {h*.84}C{w*.3} {h*.7} {w*.5} {h} {w*.75} {h*.82}C{w*.84} {h*.755} {w*.92} {h*.74} {w} {h*.76}V{h}H0Z', '#122a92', .9)
    s.path(f'M0 0H{w}V{h*.05}H0Z', '#0b1450', .6)
    x, y, a, b, r = w*.5, h*.16, w*.42, h*.58, w*.016; s.path(rr(x + 5, y + 8, a, b, r), '#0a1660', .45); s.path(rr(x, y, a, 27, (r, r, 0, 0)), '#d3ddff')
    for i, c in enumerate(('#ff6b6b', '#ffc45e', '#3ddc97')): s.dot(x + 13 + 13*i, y + 13, 4, c)
    y += 26; b -= 26
    s.clip(rr(x, y, a, b, (0, 0, r, r)), lambda: (s.path(f'M{x} {y}h{a}v{b}h{-a}z', s.grad([(0, '#ffcf8a'), (1, '#ff7a9c')])), s.dot(x + a*.51, y + b*.52, b*.19, '#fff3cf'), s.path(f'M{x} {y+b}V{y+b*.72}L{x+a*.28} {y+b*.42} {x+a*.52} {y+b*.76} {x+a*.72} {y+b*.55} {x+a} {y+b*.84}V{y+b}Z', '#8a3fb8')))
    s.path(rr(w*.27, h*.885, w*.46, h*.085, w*.018), '#fff', .28)
    for i, c in enumerate(('#ff7a6b', '#ffc45e', '#3ddc97', '#fff', '#ff70bd', '#7c8cff')): s.path(rr(w*(.3007+.0725*i), h*.898, w*.036, h*.058, w*.009), c)
    # the same arc the thumb has drawn, larger
    k = 1.42; tx, ty = w*.33, h*.3; x1, y1 = sweep(1)
    for i in range(11):
        t = i / 13; x, y = sweep(t); x, y = turn((x - x1) * k, (y - y1) * k, tx, ty, PR); s.dot(x, y, 2.6 + 5 * t, '#c9f1ff', .25 + .75 * t)
    pointer(s, round(tx), round(ty), 1.75)

def flight(s):
    """The dots leave the glass in the light's own colour and turn white on the way; evenly spaced."""
    p = spline(FLIGHT, n=12); d = [0]
    for a, b in zip(p, p[1:]): d.append(d[-1] + math.dist(a, b))
    n = round(d[-1] / 27)
    for i in range(n + 1):
        t = i / n; k = max(j for j in range(len(d)) if d[j] <= t * d[-1] + 1e-6); k = min(k, len(p) - 2); f = (t * d[-1] - d[k]) / (d[k+1] - d[k])
        c = '#%02x%02x%02x' % tuple(round(u + (255 - u) * min(1, t * 1.7)) for u in (0x6e, 0xd1, 0xff))
        s.dot(p[k][0] + (p[k+1][0] - p[k][0]) * f, p[k][1] + (p[k+1][1] - p[k][1]) * f, 4 + 4.5 * t, c)
def cast(s, x, y, fn):
    """An object's shadow on the desk: its own silhouette, laid down towards us and to the right."""
    i = len(s.o); s.add(f'<g transform="translate({x} {y}) matrix(1 0 -.9 -.35 0 0) translate({-x} {-y})">'); fn(); s.add('</g>')
    s.o[i:] = [re.sub(r'(fill|stroke)="#\w+"', rf'\1="{SH}"', o) for o in s.o[i:] if ' opacity="' not in o]

def setup():
    s = S(3)
    s.path(f'M0 0H{W}V{H}H0Z', '#26115f'); window(s); frame(s); desk(s)
    b = LY + LW * .05; g = LX - LW/2; drop = (EDGE - LY) / .35 * .9
    pot = lambda: plant(s, 122, 826, .86, ('#ffc45e', '#e0803a')); cup = lambda: mug(s, 1458, 886, 1.36, '#36c5d8', '#1a6fae')
    def leaves():                                                 # the plant's: the pot's, then a fan of leaves lying flat on the desk
        x, y = 206, 850; s.path(f'M86 814H157L{x+38} {y-6}Q{x+20} {y+12} {x-30} {y+6}Z', SH)
        for u, v, k in ((296, 846, 8), (342, 860, 9), (338, 884, 10), (276, 900, 12), (206, 896, 13), (152, 876, 9)):
            l = math.hypot(u - x, v - y); p, q = -(v - y) / l * k, (u - x) / l * k; f = lambda t, m: f'{x+(u-x)*t+p*m:.0f} {y+(v-y)*t+q*m:.0f}'
            s.path(f'M{x} {y}C{f(.3, 1)} {f(.7, .9)} {u} {v}C{f(.7, -.9)} {f(.3, -1)} {x} {y}Z', SH)
    def shadows():
        s.path(f'M{g:.0f} {LY}L{g+drop:.0f} {EDGE}H{g+LW+drop:.0f}L{g+LW:.0f} {LY}Z', SH)                          # the screen's
        s.path(f'M{LX-LW*.56:.0f} {b-8:.0f}H{LX+LW*.57:.0f}L{LX+LW*.62:.0f} {b+15:.0f}H{LX-LW*.48:.0f}Q{LX-LW*.53:.0f} {b+15:.0f} {LX-LW*.56:.0f} {b-8:.0f}Z', SH)   # the base's
        leaves(); cast(s, 1458, 876, cup)
    s.clip(f'M0 {DESK}H{W}V{EDGE}H0Z', shadows)
    laptop(s, LX, LY, LW, 0, lambda w, h: macscreen(s, w, h)); pot(); cup()
    held(s); flight(s); s.glider(*GL)
    return s
if __name__ == '__main__': open('../public/img/art/setup.svg', 'w').write(setup().svg())
