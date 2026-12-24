"""Shared furniture for the scenes."""
from kit import *
INK, SKIN, SKIND, SKINL = '#130c3d', '#e08562', '#a84a5c', '#ffd2ae'
C, P, A = '#6ed1ff', '#ff70bd', '#ffbd57'
def _mix(a, b, t):
    """The colour a fraction t of the way from a to b."""
    f = lambda c: [int((c[1:] if len(c) == 7 else ''.join(q * 2 for q in c[1:]))[i:i+2], 16) for i in (0, 2, 4)]
    return '#' + ''.join(f'{round(p + (q - p) * t):02x}' for p, q in zip(f(a), f(b)))
def _n(*v): return ' '.join(f'{q:.2f}'.rstrip('0').rstrip('.') for q in v)
def _rc(x, y, w, h, r):
    """A rectangle with true circular corners, so that insets stay concentric. r: one radius, or (tl, tr, br, bl)."""
    a, b, c, d = r if isinstance(r, tuple) else (r,) * 4; q = lambda r, *p: f'A{_n(r, r)} 0 0 1 {_n(*p)}' if r else ''
    return f'M{_n(x+a, y)}H{_n(x+w-b)}{q(b, x+w, y+b)}V{_n(y+h-c)}{q(c, x+w-c, y+h)}H{_n(x+d)}{q(d, x, y+h-d)}V{_n(y+a)}{q(a, x+a, y)}Z'
def night(s, a='#120c52', b='#3a1d8a', c='#7a2f9c'): return s.path(f'M0 0H{W}V{H}H0Z', s.grad([(0, a), (.6, b), (1, c)]))
def fade(s, op=.5): return s.path('M0 0H1600V1000H0Z', s.grad([(0, '#0b0533', 0), (.7, '#0b0533', 0), (1, '#0b0533', op)]))
_CLOUDS = (  # lumps (x, y, r) from left to right on a flat base at y = 40
    ((-202, -8, 48), (-124, -42, 72), (-14, -78, 88), (92, -46, 74), (168, -14, 54), (212, 4, 36)),
    ((-216, 6, 34), (-150, -14, 54), (-66, -44, 72), (52, -88, 84), (138, -42, 72), (206, -4, 44)),
    ((-222, 12, 28), (-164, -8, 48), (-88, -34, 62), (8, -18, 56), (88, -50, 66), (160, -14, 52), (218, 10, 30)))
def cloud(s, x, y, k, c, d, op=1, kind=None):
    """Three silhouettes and their mirror images; unless `kind` (0 to 5) says which, a picture's clouds take turns.
    A cloud is always opaque, so nothing glows through it; `op` is only kept for older calls."""
    if kind is None: kind = s.nc = getattr(s, 'nc', -1) + 1
    L = _CLOUDS[kind % 3]; L = [(-a, b, r) for a, b, r in L[::-1]] if kind // 3 % 2 else L
    p = f'M{L[0][0]} 40A{_n(L[0][2], L[0][2])} 0 0 1 '; J = []
    for (x0, y0, r0), (x1, y1, r1) in zip(L, L[1:]):    # the upper crossing of each pair of neighbours
        q = math.hypot(x1 - x0, y1 - y0); t = (r0*r0 - r1*r1 + q*q) / 2 / q; u = math.sqrt(r0*r0 - t*t); e, f = (x1 - x0) / q, (y1 - y0) / q
        J.append(y0 + f*t - e*u); p += f'{_n(x0 + e*t + f*u, J[-1])}A{r1} {r1} 0 0 1 '
    p += f'{L[-1][0]} 40Z'
    lit = ''.join(ci(round(a - r * .08, 1), round(b - r * .24, 1), r) for a, b, r in L)    # the lit side follows the lumps, and reaches every outer edge above a crossing
    lit += ''.join(f'M{a} {b-r}H{a+r}V{_n(j)}H{a}Z' for (a, b, r), j in zip(L, J)) + ''.join(f'M{a-r} {b-r}H{a}V{_n(j)}H{a-r}Z' for (a, b, r), j in zip(L[1:], J))
    return s.g(f'translate({x} {y}) scale({k})', lambda: s.clip(p, lambda: (s.path(p, d), s.path(lit, c))))
def hills(s, y, amp, c, seed, step=200):
    r = random.Random(seed); pts = [(x, y + r.uniform(-amp, amp)) for x in range(-step, W + 2 * step, step)]; d = f'M{pts[0][0]} {pts[0][1]:.0f}'
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]): m = (x0 + x1) / 2; d += f'C{m:.0f} {y0:.0f} {m:.0f} {y1:.0f} {x1} {y1:.0f}'
    return s.path(d + f'V{H}H-{step}Z', c)
