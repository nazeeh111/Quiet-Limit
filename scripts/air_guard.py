"""Guard for testing the reference result in a controlled atmosphere.

This is a supplemental check for a tighter as-built subset. The catalogue
and primary proof concern the larger manufacturing box at reference air.
"""
from fractions import Fraction as F
from proof.check import ROOT, load_case, require
from proof.intervals import I, S, tile, backing, neck, um
from proof.cover import bend, box, invert, hull, minkowski


def transfer():
    """Exact change of variables with c and alpha enclosed simultaneously."""
    amin, amax = F(1999, 2000), F(2001, 2000)
    cmin, cmax = F(34285,100), F(34315,100)
    require(500*343*amin/cmax >= F(999,2), 'lower mapped edge')
    require(1000*343*amax/cmin <= 1001, 'upper mapped edge')
    for a in (amin,amax):
        for sign in (-1,1):
            for val in (300,700):
                require(abs(a*(val+sign*9)-val)<=F(94,10), 'mapped diameter')
            require(abs(a*(1000+sign*22)-1000)<=F(226,10), 'mapped thickness')
            for val in (39442,40000):
                require(abs((val+sign*177)/a-val)<=198, 'mapped depth')


def qualifies(c, rho, mu):
    """Air intervals, expressed as pairs of positive rational bounds in SI units."""
    def interval(z):
        a,b=map(F,z)
        require(0<a<=b,'invalid air-property interval')
        return a,b
    (c1,c2),(r1,r2),(m1,m2)=map(interval,(c,rho,mu))
    ref=F('0.0000182')/(F('1.204')*343)
    return (F('342.85')<=c1<=c2<=F('343.15') and
            F('0.9995')**3 <= ref*r1*c1/m2 and
            ref*r2*c2/m1 <= F('1.0005')**3)


def transformed(f, depth, tools, nd, parts):
    # Diameter and face half-widths 9.4 and 22.6 um. The original curvature
    # bound is valid on the containing d +/-10, t +/-25 box. The new chords
    # are shorter, hence the original interpolation padding suffices.
    b=backing(f,um(depth-198,depth+198),um(728,872))
    p=[(0,0)]
    by_d={}
    for idx in tools:
        n,d=tile(idx)
        require(300<=d<=700 and 39442<=depth<=40000,'outside air guard geometry')
        if d not in by_d:
            outer=[]
            pad=bend(f,d,nd)
            for j in range(nd+1):
                D=um(d)+um(94)*(2*j-nd)/(10*nd)
                for sign in (-1,1):
                    t=um(1000)+um(226)*sign/10
                    x,y=neck(f,D,t,1)
                    outer+=box(I(x.lo-pad,x.hi+pad),I(y.lo-pad,y.hi+pad))
            by_d[d]=invert(invert(hull(outer),parts),parts)
        full=hull((x,y-n*n*z) for x,y in by_d[d] for z in (b.lo,b.hi))
        p=minkowski(p,[(x*n*n,y*n*n) for x,y in invert(full,parts)])
    return min(16*S*S*x//((4*S+x)**2+y*y) for x,y in p)


def verify_extensions():
    """Use together with proof.check, which covers the intervening closed band."""
    transfer()
    cases=load_case(ROOT/'data/designs.json')
    for name in ('robust','reserve'):
        h,tools=cases[name]
        threshold=800000 if name=='robust' else 810000
        for l,r in [(999*S//2,500*S),(1000*S,1001*S)]:
            stack=[(l,r,0)]
            floor,count=S,0
            while stack:
                a,b,j=stack.pop()
                require(j<=10,'inconclusive air extension')
                nd,parts=(3,32) if j<=2 else (6,64) if j<=5 else (12,96)
                result=transformed(I(a,b),h,tools,nd,parts)
                if result*10**6>=threshold*S:
                    floor=min(floor,result)
                    count+=1
                else:
                    mid=(a+b)//2
                    stack.extend([(a,mid,j+1),(mid,b,j+1)])
            print(name, 'from', F(l,S),'to', F(r,S),'Hz reference-equivalent',
                  count,'leaves',floor*10**6//S,'ppm lower',flush=True)


if __name__=='__main__':
    verify_extensions()
