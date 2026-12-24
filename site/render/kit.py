"""Drawing tools for the site's scenes. Every object is a chunky shape with a base colour, a hard-edged
shadow away from the light and a thin rim towards it. Light spreads in flat rings. 1600 x 1000."""
import math, random
W, H = 1600, 1000
# The cat's head, right half, from the crown round the ear and cheek to the nape: a point, then cubics.
# Rows: facing away; turned, the side the face shows on; turned, the other side; looking up.
CAT_HEAD = [[float(v) for v in t.split()] for t in (
    '0 -263 10 -263 18 -262 25 -259 33 -274 45 -289 55 -298 60 -302 65 -300 66 -294 72 -277 74 -262 72 -244 76 -234 79 -224 79 -213 79 -207 78 -202 77 -197 77 -191 80 -185 85 -179 79 -178 73 -179 68 -182 67 -177 68 -171 71 -165 62 -165 54 -167 48 -171 45 -161 39 -153 32 -149 27 -152 22 -156 19 -161 15 -153 8 -146 0 -142',
    '5 -263 13 -263 19 -262 24 -259 29 -274 38 -290 46 -298 50 -302 55 -300 56 -294 61 -279 64 -264 62 -248 69 -241 74 -231 80 -223 88 -218 90 -205 80 -198 76 -194 71 -190 66 -184 64 -182 61 -182 59 -184 59 -176 60 -171 63 -166 55 -165 48 -167 43 -171 40 -161 34 -153 27 -149 22 -152 17 -156 14 -161 10 -153 3 -146 -5 -142',
    '-5 -263 6 -263 14 -262 22 -259 30 -274 43 -289 54 -298 59 -302 64 -300 65 -294 71 -277 72 -262 69 -244 73 -234 76 -224 76 -213 76 -207 75 -202 74 -197 74 -191 77 -185 82 -179 76 -178 70 -179 65 -182 64 -177 65 -171 68 -165 60 -165 54 -167 49 -171 47 -161 42 -153 36 -149 31 -152 27 -156 24 -161 20 -153 13 -146 5 -142',
    '0 -274 19 -274 36 -269 49 -256 57 -262 68 -266 80 -265 86 -264 88 -260 86 -255 83 -244 80 -235 74 -227 78 -221 80 -213 80 -205 80 -200 79 -195 78 -191 78 -185 81 -179 86 -173 80 -172 74 -173 69 -176 68 -171 69 -165 72 -159 63 -159 55 -161 49 -165 46 -155 40 -147 33 -143 28 -146 23 -150 20 -155 16 -147 8 -140 0 -136')]
CAT_TAIL = {  # the middle of the tail as cubics, from inside the back to the tip
    'hang': (0, -40, -2, -10, -9, 18, -9, 46, -9, 80, -2, 101, 16, 101, 32, 101, 40, 86, 32, 72),
    'curl': (0, -34, 6, -14, 24, -2, 50, -2, 80, -2, 103, 1, 117, -14, 130, -29, 119, -52, 100, -47),
    'up': (0, -34, 6, -14, 24, -3, 50, -2, 98, 0, 117, -26, 111, -64, 106, -98, 92, -114, 98, -142, 104, -172, 142, -174, 143, -146)}
def _cubics(start, pts):
    """start, then triples of points, as a short relative path."""
    r = lambda v: round(v * 2) / 2; n = lambda a: ' '.join(f'{r(v):g}' for v in a).replace(' -', '-').replace('-0.', '-.').replace(' 0.', ' .'); x, y = map(r, start); v = []
    for i in range(0, len(pts), 6):
        p = [*map(r, pts[i:i+6])]; v += [q - (y if j % 2 else x) for j, q in enumerate(p)]; x, y = p[4:]
    return f'M{n(start)}c{n(v)}'
