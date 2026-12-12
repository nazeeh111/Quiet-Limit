"""Non-certified model sensitivity using boundary layers and duct modes."""
import argparse
import csv
from functools import lru_cache
from math import pi, sqrt, cos, sin
from pathlib import Path
from .model import ROOT, C, designs, tile_y, response
from .cad import parts

SIDE = .096


def solve(a):
    """Complex Gaussian elimination with partial pivoting on an augmented matrix."""
    n=len(a)
    for i in range(n):
        pivot=max(range(i,n),key=lambda j:abs(a[j][i]))
        a[i],a[pivot]=a[pivot],a[i]
        for j in range(i+1,n):
            r=a[j][i]/a[i][i]
            for m in range(i+1,n+1):
                a[j][m]-=r*a[i][m]
    ans=[0j]*n
    for i in reversed(range(n)):
        ans[i]=(a[i][-1]-sum(a[i][j]*ans[j] for j in range(i+1,n)))/a[i][i]
    return ans


def average_mode(m,i):
    if m==0:
        return 1.
    a=pi*m/8
    return sqrt(2)*cos((2*i+1)*a)*sin(a)/a


@lru_cache(maxsize=None)
def project(order):
    # Precompute P_(m,n) P_(m,n)^T / 16 by squared transverse frequency.
    # Symmetric entries depend only on pair distance and reflected sums.
    basis=[[average_mode(m,i) for i in range(4)] for m in range(order+1)]
    groups = {}
    for m in range(order+1):
        for n in range(order+1):
            if m+n==0:
                continue
            k=m*m+n*n
            q=[basis[m][i%4]*basis[n][i//4] for i in range(16)]
            v=groups.setdefault(k,[0.]*136)
            pos=0
            for i in range(16):
                for j in range(i+1):
                    v[pos]+=q[i]*q[j]/16
                    pos+=1
    return [(k*(pi/SIDE)**2,v) for k,v in groups.items()]


@lru_cache(maxsize=600)
def loading(f,order):
    """Tile-constant Galerkin approximation for the evanescent entrance field."""
    k=2*pi*f/C
    if k>=pi/SIDE:
        raise ValueError('higher propagating mode')
    sums=[0.]*136
    for cutoff,v in project(order):
        ratio=k/sqrt(cutoff-k*k)
        for i,z in enumerate(v):
            sums[i]+=ratio*z
    return [[1j*sums[max(i,j)*(max(i,j)+1)//2+min(i,j)] for j in range(16)]
            for i in range(16)]


def coupled(f,tiles,order=16,**model):
    m=loading(f,order)
    z=[1/tile_y(f,*t,**model) for t in tiles]
    matrix=[]
    for i in range(16):
        row=m[i].copy()+[1.]
        row[i]+=z[(i%2)+2*((i//4)%2)]
        matrix.append(row)
    u=solve(matrix)
    y=sum(u)/16
    return 1-abs((1-y)/(1+y))**2


def generate(out):
    out.mkdir(parents=True,exist_ok=True)
    with (out/'sensitivity.csv').open('w',newline='') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow('design variant f_hz base resistive_edge side_layers modes8 modes16 modes32 modes32_layers'.split())
        # Truncation and model changes are separate from manufacturing variation.
        for case in designs():
            for variant in ('center','low','high','split'):
                tiles=parts(case,variant)
                rows=[]
                for f in range(500,1001,5):
                    a=[response(f,tiles)[-1],response(f,tiles,edge='maa')[-1],
                       response(f,tiles,thermal=True)[-1],
                       *[coupled(f,tiles,order) for order in (8,16,32)],
                       coupled(f,tiles,32,thermal=True)]
                    w.writerow([case,variant,f]+[f'{x:.8f}' for x in a])
                    rows.append(a)
                print(case,variant,[round(min(column),6) for column in zip(*rows)],
                      '16/32 max difference',round(max(abs(r[-2]-r[-3]) for r in rows),7),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'build/prediction')
    generate(p.parse_args().out)
