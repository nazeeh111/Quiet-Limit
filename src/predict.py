"""Frozen, floating-point pretest predictions. No measured data."""
import argparse
import csv
from math import log, pi
from pathlib import Path
from .model import ROOT, designs, response, C
from .cad import variants, parts


def shape(tile):
    """Bracket a main peak on 1 Hz bins. Golden refinement, bisection for FWHM."""
    def value(f):
        return response(f,[tile])[-1]
    grid = range(100,2601)
    y = [value(f) for f in grid]
    idx = y.index(max(y))
    a,b = grid[idx]-1.,grid[idx]+1.
    for _ in range(56):
        l,r = a+(b-a)*.38196601125,b-(b-a)*.38196601125
        if value(l)>value(r):
            b=r
        else:
            a=l
    peak=(a+b)/2
    height=value(peak)
    def half(i,step):
        while 0<=i<len(y) and y[i]>height/2:
            i+=step
        if not 0<=i<len(y):
            raise ArithmeticError('unbracketed half height')
        off,on = grid[i],grid[i-step]
        for _ in range(45):
            m=(on+off)/2
            if value(m)>height/2:
                on=m
            else:
                off=m
        return (on+off)/2
    left,right = half(idx,-1),half(idx,1)
    return peak,height,left,right,right-left


def partial_integral(tiles, spacing):
    """500-1000 Hz contribution to the compliance length in mm. No tail fit."""
    count=round(500/spacing)
    def integrand(f):
        ref=response(f,tiles)[1]
        return -2*log(abs(ref))*C*1000/(4*pi*pi*f*f)
    values=[integrand(500+500*i/count) for i in range(count+1)]
    return (sum(values)-.5*(values[0]+values[-1]))*500/count


def generate(out):
    out.mkdir(parents=True,exist_ok=True)
    with (out/'predictions.csv').open('w',newline='') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow('design variant f_hz z_re z_im reflection_re reflection_im absorption'.split())
        for case in designs():
            for variant in variants():
                tiles = parts(case,variant)
                low=(2.,)
                for f in range(500,1001):
                    z,r,a = response(f,tiles)
                    w.writerow([case,variant,f]+[f'{v:.9f}' for v in (z.real,z.imag,r.real,r.imag,a)])
                    low=min(low,(a,f))
                print(case,variant,'grid minimum',f'{low[0]:.8f}',low[1],'Hz')
    with (out/'shape.csv').open('w',newline='') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(['tile','diameter_bias_um','peak_hz','peak_A','left_hz','right_hz','FWHM_hz'])
        for i,(n,d,t,h,b) in enumerate(parts('robust','center')):
            for shift in (0,-10):
                w.writerow(['ABCD'[i],shift]+[f'{v:.8f}' for v in shape((n,d+shift,t,h,b))])
    with (out/'integrals.csv').open('w',newline='') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(['case','step_hz','in_band_mm'])
        for case in designs():
            for step in (2.,1.,.5,.25):
                w.writerow([case,step,f"{partial_integral(parts(case,'center'),step):.9f}"])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'build/prediction')
    generate(p.parse_args().out)