def _tube(c, w0, w1, n=7, rim=3.6, light=(.59, -.81)):
    """A tapering limb round a chain of cubics -> outline, shadow strips, rim strips. Both strips fade in from the root."""
    P = []
    for i in range(0, len(c) - 2, 6):
        for j in range(60 if i + 8 < len(c) else 61):
            t = j / 60; u = 1 - t; k = c[i:i+8]; d = [u*u*(k[q+2]-k[q])+2*u*t*(k[q+4]-k[q+2])+t*t*(k[q+6]-k[q+4]) for q in (0, 1)]; h = math.hypot(*d)
            P.append((*[u**3*k[q]+3*u*u*t*k[q+2]+3*u*t*t*k[q+4]+t**3*k[q+6] for q in (0, 1)], d[0]/h, d[1]/h))
    L = [0]  # knots are spread by length, denser where it bends
    for a, b in zip(P, P[1:]): L.append(L[-1] + math.dist(a[:2], b[:2]) + 25 * math.dist(a[2:], b[2:]))
    K = [P[min(range(len(P)), key=lambda i: abs(L[i] - L[-1]*j/(n-1)))] + (j/(n-1),) for j in range(n)]; e = K[-1]
    # the outline as knots: x, y, normal, way along, tangent
    loop = [(x, y, b, -a, t, a, b) for x, y, a, b, t in K] + [(e[0], e[1], e[2], e[3], 1, -e[3], e[2])] + [(x, y, -b, a, t, -a, -b) for x, y, a, b, t in K[::-1]]
    f = [a[2]*light[0]+a[3]*light[1] for a in loop]; W = [w0+(w1-w0)*a[4] for a in loop]; g = [min(1, max(0, 3.5*a[4]-.2)) for a in loop]
    edge = lambda q: [(a[0]+a[2]*(w-z), a[1]+a[3]*(w-z)) for a, w, z in zip(loop, W, q)]
    def run(p, ids):
        o = []; s = 1 if ids[1] > ids[0] else -1
        for a, b in zip(ids, ids[1:]):
            A, B = loop[a][5:], loop[b][5:]; th = math.acos(max(-1, min(1, A[0]*B[0]+A[1]*B[1]))); h = s*math.dist(p[a], p[b])*(1/3 if th < .01 else 2/3*math.tan(th/4)/math.sin(th/2))
            o += [p[a][0]+A[0]*h, p[a][1]+A[1]*h, p[b][0]-B[0]*h, p[b][1]-B[1]*h, *p[b]]
        return o
    O = edge([0]*len(loop))
    def strips(q):
        I = edge(q); r = []; m = len(loop) - 1
        for i in range(m+1):
            if q[i] > .4:
                if r and r[-1][-1] == i-1: r[-1].append(i)
                else: r.append([i])
        r = [[*range(max(0, z[0]-1), min(m, z[-1]+1)+1)] for z in r]; return ''.join(_cubics(O[z[0]], run(O, z) + run(I, z[::-1])) + 'z' for z in r if len(z) > 1)
    return _cubics(O[0], run(O, range(len(loop)))) + 'z', strips([.8*w*max(0, -v)**.8*k for v, w, k in zip(f, W, g)]), strips([rim*max(0, v)**.7*k for v, k in zip(f, g)])
