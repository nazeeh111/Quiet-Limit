"""Verify the design brief and reproduce the certificate with only Python integers."""
import argparse
from json import load
from pathlib import Path
from math import comb
from .intervals import I, S, um, at_tile, tile, constants, display, ONE
from .cover import cover
from .exclude import ladder

ROOT = Path(__file__).resolve().parents[1]
BAND = (500, 1000)
TRIALS = {
    # mode: (scope, last strictly rejected depth in micrometres, objective ppm)
    'nominal': (BAND, 31755, 800000),
    'wide': ((475,1050), 34797, 800000),
    'robust': (BAND, 39441, 800000),
    'reserve': (BAND, None, 810000)
}
# A small list of testable, physically in-box adversaries (bits d,t,h,w, LSB first).
WITNESSES = {
    'nominal': (500, [9]*4, 708000),
    'wide': (620, [6,6,9,9], 728000),
    'robust': (500, [9]*4, 800022),
    'reserve': (766, [6,6,6,9], 812100)
}


def require(value, message):
    if not value:
        raise ValueError(message)


def load_case(path):
    with open(path, encoding='utf-8') as source:
        doc = load(source)
    patterns = doc.pop('patterns')
    require(doc == dict(units='um', pitch=24000, side_count=4, face=1000, back=2000,
                        wall=800, tolerance=dict(diameter=10, face=25, depth=200, wall=80)),
            "wrong dimension or tolerance contract")
    require(patterns.keys()==TRIALS.keys(), "wrong comparison arms")
    catalogue = [list(tile(i)) for i in range(110)]
    result = {}
    for case in TRIALS:
        p = patterns[case]
        require(set(p)=={'depth','tiles'} and len(p['tiles'])==4, 'invalid design schema')
        require(all(type(a) is int for t in p['tiles'] for a in t), 'nonintegral tool')
        h = p['depth']
        require(type(h) is int and h == (40000 if case=='reserve' else TRIALS[case][1]+1),
                'the proposed upper bound must be one micrometre above the excluded region')
        result[case] = (h, [catalogue.index(t) for t in p['tiles']])
    return result


def point(tiles, h, f, codes):
    require(len(codes)==len(tiles)==4 and 500<=f<=1000, 'witness domain')
    vals = [at_tile(um(f), um(h), j, e) for j, e in zip(tiles, codes)]
    x = sum(v[0] for v in vals)/4
    y = sum(v[1] for v in vals)/4
    return 4*x/((1+x)*(1+x)+y*y)


def verify(path=ROOT/'data/designs.json', *, full=True, verbose=False):
    designs = load_case(path)
    for k, value in constants().items():
        print(k, display(value), 'mm compliance length', flush=True)
    premium = []
    for case,(h,tiles) in designs.items():
        band, last, target = TRIALS[case]
        robust = case in ('robust','reserve')
        result = cover(tiles,h,band,robust,target=target)
        require(result['lower_ppm']>=target, 'insufficient continuous lower bound')
        print(case, h+3000, 'um total', band, 'Hz', result, flush=True)
        f, signs, limit = WITNESSES[case]
        value = point(tiles,h,f,signs)
        require(value.hi*10**6<limit*S, 'unexpected witness value')
        print('  manufacturing stress test', f,'Hz', signs, display(value),flush=True)
        if last is not None and full:
            bad = ladder(case,10000,last,step=1000,tol=1,verbose=verbose)
            require(not bad, f'inconclusive depth slices {bad[:3]}')
            print('  all',comb(113,4),'multisets excluded on [10000,',last,'] um',flush=True)
        if case in ('nominal','robust'):
            premium.append((last+3000,h+3000))
    failure = point([8,45,77,89],39500,1000,[5,6,6,6])
    require(failure.hi*5 < 4*S, 'missed detuned case')
    print('39.500 mm cavity counterexample',display(failure),flush=True)
    if full:
        (nl,nh),(rl,rh) = premium
        print(f'Optimal premium strictly between {rl-nh} and {rh-nl} um')
        print('Percentage limits',display(100*ONE*(rl-nh)/nh),display(100*ONE*(rh-nl)/nl))
    print('PASS', 'continuous feasibility and catalogue exclusion' if full else
          'continuous feasibility only. Lower-bound enumeration omitted.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--feasibility-only', action='store_true')
    parser.add_argument('--verbose', action='store_true')
    parser.add_argument('--designs', type=Path, default=ROOT/'data/designs.json')
    opts = parser.parse_args()
    verify(opts.designs, full=not opts.feasibility_only, verbose=opts.verbose)
