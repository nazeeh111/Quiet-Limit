"""Floating search for candidates. The independent exhaustive proof is authoritative.

Given one depth interval, lower support cuts on four additive tile admittances
are used as a coarse prefilter. A polytope over corners refines the frequency
score. Neither test is a continuous error certificate.
"""
from argparse import ArgumentParser
from itertools import product, combinations_with_replacement
from math import sin, cos, pi
from .model import tile_y, geometry

TOOLS = list(product(range(3,13), range(300,801,50)))


def hull(pts):
    pts = sorted(set(pts), key=lambda z:(z.real,z.imag))
    if len(pts)<3:
        return pts
    def chain(it):
        out = []
        for z in it:
            while len(out)>=2 and ((out[-1]-out[-2]).conjugate()*(z-out[-2])).imag <= 0:
                out.pop()
            out.append(z)
        return out[:-1]
    return chain(pts)+chain(reversed(pts))


def values(tool, depth, robust):
    p = dict(tiles=[tool]*4,depth=depth)
    return [next(geometry(p,[e]*4)) for e in (range(16) if robust else (-1,))]


def corner_floor(f, groups):
    """Finite corner score. A convex disk contains their hull iff all vertices pass."""
    poly = [0j]
    for group in groups:
        points = hull(tile_y(f,*tile) for tile in group)
        poly = hull(a+b for a in poly for b in points)
    return min(1-abs((4-z)/(4+z))**2 for z in poly)


def suggest(case, depth):
    """Screen using a box of half-spaces at a single proposed depth in um."""
    lo, hi = (475,1050) if case=='wide' else (500,1000)
    groups = [values(t,depth,case=='robust') for t in TOOLS]
    normals = [complex(cos(pi*i/16), sin(pi*i/16)) for i in range(32)]
    cuts = []
    for f in (lo,hi,600,700,800,900,550,650,750,850,950,625,775):
        data = [[tile_y(f,*t)-1.5 for t in g] for g in groups]
        for a in normals:
            cuts.append([max((z*a).real for z in group)-1.25**.5 for group in data])
    # Order by first endpoint. A completion cannot use a smaller index.
    cuts.sort(key=lambda row: -sum(min(1,x) for x in row))
    order = sorted(range(len(groups)),key=lambda i:cuts[0][i])
    bounds = []
    for row in cuts:
        b = [0]*len(order)
        end = float('inf')
        for j in reversed(order):
            end = min(end,row[j])
            b[j] = end
        bounds.append((row,b))
    pairs = []
    for j,a in enumerate(order):
        for k in range(j,len(order)):
            b = order[k]
            if all(r[a]+r[b]+2*bound[b] <= 1e-10 for r,bound in bounds):
                pairs.append((a,b,k))
    result = []
    for a,b,k in pairs:
        # Vector tests at sampled frequencies can only propose candidates.
        for pos in range(k,len(order)):
            c = order[pos]
            if any(r[a]+r[b]+r[c]+bound[c]>1e-10 for r,bound in bounds):
                continue
            for d in order[pos:]:
                if any(r[a]+r[b]+r[c]+r[d]>1e-10 for r,_ in bounds):
                    continue
                ids = sorted((a,b,c,d))
                gs = [groups[j] for j in ids]
                score = min(corner_floor(f,gs) for f in range(lo,hi+1,5))
                result.append((score,[TOOLS[j] for j in ids]))
    return sorted(result,reverse=True)


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('--case',choices=['nominal','wide','robust'], default='robust')
    p.add_argument('--start',type=int,default=39442)
    p.add_argument('--through',type=int)
    p.add_argument('--step',type=int,default=1)
    opt = p.parse_args()
    if opt.step<=0 or not 10000<=opt.start<=(opt.through or opt.start)<=60000:
        p.error('invalid depth sweep in micrometres')
    for h in range(opt.start,(opt.through or opt.start)+1,opt.step):
        r = suggest(opt.case,h)
        print(opt.case,h,len(r),r[:3],flush=True)
        if r and r[0][0]>=.8:
            break


if __name__=='__main__':
    main()