class S:
    def __init__(s, seed=1): s.o = []; s.defs = []; s.n = 0; s.r = random.Random(seed)
    def id(s): s.n += 1; return f'i{s.n}'
    def add(s, *x): s.o.extend(x); return s
    def grad(s, stops, x1=0, y1=0, x2=0, y2=1, radial=None):
        i = s.id(); st = ''.join(f'<stop offset="{o}" stop-color="{c}"' + (f' stop-opacity="{a[0]}"' if a else '') + '/>' for o, c, *a in stops)
        s.defs.append(f'<radialGradient id="{i}" gradientUnits="userSpaceOnUse" cx="{radial[0]}" cy="{radial[1]}" r="{radial[2]}">{st}</radialGradient>' if radial else f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{st}</linearGradient>')
        return f'url(#{i})'
    def path(s, d, fill, op=1, extra=''): return s.add(f'<path d="{d}" fill="{fill}"' + (f' opacity="{op}"' if op != 1 else '') + f' {extra}/>')
    def line(s, d, c, w, op=1): return s.add(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"' + (f' opacity="{op}"' if op != 1 else '') + '/>')
    def solid(s, d, base, dark=None, k=(0, 0), rim=None, r=(0, 0), inner=None):
        """k: which way the lit area is pushed (towards the light). r: which way the shape is pushed off its rim (away from it)."""
        c = s.id(); s.defs.append(f'<clipPath id="{c}"><path d="{d}"/></clipPath>'); s.add(f'<g clip-path="url(#{c})">')
        s.path(d, dark or base)
        if dark: s.path(d, base, extra=f'transform="translate({k[0]} {k[1]})"')
        if inner: inner()
        if rim:
            m = s.id(); s.defs.append(f'<mask id="{m}" maskUnits="userSpaceOnUse" x="-2000" y="-2000" width="5000" height="5000"><path d="{d}" fill="#fff"/><path d="{d}" transform="translate({r[0]} {r[1]})" fill="#000"/></mask>')
            s.path(d, rim, extra=f'mask="url(#{m})"')
        return s.add('</g>')
    def clip(s, d, fn): c = s.id(); s.defs.append(f'<clipPath id="{c}"><path d="{d}"/></clipPath>'); s.add(f'<g clip-path="url(#{c})">'); fn(); return s.add('</g>')
    def g(s, t, fn): s.add(f'<g transform="{t}">'); fn(); return s.add('</g>')
    def dot(s, x, y, r, c, op=1): return s.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{c}"' + (f' opacity="{op:.2f}"' if op != 1 else '') + '/>')
    def rings(s, x, y, rs, c, op=.1, sx=1):
        for r in rs: s.add(f'<ellipse cx="{x}" cy="{y}" rx="{r*sx}" ry="{r}" fill="{c}" opacity="{op}"/>')
        return s
    def stars(s, n, x0=0, y0=0, x1=W, y1=H, cs=('#fff', '#ffd9a0', '#a8d8ff'), big=.12):
        for _ in range(n):
            x, y, c = s.r.uniform(x0, x1), s.r.uniform(y0, y1), s.r.choice(cs)
            if s.r.random() < big: q = s.r.uniform(6, 12); s.path(f'M{x:.0f} {y-q:.1f}Q{x:.0f} {y:.0f} {x+q:.1f} {y:.0f}Q{x:.0f} {y:.0f} {x:.0f} {y+q:.1f}Q{x:.0f} {y:.0f} {x-q:.1f} {y:.0f}Q{x:.0f} {y:.0f} {x:.0f} {y-q:.1f}', c)
            else: s.dot(x, y, s.r.uniform(1.2, 3.2), c, s.r.uniform(.4, 1))
        return s
    def glider(s, x, y, k=1, rot=0, a='#ffffff', b='#c9dcff', c='#5d7bff', d='#8fb0ff'):
        """A folded dart, nose at the upper right. Built in 3D (x across, y along the fold, z up) and projected
        with x = (69, 45), y = (131, -106), z = (6, -90): nose N, wing tips L and R, the two folds P and Q at the
        tail, a slit apart, and the keel's foot K. a far wing, b near wing, c inside of the keel, d outside."""
        N, L, R, P, Q, K = '100-60', '-104-4', '34 86', '-45 29', '-24 42', '-38 82'
        def f(): s.path(f'M{N}L{P} {K}Z', c); s.path(f'M{N}L{Q} {K}Z', d); s.path(f'M{N}L{L} {P}Z', a); s.path(f'M{N}L{Q} {R}Z', b)
        return s.g(f'translate({x} {y}) rotate({rot}) scale({k})', f)
    def trail(s, pts, c='#fff', n=14, r=5):
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = pts
        for i in range(n):
            t = i / (n - 1); q = 1 - t; x = q**3*x0+3*q*q*t*x1+3*q*t*t*x2+t**3*x3; y = q**3*y0+3*q*q*t*y1+3*q*t*t*y2+t**3*y3; s.dot(x, y, r * (.35 + .65 * t), c, .15 + .75 * t)
        return s
    def cat(s, x, y, k=1, flip=False, tail='hang', base='#3a1d73', dark='#220f4d', rim='#b69cff', look=0):
        """A cat sitting with its back to us, watching. (x, y): the middle of its seat. tail: hang (over an edge),
        curl or up (flat ground). look: -1 to 1 turns the head left or right, 'up' tilts it back."""
        mix = lambda a, b: [u+(v-u)*abs(look) for u, v in zip(a, b)]; H = CAT_HEAD; up = look == 'up'
        R, L = (H[3], H[3]) if up else (mix(H[0], H[1]), mix(H[0], H[2]))
        if not up and look < 0: R, L = L, R
        L = [v if i % 2 else -v for i, v in enumerate(L)]; (ex, ey), (nx, ny) = L[24:26], L[72:74]; top = min(R[1::2]); head = _cubics(R[:2], R[2:] + [v for i in range(len(L)-4, -1, -2) for v in L[i:i+2]]) + 'z'
        body = 'M34-185c16 17 20 37 23 57 4 24 28 40 28 78 0 24-7 42-21 49-16 6-44 4-64 4s-48 2-64-4c-14-7-21-25-21-49 0-38 24-54 28-78 3-20 7-40 23-57z'
        h, b = s.id(), s.id(); use = lambda i, c, t='': f'<use href="#{i}"{f' fill="{c}"' if c else ''}{t}/>'
        def form(i, d, shade, fall='', m=''):
            """The outline in the base colour, a rim where it sticks out from itself pushed off the light, then the shadows."""
            s.defs.append(f'<path id="{i}" d="{d}"/><clipPath id="{i}c">{use(i, 0)}</clipPath><mask id="{i}m"{m}>{use(i, "#fff")}<use href="#{i}" transform="translate(-3.2 4.4)"/></mask>')
            s.add(use(i, base), use(i, rim, f' mask="url(#{i}m)"'), f'<g clip-path="url(#{i}c)">{fall}<path d="{shade}"/></g>')
        def f():
            s.add(f'<ellipse cy="2" rx="90" ry="4.5" opacity=".45"/>')
            paw = 'M54 2v-16q8-6 21-5c14 1 21 10 20 17q-1 5-7 5z'
            if tail != 'up': s.path(paw, base).path('M75-19c14 1 21 10 20 17-3-8-9-13-20-17z', rim).add('<path d="M54 2L75-19Q88-12 81 3z"/>')  # else the tail hides it
            s.add('<path d="M-54 2v-16q-8-6-21-5c-14 1-21 10-20 17q1 5 7 5z"/>')
            form(b, body, 'M-90 9V-190H-30C-32-150-36-128-42-111C-64-92-72-46-48 9ZM30 9C18-26 28-66 58-92C41-64 36-30 45 9Z', use(h, 0, ' transform="translate(-6 13)"'))
            for d, c in zip(_tube(CAT_TAIL[tail], 13, 8), (base, dark, rim)): s.path(d, c)
            s.line('M-70-206q-20-5-36 0m36 9q-18 0-31 8M70-206q20-5 36 0m-36 9q18 0 31 8', rim, 2, .7)
            form(h, head, f'M-95{ey:.0f}H{ex:.0f}C{ex:.0f}{ey+30:.0f}-56-184{nx:.0f}{ny:.0f}V-130H-95z', m=f' height="{(R[43]-top)/(max(R[1::2])-top)+.1:.2f}"')  # no rim below the cheeks
        return s.g(f'translate({x} {y}) scale({-k if flip else k} {k})" fill="{dark}', f)  # what has no fill of its own is shadow
    def svg(s): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><defs>{"".join(s.defs)}</defs>{"".join(s.o)}</svg>'
def rr(x, y, w, h, r):
    a = (r,) * 4 if not isinstance(r, tuple) else r
    return f'M{x+a[0]} {y}H{x+w-a[1]}Q{x+w} {y} {x+w} {y+a[1]}V{y+h-a[2]}Q{x+w} {y+h} {x+w-a[2]} {y+h}H{x+a[3]}Q{x} {y+h} {x} {y+h-a[3]}V{y+a[0]}Q{x} {y} {x+a[0]} {y}Z'
def ci(x, y, r, ry=None): ry = ry or r; return f'M{x-r} {y}A{r} {ry} 0 1 1 {x+r} {y}A{r} {ry} 0 1 1 {x-r} {y}Z'