def field(s, x, y, w, h, tips, step=20, reach=62, base='#4b4796', size=3.1):
    """The app's dot field: dots swell and take the colour of the nearest finger."""
    cols, rows = int(w / step + .001), int(h / step + .001); rest = ''
    for j in range(rows + 1):
        for i in range(cols + 1):
            px, py = x + (w - cols * step) / 2 + i * step, y + (h - rows * step) / 2 + j * step; best, c = 0, base
            for tx, ty, col, *o in tips:
                f = math.exp(-((px - tx) ** 2 + (py - ty) ** 2) / (reach * (o[0] if o else 1)) ** 2 * 2.2) * (o[1] if len(o) > 1 else 1)
                if f > best: best, c = f, col
            if best < .06: rest += f'M{_n(round(px, 1), round(py, 1))}h.01'
            else: s.dot(px, py, size * (.62 + 1.4 * best), _mix(_mix(base, c, min(1, best * 2.2)), '#ffffff', max(0, best - .72) * 1.5))
    return s.line(rest, base, _n(size * 1.24), .8) if rest else s
def swipe(tx, ty, dx, dy, c, n=6): return [(tx - dx * i / n, ty - dy * i / n, c, 1 - .07 * i, 1 - .13 * i) for i in range(n + 1)]
def phone(s, x, y, w, rot=0, screen=None, frame=('#d5defF', '#7884e6')):
    """Origin of `screen` is the screen's top left; it is w x 2.08w minus the frame."""
    h = w * 2.08; b = w * .045; R = w * .17; e = w * .026
    def f():
        for side, y0, y1 in ((-1, .2, .245), (-1, .28, .345), (-1, .365, .43), (1, .27, .375)):    # action, volume, side button
            s.path(_rc(side*w/2 - w*.011, h*(y0-.5), w*.022, h*(y1-y0), w*.008), _mix(*frame, .5 if side < 0 else 1))
        body = _rc(-w/2, -h/2, w, h, R); 
        s.path(body, s.grad([(0, frame[0]), (.5, frame[0]), (.5, frame[1]), (1, frame[1])], 0, 0, 1, 1))    # light and shade meet at two corners; not clipped, so its edge is smooth
        s.path(_rc(-w/2+e, -h/2+e, w-2*e, h-2*e, R-e), INK)
        if screen: s.clip(_rc(-w/2+b, -h/2+b, w-2*b, h-2*b, R-b), lambda: s.g(f'translate({_n(-w/2+b, -h/2+b)})', lambda: screen(w - 2 * b, h - 2 * b)))
        s.path(_rc(-w*.14, -h/2+b+w*.034, w*.28, w*.082, w*.041), '#000')
    return s.g(f'translate({x} {y}) rotate({rot})', f)
def pad(s, tips, step=None, base='#4b4796'):
    """The trackpad screen. Tips are in fractions of the screen."""
    def f(w, h):
        m = w * .06; W1 = w - 2 * m; g = h * .022; bar = lambda x, y, n, c: s.path(_rc(x - n/2, y - w*.0125, n, w*.025, w*.0125), c)
        y = h * .115; t = h * .075; s.path(_rc(m, y, W1, t, t/2), '#251c66'); s.path(_rc(m, y, W1/2, t, t/2), '#2f6bff')    # Trackpad | Remote
        bar(m + W1/4, y + t/2, w*.24, '#fff'); bar(m + W1*.75, y + t/2, w*.24, '#8d86d8')
        y += t + g; t = h * .862 - g - y; s.path(_rc(m, y, W1, t, w*.088), '#1d1553')
        q = step or w * .062; q = (t - W1) / max(1, round((t - W1) / q)); n = round(W1 / q - 1.5); e = (W1 - n*q) / 2    # the same margin on all four sides
        field(s, m + e, y + e, W1 - 2*e, t - 2*e, [(a*w, b*h, *r) for a, b, *r in tips], q, w*.19, base, w*.0095)
        y = h * .862; t = h * .085; n = (W1 - g) / 2
        for i in (0, 1): x = m + i * (n + g); s.path(_rc(x, y, n, t, w*.06), '#2a2070'); bar(x + n/2, y + t/2, w*.15, '#a49cf0')    # Left, Right
        s.path(_rc(w*.34, h - w*.034, w*.32, w*.012, w*.006), '#6a62b8')
    return f
