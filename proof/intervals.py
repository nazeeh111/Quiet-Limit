"""Closed real intervals with integer endpoints / S. No floating-point decisions."""
from fractions import Fraction
from math import isqrt
from functools import lru_cache

S = 10**20


def ceildiv(a, b):
    return -(-a // b)


class I:
    __slots__ = ('lo', 'hi')

    def __init__(self, low, high=None):
        self.lo = low
        self.hi = low if high is None else high
        if type(low) is not int or type(self.hi) is not int or low > self.hi:
            raise ValueError((low, high))

    def __add__(a, b):
        if isinstance(b, int):
            return I(a.lo+b*S, a.hi+b*S)
        return I(a.lo+b.lo, a.hi+b.hi)

    __radd__ = __add__

    def __neg__(a):
        return I(-a.hi, -a.lo)

    def __sub__(a, b):
        return a + (-b)

    def __rsub__(a, b):
        return -a+b

    def __mul__(a, b):
        if isinstance(b, int):
            return I(a.lo*b, a.hi*b) if b >= 0 else -a*(-b)
        if a.lo >= 0 and b.lo >= 0:
            return I(a.lo*b.lo//S, ceildiv(a.hi*b.hi, S))
        p = (a.lo*b.lo, a.hi*b.lo, a.lo*b.hi, a.hi*b.hi)
        return I(min(p)//S, ceildiv(max(p), S))

    __rmul__ = __mul__

    def __truediv__(a, b):
        if isinstance(b, int):
            if b <= 0:
                raise ValueError("nonpositive divisor")
            return I(a.lo//b, ceildiv(a.hi, b))
        if b.lo <= 0:
            raise ValueError("nonpositive denominator")
        return I(a.lo*S//(b.hi if a.lo >= 0 else b.lo),
                 ceildiv(a.hi*S, (b.lo if a.hi >= 0 else b.hi)))

    def sqrt(a):
        return I(isqrt(a.lo*S), isqrt(a.hi*S)+1)

    def split(a, count):
        pts = [a.lo+(a.hi-a.lo)*j//count for j in range(count+1)]
        return [I(l, h) for l, h in zip(pts, pts[1:])]

    def __repr__(a):
        return f'I({a.lo},{a.hi})'


def rational(x):
    return I(x.numerator*S//x.denominator, ceildiv(x.numerator*S, x.denominator))


def atan_inv(k):
    # Last two partial sums of a decreasing alternating series.
    p = sum(Fraction((-1)**j, (2*j+1)*k**(2*j+1)) for j in range(20))
    return I(rational(p).lo, rational(p+Fraction(1, 41*k**41)).hi)


PI = 16*atan_inv(5)-4*atan_inv(239)  # Machin identity
ONE = I(S)
RHO = ONE*1204/1000
MU = ONE*182/10**7
C = 343


def log5():
    # log 5 = 2 atanh(2/3). Majorize the positive tail by a geometric series.
    x = Fraction(2, 3)
    a = 2*sum(x**(2*j+1)/(2*j+1) for j in range(65))
    return I(rational(a).lo, rational(a+2*x**131/(131*(1-x*x))).hi)


def constants():
    base = 1000*C*log5()/(4*PI*PI)/1000
    wide = base*460/399
    full = wide*21/20
    return {'nominal': base, 'dilated_nominal': wide, 'fixed_budget': full}


def trig(x):
    """Enclose sin and cos at a single scaled argument in [0, 1.4]."""
    if not 0 <= x <= 14*S//10:
        raise ValueError("Taylor domain")
    t = I(x)
    a = t*t
    u, v = t, ONE
    sn, cs = u, v
    for j in range(1, 14):
        u = -u*a/((2*j)*(2*j+1))
        v = -v*a/((2*j-1)*(2*j))
        sn, cs = sn+u, cs+v
    # Terms j=13 are negative. Next positive terms bound each remainder.
    return I(sn.lo, (sn-u*a/(28*29)).hi), I(cs.lo, (cs-v*a/(27*28)).hi)


@lru_cache(maxsize=8192)
def cotpoint(x):
    sn, cs = trig(x)
    return cs/sn


def backing(f, h, wall):
    """Positive cavity reactance magnitude. h, wall in um and f in Hz."""
    theta = 2*PI*f*h/(C*10**6)
    cot = I(cotpoint(theta.hi).lo, cotpoint(theta.lo).hi)
    ratio = 1-wall/12000
    if ratio.lo <= 0 or cot.lo <= 0:
        raise ValueError("geometry outside domain")
    return cot/(ratio*ratio)


def component(xl, xh, yl, yh):
    """Exact extrema of x/(x^2+y^2), x,y nonnegative on a box, rounded out."""
    # Minimum at either x endpoint on the far side. Maximum at clipped y_min.
    s2 = S*S
    v = max(xl, min(xh, yl))
    return I(min(s2*xl//(xl*xl+yh*yh), s2*xh//(xh*xh+yh*yh)),
             ceildiv(s2*v, v*v+yl*yl))


def inverse(x, y):
    """Real and imaginary parts of 1/(x+i y), x>0."""
    if x.lo <= 0:
        raise ValueError("right half-plane required")
    if y.hi < 0:
        a, b = inverse(x, -y)
        return a, -b
    if y.lo < 0:
        a, b = inverse(x, I(0, y.hi))
        c, d = inverse(x, I(0, -y.lo))
        return I(min(a.lo, c.lo), max(a.hi, c.hi)), I(b.lo, -d.lo)
    return (component(x.lo, x.hi, y.lo, y.hi),
            -component(y.lo, y.hi, x.lo, x.hi))


def bore(f, diameter, length):
    """Single-hole array impedance times open fraction, normalized by rho*c.

    The power series used by the design search is deliberately absent.
    q_j = I_j(z)/(z I_{j-1}(z)), z^2=i*omega*rho*d^2/(4*mu).
    q_j has Re >= 0, Im <= 0, |q_j| <= 1/(2j). See paper for proof.
    Dimensions are micrometres.
    """
    d, t = diameter/10**6, length/10**6
    w = 2*PI*f
    k = w/C
    a = w*RHO*d*d/(4*MU)
    tail = I(0, ceildiv(S, 52))
    u, v = tail, -tail
    for j in range(25, 2, -1):
        u, v = inverse(2*j-a*v, a*u)
    edge = (w*MU/(2*RHO)).sqrt()/C
    resistance = 32*MU*t/(RHO*C*d*d) - 2*k*t*v + edge
    reactance = k*(t*(1+2*u)+85*d/100)+edge
    return resistance, reactance


def neck(f, diameter, length, n):
    """Tile-normalized impedance if all n*n holes have these dimensions."""
    r, x = bore(f, diameter, length)
    sigma = PI*diameter*diameter*(n*n)/(4*24000**2)
    return r/sigma, x/sigma


def um(a, b=None):
    return I(a*S, (a if b is None else b)*S)


def tile(i):
    if type(i) is not int or not 0 <= i < 110:
        raise ValueError("outside tool list")
    return 3+i//11, 300+50*(i % 11)


def offset(code, bit):
    if code == -1:
        return 0
    if not 0 <= code < 16:
        raise ValueError("invalid sign code")
    return 2*((code >> bit) & 1)-1


def at_tile(f, h, i, code):
    n, d = tile(i)
    r, x = neck(f, um(d+offset(code, 0)*10), um(1000+offset(code, 1)*25), n)
    b = backing(f, h+offset(code, 2)*200, um(800+offset(code, 3)*80))
    return inverse(r, x-b)


def display(a, places=8):
    """Outward decimal string. Only used to report results."""
    scale = 10**places
    def fmt(x):
        k, rem = divmod(abs(x), scale)
        return ('-' if x < 0 else '') + f'{k}.{rem:0{places}d}'
    return '['+fmt(a.lo*scale//S)+', '+fmt(ceildiv(a.hi*scale, S))+']'
