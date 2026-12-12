"""Binary64 predictor. SI internally, drawing dimensions in micrometres."""
from cmath import sqrt as csqrt, tan as ctan
from functools import lru_cache
from math import pi, sqrt
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
C, RHO, MU = 343., 1.204, 1.82e-5


def designs():
    return json.loads((ROOT/'data/designs.json').read_text())['patterns']


@lru_cache(maxsize=100000)
def plate(f, count, diameter, length, edge='passive'):
    """Maa-type circular aperture. Use the J0/J2 series, 42 nonconstant terms."""
    d, t = diameter*1e-6, length*1e-6
    omega = 2*pi*f
    sigma = pi/4*(count*d/0.024)**2
    a = omega*RHO*d*d/(4*MU)
    if not 0 < a < 150 or not 0 < sigma < 1 or length <= 0:
        raise ValueError("outside the power-series study domain")
    term = j0 = 1+0j
    j2 = 0j
    for j in range(1,43):
        term *= (0.25j*a)/(j*j)
        j0 += term
        j2 -= term*j/(j+1)
    end = sqrt(omega*MU*RHO/2)
    if edge == 'passive':
        end *= 1+1j
    elif edge != 'maa':
        raise ValueError(edge)
    return (1j*omega*RHO*(-t*j0/j2+.85*d)+end)/(RHO*C*sigma)


def chamber(f, h, w, thermal=False):
    """Normalized cavity impedance, plus a separate sensitivity scenario."""
    opening = .024-2e-6*w
    ratio = (opening/.024)**2
    k = 2*pi*f/C
    if thermal:
        # First-order thin boundary layers on the four long sidewalls only.
        # This is an illustrative sensitivity, not the certified cavity law.
        delta = sqrt(2*MU/(2*pi*f*RHO))
        g = (1-1j)*2*delta/opening
        density = 1+g
        compliance = 1+.4*g/sqrt(.71)
    else:
        density = compliance = 1
    return -1j*csqrt(density/compliance)/(ratio*ctan(k*h*1e-6*csqrt(density*compliance)))


def tile_y(f, n, d, t, h, w, *, thermal=False, edge='passive'):
    return 1/(plate(f,n,d,t,edge)+chamber(f,h,w,thermal))


def geometry(pattern, codes=(-1,)*4, percent=100):
    """Four tile types. -1 means centered. For corners, low bit is diameter."""
    if len(codes)!=4 or not 0 <= percent <= 100:
        raise ValueError('four sign codes and in-box percentage required')
    for (n,d), code in zip(pattern['tiles'], codes):
        if not -1 <= code <= 15:
            raise ValueError(code)
        def change(radius, bit):
            if code == -1:
                return 0
            if radius*percent%100:
                raise ValueError('use a whole micrometre offset')
            return (1 if code & (1<<bit) else -1)*(radius*percent//100)
        yield (n, d+change(10,0), 1000+change(25,1),
               pattern['depth']+change(200,2), 800+change(80,3))


def response(f, tiles, **model):
    """Return normalized impedance, complex reflection and absorption."""
    y = sum(tile_y(f,*t,**model) for t in tiles)/len(tiles)
    r = (1-y)/(1+y)
    return 1/y, r, 1-abs(r)**2