def desktop(s, w, h, glider=True):
    """A Mac's screen, origin top left."""
    u = w / 100; r = u * 1.5    # all sizes in hundredths of the width
    s.path(f'M0 0H{_n(w)}V{_n(h)}H0Z', s.grad([(0, '#0d2c96'), (.55, '#2f6bff'), (1, '#7ac8ff')]))
    s.path(f'M0 {_n(h*.6)}C{_n(w*.2, h*.46, w*.38, h*.86, w*.62, h*.7)}S{_n(w*.88, h*.42, w, h*.5)}V{_n(h)}H0Z', '#2350dd'); s.path(f'M0 {_n(h*.8)}C{_n(w*.24, h*.62, w*.44, h*.92, w*.68, h*.76)}S{_n(w*.92, h*.62, w, h*.68)}V{_n(h)}H0Z', '#1738b0')
    mb = min(h * .045, u * 2.8); s.path(f'M0 0H{_n(w)}V{_n(mb)}H0Z', '#0b1f74')
    if w > 150:
        for x, n in ((2, 1), (4.2, 5), (10.4, 3.6), (15.2, 4.4), (86, 1), (88.2, 1), (90.4, 1), (92.6, 5.4)): s.path(_rc(x*u, mb/2-u*.45, n*u, u*.9, u*.45), '#a9bcff')
    def win(x, y, ww, hh, bar, fn):
        s.path(_rc(x + u*.3, y + u*1.2, ww - u*.6, hh, r), '#0c1f7c', .5); t = u * 3.8
        s.clip(_rc(x, y, ww, hh, r), lambda: (s.path(f'M{_n(x, y)}h{_n(ww)}v{_n(hh)}h{_n(-ww)}z', bar), s.g(f'translate({_n(x, y + t)})', lambda: fn(ww, hh - t))))
        for i, c in enumerate(('#ff6b6b', '#ffc45e', '#3ddc97')): s.dot(x + t/2 + i*u*2, y + t/2, u*.65, c)
    def text(a, b):
        s.path(f'M0 0H{_n(a)}V{_n(b)}H0Z', '#fff'); s.path(_rc(a*.08, b*.09, a*.36, b*.075, b*.02), '#7c8cff')
        for i, n in enumerate((.5, .54, .46, .53, .28)): s.path(_rc(a*.08, b*(.27+.13*i), a*n, b*.05, b*.025), '#c9d0f5')
    def pic(a, b):
        s.path(f'M0 0H{_n(a)}V{_n(b)}H0Z', s.grad([(0, '#ffcf8a'), (1, '#ff7a9c')])); s.dot(a*.79, b*.3, b*.15, '#fff3cf')
        s.path(f'M0 {_n(b*.78)}L{_n(a*.17, b*.66)} {_n(a*.36, b*.8)} {_n(a*.64, b*.52)} {_n(a, b*.72)}V{_n(b)}H0Z', '#b252c0'); s.path(f'M0 {_n(b)}V{_n(b*.94)}L{_n(a*.3, b*.72)} {_n(a*.52, b*.88)} {_n(a*.82, b*.68)} {_n(a, b*.8)}V{_n(b)}Z', '#7a35ad')
        if glider: s.glider(a*.33, b*.32, a/540)
    win(w*.09, h*.125, w*.42, h*.52, '#dfe4ff', text); win(w*.37, h*.235, w*.54, h*.56, '#eef1ff', pic)
    q, g = u * 4, u * 1.2; x = w/2 - 3*q - 3.5*g; y = h - q - 3*g; s.path(_rc(x, y, 6*q + 7*g, q + 2*g, q*.28 + g), '#8fb0ff')    # the Dock: one gap everywhere
    for i, c in enumerate(('#ff7a6b', '#ffc45e', '#3ddc97', '#2458e6', '#ff70bd', '#5a5fe0')): s.path(_rc(x + g + i*(q+g), y + g, q, q, q*.28), c)
    if w > 150:
        X = lambda i, t=.5: x + g + i*(q+g) + q*t; Y = y + g + q/2
        s.dot(X(0), Y, q*.24, '#fff'); s.path(_rc(X(1, .24), Y - q*.24, q*.52, q*.14, q*.05) + _rc(X(1, .24), Y - q*.02, q*.52, q*.09, q*.04) + _rc(X(1, .24), Y + q*.15, q*.36, q*.09, q*.04), '#fff')
        s.path(f'M{_n(X(2, .36), Y - q*.24)}L{_n(X(2, .76), Y)} {_n(X(2, .36), Y + q*.24)}Z', '#fff'); s.glider(X(3), Y - q*.03, q/290)
        s.path(_rc(X(4, .22), Y - q*.22, q*.56, q*.44, q*.1), '#fff'); s.line(f'M{_n(X(4, .3), Y - q*.12)}L{_n(X(4), Y + q*.04)} {_n(X(4, .7), Y - q*.12)}', '#ff70bd', _n(q*.07)); s.path(ci(round(X(5), 2), round(Y, 2), round(q*.27, 2)) + ci(round(X(5), 2), round(Y, 2), round(q*.12, 2)), '#fff', extra='fill-rule="evenodd"')
