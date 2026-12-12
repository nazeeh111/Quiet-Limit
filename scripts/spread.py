"""Rigorous lower bound on the log-spectrum distance for one adversary pair.

Run from the project root as python3 -m scripts.spread. This supplements the
frozen certificate and never changes a pretest response or decision.
"""
from proof.intervals import I, ONE, S, PI, um, at_tile, display, constants, C
from proof.check import ROOT, load_case


def square(a):
    return I(0 if a.lo <= 0 <= a.hi else min(a.lo*a.lo,a.hi*a.hi)//S,
             (max(a.lo*a.lo,a.hi*a.hi)+S-1)//S)


def reflectance(f,h,tiles,e):
    boxes = [at_tile(f,um(h),j,e) for j in tiles]
    x,y = [sum(v[i] for v in boxes)/4 for i in (0,1)]
    return (square(1-x)+square(y))/(square(1+x)+square(y))


def lower_log_gap(x,y):
    lo,hi=sorted([x,y],key=lambda t:t.lo)
    if lo.hi>=hi.lo:
        return I(0)
    z=I(hi.lo-lo.hi)/I(hi.lo+lo.hi)
    term=z
    result=z
    for k in range(3,20,2):
        term=term*z*z
        result=result+term/k
    return 2*result


def evaluate(step_hz=1):
    if type(step_hz) is not int or step_hz<=0 or 500%step_hz:
        raise ValueError('step must divide the band')
    h,tiles=load_case(ROOT/'data/designs.json')['robust']
    total=I(0)
    for left in range(500,1000,step_hz):
        f=um(left,left+step_hz)
        x,y=(reflectance(f,h,tiles,j) for j in (6,9))
        total+=lower_log_gap(x,y)*(ONE/left-ONE/(left+step_hz))
    D=total*(C*1000)/(4*PI*PI)
    bound = constants()['nominal']+D/2
    # Only LOWER endpoints are bounds on the continuum quantities.
    print('step Hz',step_hz,'log distance >',D.lo*10**6//S,'nm, mean compliance length >',
          bound.lo*10**6//S,'nm')
    return D.lo,bound.lo


if __name__=='__main__':
    evaluate(5)
    evaluate(1)
