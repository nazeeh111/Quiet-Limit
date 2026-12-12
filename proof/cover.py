"""Continuous frequency and error coverage by complex-plane polygons.

All vertices are integer pairs on the intervals.S lattice. No design-search
code or precomputed response is imported.
"""
from math import isqrt
from functools import lru_cache
from .intervals import S, I, um, ceildiv, tile, inverse, backing, neck, at_tile, PI, RHO, MU, C


def cross(o, a, b):
    return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])


def hull(points):
    """Monotone chain. Vertex order counterclockwise."""
    pts = sorted(set(points))
    if len(pts) <= 2:
        return pts

    def chain(seq):
        p = []
        for v in seq:
            while len(p) > 1 and cross(p[-2], p[-1], v) <= 0:
                p.pop()
            p.append(v)
        return p[:-1]

    return chain(pts)+chain(reversed(pts))


def box(x, y):
    return [(a, b) for a in (x.lo, x.hi) for b in (y.lo, y.hi)]


def start_low(p):
    k = min(range(len(p)), key=lambda j: (p[j][1], p[j][0]))
    return p[k:]+p[:k]


def before(a, b):
    # Polar order starting along the positive real axis.
    def lower(v):
        return v[1] < 0 or (v[1] == 0 and v[0] < 0)
    if lower(a) != lower(b):
        return not lower(a)
    return a[0]*b[1] >= b[0]*a[1]


def edges(p):
    return [(c-a, d-b) for (a, b), (c, d) in zip(p, p[1:]+p[:1])] if len(p)>1 else []


def minkowski(a, b):
    """Merge edge directions of two convex polygons, including segments."""
    a, b = start_low(a), start_low(b)
    x, y = a[0][0]+b[0][0], a[0][1]+b[0][1]
    out = [(x, y)]
    ea, eb = edges(a), edges(b)
    i = j = 0
    while i < len(ea) or j < len(eb):
        if j == len(eb) or (i < len(ea) and before(ea[i], eb[j])):
            dx, dy = ea[i]
            i += 1
        else:
            dx, dy = eb[j]
            j += 1
        x, y = x+dx, y+dy
        out.append((x, y))
    return hull(out)


def invert(p, parts):
    """Outer convex enclosure of reciprocal of a polygon in Re > 0.

    On [a,b] the error from interpolating 1/z is bounded by
    |a-b|^2/(4 min|z|^3). A linear projection attains its maximum
    on the boundary by the harmonic maximum principle.
    """
    if min(x for x, _ in p) <= 0:
        raise ArithmeticError("refine a polygon crossing the imaginary axis")
    if len(p) == 1:
        return hull(box(*inverse(I(p[0][0]), I(p[0][1]))))
    out = []
    for (x, y), (dx, dy) in zip(p, edges(p)):
        # Minimum squared distance of the unscaled parent segment to zero.
        sq = dx*dx+dy*dy
        dot = x*dx+y*dy
        if dot >= 0:
            m2 = x*x+y*y
        elif -dot >= sq:
            m2 = (x+dx)**2+(y+dy)**2
        else:
            m2 = (x*dy-y*dx)**2//sq
        # Subdivide longer edges. Interpolation and rounding both go out.
        m = isqrt(m2)
        count = max(1, ceildiv(isqrt(sq)*parts, m))
        err = ceildiv(S*S*sq, 4*m**3*count**2)
        for j in range(count+1):
            a, b = x*count+j*dx, y*count+j*dy
            den = a*a+b*b
            u = a*count*S*S//den
            v = -b*count*S*S//den
            out.extend([(u+r, v+s) for r in (-err, err+1) for s in (-err, err+1)])
    return hull(out)


def bend(f, d, nd):
    """Upper bound for error of linear interpolation in d, see curvature lemma."""
    x = um(d-10)/10**6
    t = um(1025)/10**6
    w = 2*PI*f
    sigma = PI*um(d-10)*um(d-10)/(4*24000**2)
    poiseuille = 32*MU*t/(RHO*C*x*x)
    edge_norm = (w*MU/RHO).sqrt()/C
    # After division by sigma all terms decrease with d.
    curv = (20*poiseuille + w*(14*t+170*x/100)/C + 6*edge_norm)/sigma
    return ceildiv(curv.hi*400, 8*(d-10)**2*nd**2)


@lru_cache(maxsize=1024)
def neck_set(fl, fh, d, nd, parts):
    """Convex outer set for effective array neck impedance before n^2 scaling.

    Each hole may have its own diameter and length. The impedance at fixed
    diameter is affine in length. Enclose the two endpoint curves, then take
    a convex hull. Parallel averaging happens *between* reciprocals.
    """
    f = I(fl, fh)
    r = []
    pad = bend(f, d, nd)
    for j in range(nd+1):
        dia = um(d-10)+um(20*j)/nd
        for t in (975, 1025):
            x, y = neck(f, dia, um(t), 1)
            r.extend(box(I(x.lo-pad, x.hi+pad), I(y.lo-pad, y.hi+pad)))
    return invert(invert(hull(r), parts), parts)


def tile_set(f, h, i, resolution):
    if not resolution:
        return hull(box(*at_tile(f, h, i, -1)))
    n, d = tile(i)
    nd, parts = resolution
    z = neck_set(f.lo, f.hi, d, nd, parts)
    b = backing(f, h+um(-200, 200), um(720, 880))
    shifted = [(x, y-n*n*offset) for x, y in z for offset in (b.lo, b.hi)]
    # y = n^2/(z - i n^2 b)
    return [(n*n*x, n*n*y) for x, y in invert(hull(shifted), parts)]


def enclosure(f, h, tiles, resolution):
    p = [(0, 0)]
    for i in tiles:
        p = minkowski(p, tile_set(f, h, i, resolution))
    # p is a hull for four times the panel admittance. Each superlevel
    # set of absorption is a disk. Test the vertices using integer division.
    return min(16*S*S*x//((4*S+x)**2+y*y) for x, y in p)


def cover(tiles, depth, band, robust, *, target=800000, trace=False):
    """depth in um. target in millionths. Return lower bound and tree stats."""
    if len(tiles)!=4 or band[0] >= band[1] or not 0 < target <= 10**6:
        raise ValueError("malformed design or band")
    for i in tiles:
        tile(i)
    h = um(depth)
    stack = [(*[v*S for v in band], 0)]
    minimum, peak, counts = S, 0, {}
    while stack:
        l, r, level = stack.pop()
        peak = max(peak, level)
        if level > 22:
            raise ArithmeticError(f"uncertified interval {l}/{S} to {r}/{S}")
        f = I(l, r)
        width = r-l
        if robust and width > 8*S:
            ok = False
        else:
            resolution = None
            if robust:
                resolution = ((1, 12) if width > 3*S else
                              (2, 16) if width > S else
                              (3, 24) if width > S//4 else
                              (4, 40) if width > S//16 else
                              (8, 64) if width > S//64 else
                              (16, 128) if width > S//256 else
                              (32, 256) if width > S//1024 else (48, 384))
            try:
                value = enclosure(f, h, tiles, resolution)
                ok = value*10**6 >= target*S
            except ArithmeticError:
                ok = False
        if ok:
            minimum = min(minimum, value)
            counts[level] = counts.get(level, 0)+1
            if trace:
                print(l, r, value, level, flush=True)
        else:
            m = (l+r)//2
            stack.extend([(m, r, level+1), (l, m, level+1)])
    return {'lower_ppm': minimum*10**6//S, 'leaves': sum(counts.values()),
            'max_level': peak, 'levels': counts}