def laptop(s, x, y, w, rot=0, screen=None):
    """Open laptop from the front; (x, y) is the middle of the hinge."""
    h = w * .638; b = w * .018; e = w * .009; R = w * .034    # the picture is 16:10
    def f():
        lid = _rc(-w/2, -h, w, h + w*.004, (R, R, 0, 0))
        s.clip(lid, lambda: (s.path(f'M{_n(-w/2, -h)}H{_n(w/2)}V{_n(w*.01)}H{_n(-w/2)}Z', '#d5deff'), s.path(f'M{_n(w/2, -h)}L{_n(w/2-R, -h+R)}V{_n(w*.01)}H{_n(w/2)}Z', '#7884e6'))); s.path(_rc(-w/2+e, -h+e, w-2*e, h-e, (R-e, R-e, 0, 0)), INK)
        s.clip(_rc(-w/2+b, -h+b, w-2*b, h-2*b, (R-b, R-b, w*.006, w*.006)), lambda: s.g(f'translate({_n(-w/2+b, -h+b)})', lambda: (screen or (lambda a, c: desktop(s, a, c)))(w-2*b, h-2*b)))
        s.path(f'M{_n(-w*.055, -h+b-1)}H{_n(w*.055)}V{_n(-h+b+w*.011)}a{_n(w*.007, w*.007)} 0 0 1 {_n(-w*.007, w*.007)}H{_n(-w*.048)}a{_n(w*.007, w*.007)} 0 0 1 {_n(-w*.007, -w*.007)}Z', INK)
        # the deck, seen at a grazing angle, then the front edge with the scoop for a fingertip
        s.path(f'M{_n(-w*.5, 0)}H{_n(w*.5)}L{_n(w*.6, w*.024)}H{_n(-w*.6)}Z', '#aab6f6'); s.path(f'M{_n(-w*.41, w*.004)}H{_n(w*.41)}L{_n(w*.447, w*.014)}H{_n(-w*.447)}Z', '#5a63cc')
        s.clip(f'M{_n(-w*.6, w*.023)}H{_n(w*.6)}V{_n(w*.029)}Q{_n(w*.598, w*.05, w*.555, w*.05)}H{_n(-w*.555)}Q{_n(-w*.598, w*.05, -w*.6, w*.029)}Z', lambda: (
            s.path(f'M{_n(-w*.6, w*.02)}H{_n(w*.6)}V{_n(w*.05)}H{_n(-w*.6)}Z', '#8a94ea'), s.path(f'M{_n(-w*.6, w*.02)}H{_n(w*.6)}V{_n(w*.03)}Q{_n(w*.585, w*.04, w*.55, w*.04)}H{_n(-w*.55)}Q{_n(-w*.585, w*.04, -w*.6, w*.03)}Z', '#e6ebff')))
        s.path(f'M{_n(-w*.075, w*.023)}H{_n(w*.075)}Q{_n(w*.071, w*.034, w*.056, w*.034)}H{_n(-w*.056)}Q{_n(-w*.071, w*.034, -w*.075, w*.023)}Z', '#7480dc')
    return s.g(f'translate({x} {y}) rotate({rot})', f)
def pointer(s, x, y, k=1):
    """The macOS arrow, its tip at (x, y)."""
    return s.g(f'translate({x} {y}) scale({k})', lambda: (s.path('M-2-5.5 32.8 29.3H19L25.3 44.6 14.5 49.1 7.7 33-2 42.5Z', '#fff'), s.path('M1 1.7 25.6 26.3H14.5L21.3 42.5 15.8 44.8 8.7 27.9 1 35.3Z', INK)))
