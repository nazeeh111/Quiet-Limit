"""Exact rejection of every member of a manufacturing catalogue.

A necessary direction test on the admittance disk is additive in the four
modules. A pair of modules can be removed only if it lacks a completion.
Every cut uses a frequency and errors in the requested set. Conditioning on
a common depth interval lets one rejection cover a continuum of depths.
"""
from bisect import bisect_right
from functools import lru_cache
from itertools import combinations_with_replacement, product
from math import isqrt
from .intervals import S, I, um, tile, offset, inverse, backing, neck

PAIRS = tuple(combinations_with_replacement(range(110), 2))


@lru_cache(maxsize=30000)
def neck_point(f, d, length):
    return neck(um(f), um(d), um(length), 1)


@lru_cache(maxsize=12000)
def cavity(f, l, h, code):
    return backing(um(f), um(l, h)+200*offset(code, 2), um(800+80*offset(code, 3)))


def evaluate(f, l, h, i, code):
    n, d = tile(i)
    r, x = neck_point(f, d+10*offset(code, 0), 1000+25*offset(code, 1))
    return inverse(r/(n*n), x/(n*n)-cavity(f, l, h, code))


def project(rect, a, b):
    x, y = rect
    return a*(x.lo if a >= 0 else x.hi)+b*(y.lo if b >= 0 else y.hi)


def cut(values, a, b):
    """A>=4/5 requires sum_i s_i <= cap, for integer normal (a,b)."""
    cap = 6*a*S+isqrt(20*(a*a+b*b)*S*S)
    scores = [max(project(p, a, b) for p in family) for family in values]
    return scores, cap


def frequencies(case):
    low, high = (475, 1050) if case == 'wide' else (500, 1000)
    return list(dict.fromkeys([low, high, 700, 600, 850, 775, 550, 650, 925,
                               825, 750, 575, 625, 675, 725, 800, 875, 900,
                               950, 525, 975, 615, 765, 810, 785, 620]))


def rows(case, l, h):
    # Cheap detuning witnesses first. Full corner sets are reserved for survivors.
    fs = frequencies(case)
    signs = (6, 9) if case == 'robust' else (-1,)
    v = {}
    for a, b, n in [(-1,0,9),(-2,1,5),(-2,-1,5),(-4,1,7),(-4,-1,7),
                    (-1,1,2),(-1,-1,2),(-1,0,21),(-8,1,17),(-8,-1,17),
                    (-3,1,12),(-3,-1,12),(-1,2,2),(-1,-2,2)]:
        for f in fs[:n]:
            if f not in v:
                v[f] = [[evaluate(f,l,h,i,k) for k in signs] for i in range(110)]
            yield cut(v[f], a, b)


def prune(pairs, cuts):
    """Propagate necessary pair sums. Each feasible quartet retains all pairs."""
    for _ in range(4):
        size = len(pairs)
        for s, cap in cuts:
            bound = cap-min(s[i]+s[j] for i, j in pairs)
            pairs = [(i,j) for i,j in pairs if s[i]+s[j] <= bound]
            if not pairs:
                return []
        if size == len(pairs):
            break
    return pairs


def combinations(pairs, cuts, stop=100):
    """Intersect bit sets of possible second pairs. Discard only strict violations.

    Unique ordering: represent every multiset by sorted a<=b<=c<=d.
    """
    n = len(pairs)
    if not n:
        return []
    # pairs are lexicographically sorted. Completion begins at (b,b) or later.
    mask = (1 << n)-1
    left = {k: mask ^ ((1 << bisect_right(pairs, (b,b-1)))-1)
            for k, (_,b) in enumerate(pairs)}
    for s, cap in cuts:
        sums = [s[i]+s[j] for i,j in pairs]
        order = sorted(range(n), key=sums.__getitem__)
        ordered = [sums[k] for k in order]
        prefix = [0]
        for k in order:
            prefix.append(prefix[-1] | (1 << k))
        kept = {}
        for k, m in left.items():
            m &= prefix[bisect_right(ordered, cap-sums[k])]
            if m:
                kept[k] = m
        left = kept
        if sum(m.bit_count() for m in left.values()) <= stop:
            break
    result = []
    for k, m in left.items():
        while m:
            bit = m & -m
            result.append(pairs[k]+pairs[bit.bit_length()-1])
            m -= bit
    return result


def screen(case, l, h):
    it = iter(rows(case, l, h))
    cuts = [next(it) for _ in range(19)]
    pairs = prune(PAIRS, cuts)
    if not pairs:
        return []
    def more():
        yield from cuts
        yield from it
    return combinations(pairs, more())


def outside(family):
    """If even the nearest point of this sum rectangle misses the disk."""
    xl = sum(z[0].lo for z in family)-6*S
    xh = sum(z[0].hi for z in family)-6*S
    yl = sum(z[1].lo for z in family)
    yh = sum(z[1].hi for z in family)
    return max(0,xl,-xh)**2+max(0,yl,-yh)**2 > 20*S*S


def narrow(case, l, h, candidates, fine=False):
    """Keep a quartet unless a verified, admissible adversary refutes it."""
    if not candidates:
        return []
    robust = case == 'robust'
    signs = (6,9) if robust else (-1,)
    fs = frequencies(case)
    if fine:
        fs = list(range(fs[0],fs[1]+1,2))
        signs = range(16) if robust else (-1,)
    for f in fs:
        data = {}
        def at(i):
            if i not in data:
                data[i] = [evaluate(f,l,h,i,j) for j in signs]
            return data[i]
        def fails(q):
            v = [at(i) for i in q]
            if len(signs) <= 2:
                return any(outside(z) for z in product(*v))
            # Only suggest witnesses with a tangent. Final test uses full enclosures.
            for a,b in ((-1,0),(-2,1),(-2,-1),(-1,1),(-1,-1)):
                for _ in range(3):
                    test = [max(choices, key=lambda z: project(z,a,b)) for choices in v]
                    if outside(test):
                        return True
                    a = sum(z[0].lo+z[0].hi for z in test)-12*S
                    b = sum(z[1].lo+z[1].hi for z in test)
            return False
        candidates = [q for q in candidates if not fails(q)]
        if not candidates:
            return []
    return candidates


def refine(case, l, h, candidates, unresolved, tol=1):
    candidates = narrow(case,l,h,candidates)
    if not candidates:
        return
    if h-l <= tol:
        if h-l <= 2:
            candidates = narrow(case,l,h,candidates,True)
        if candidates:
            unresolved.append((l,h,len(candidates),candidates[:5]))
        return
    mid = (l+h)//2
    refine(case,l,mid,candidates,unresolved,tol)
    refine(case,mid,h,candidates,unresolved,tol)


def ladder(case, l, h, step=1000, tol=10, verbose=False):
    """Check every real depth on [l,h] in um. Return inconclusive slabs, if any."""
    unresolved = []
    for k in range(l,h,step):
        end = min(k+step,h)
        candidates = screen(case,k,end)
        if verbose:
            print(case,k,end,len(candidates),flush=True)
        refine(case,k,end,candidates,unresolved,tol)
    return unresolved