def mug(s, x, y, k=1, c='#ff7a6b', d='#c93d6b'):
    def f():
        for i, j, n, a in ((-13, -104, 58, .55), (12, -106, 74, .38)):
            e = lambda o: (i - 21 + o, j - n*.36); g = lambda o: (i + 21 + o, j - n*.64)
            s.path(f'M{i} {j}C{_n(*e(-6), *g(-6))} {i} {j-n}C{_n(*g(6), *e(6))} {i} {j}Z', '#fff', a)
        ring = 'M34-64H47C62-64 71-56 71-44C71-28 57-19 34-18'; s.line(ring, d, 14); s.g('translate(-1.2-1.8)', lambda: s.line(ring, _mix(c, d, .4), 8))
        body = 'M-44-84V-20Q-44-5-27-2Q0 2 27-2Q44-5 44-20V-84Z'
        s.solid(body, c, d, inner=lambda: s.path('M44-84H18C22-50 24-22 6 4H50V-84Z', d)); s.path('M-36-66V-24', 'none', 1, f'stroke="{_mix(c, "#ffffff", .45)}" stroke-width="5" stroke-linecap="round"')
        s.path(ci(0, -84, 44, 9), _mix(c, '#ffffff', .35)); s.path(ci(0, -83.5, 38.5, 6.8), d); s.clip(ci(0, -83.5, 38.5, 6.8), lambda: s.path(ci(0, -79, 36, 6.4), '#4a1a3c'))
    return s.g(f'translate({x} {y}) scale({k})', f)
def plant(s, x, y, k=1, pot=('#ffb05e', '#d9743f')):
    G = (('#1c9d86', '#157a78'), ('#3ddc97', '#1fae8b'), ('#5cecac', '#27bd91'))
    def leaf(x0, x1, y1, bow, wd, g):    # from the soil at x0 to a tip; the midrib arches up by `bow`, the half towards the light is lighter
        ax, ay = x0, -79; bow *= 1 if x1 < 0 else -1; dx, dy = x1 - ax, y1 - ay; n = math.hypot(dx, dy); nx, ny = -dy / n, dx / n
        P = lambda t, o: (ax + dx*t + nx*o, ay + dy*t + ny*o); m = lambda o1, o2: f'{_n(*P(.3, o1))} {_n(*P(.72, o2))}'; r = lambda o1, o2: f'{_n(*P(.72, o2))} {_n(*P(.3, o1))}'
        a, z = _n(ax, ay), _n(x1, y1); lo, hi = (bow*.7 - wd, bow - wd*.62), (bow*.7 + wd, bow + wd*.62); s.path(f'M{a}C{m(*lo)} {z}C{r(*hi)} {a}Z', G[g][0])
        s.path(f'M{a}C{m(*hi)} {z}C{r(bow*.7, bow)} {a}Z' if x1 > -50 else f'M{a}C{m(*lo)} {z}C{r(bow*.7, bow)} {a}Z', G[g][1])
    def f():
        rim = _mix(pot[0], '#ffffff', .38); s.path(ci(0, -92, 64, 10), _mix(*pot, .5)); s.path(ci(0, -90, 59, 8), '#4a2140')
        for q in ((-6, -62, -208, 14, 23, 0), (8, 74, -196, 16, 23, 0), (-6, -124, -108, 50, 18, 0), (6, 122, -100, 52, 18, 1), (0, 14, -234, -12, 26, 1), (-8, -110, -160, 26, 23, 1), (8, 116, -152, 28, 23, 2), (-6, -40, -178, 12, 25, 2), (6, 50, -172, 14, 24, 2)): leaf(*q)
        body = 'M-54-80L-43-11Q-42-4-34-3Q0 2 34-3Q42-4 43-11L54-80Z'
        s.solid(body, *pot, inner=lambda: (s.path('M56-80H22Q24-34 8 4H56Z', pot[1]), s.path('M-60-84H60V-68Q0-56-60-68Z', pot[1])))
        s.solid('M-64-93V-76Q-64-72-59-71Q0-62 59-71Q64-72 64-76V-93Q0-74-64-93Z', rim, inner=lambda: s.path('M28-90Q32-76 24-60H70V-96Z', _mix(*pot, .2)))
    return s.g(f'translate({x} {y}) scale({k})', f)
def finger(s, x, y, rot, k=1, L=300):
    """A fingertip at (x, y), the finger reaching away downwards before rotation."""
    def f():
        s.solid(f'M-32 26Q-34-22 0-24T32 26L40 {L}H-40Z', SKIN, SKIND, (-20, 0), SKINL, (6, 7)); s.path('M-17 16Q-19-13 0-14T17 16Q0 26-17 16Z', '#ffe0cc', .85)
    return s.g(f'translate({x} {y}) rotate({rot}) scale({k})', f)
