"""Read back the fabrication kit. No imports from the generator."""
import csv
import json
import math
import struct
import argparse
from collections import Counter
from pathlib import Path
from .check import ROOT, load_case, require
from .intervals import tile, offset


def mesh(path, height, volume, euler):
    b = path.read_bytes()
    n, = struct.unpack_from('<I', b, 80)
    require(n and len(b)==84+50*n, f'bad binary STL {path}')
    verts, edges = set(), set()
    vol = 0.
    for row in struct.iter_unpack('<12fH', memoryview(b)[84:]):
        a, b, c = row[3:6],row[6:9],row[9:12]
        verts.update([a,b,c])
        x,y,z = (v-u for u,v in zip(a,b))
        X,Y,Z = (v-u for u,v in zip(a,c))
        norm = (y*Z-z*Y,z*X-x*Z,x*Y-y*X)
        require(sum(u*v for u,v in zip(row[:3],norm))>0,'normal or area')
        vol+=sum(u*v for u,v in zip(a,norm))/6
        for edge in ((a,b),(b,c),(c,a)):
            require(edge not in edges, 'duplicate directed edge')
            edges.add(edge)
    require(all((b,a) in edges for a,b in edges),'open or inconsistent edge')
    require(len(verts)-len(edges)//2+n==euler,'Euler characteristic or bore count')
    for i,size in enumerate([24,24,height]):
        axis = [v[i] for v in verts]
        require(min(axis)==0 and abs(max(axis)-size)<4e-6,'wrong exterior')
    require(abs(vol-volume)<.004, f'signed volume mismatch {path} {vol} vs {volume}')
    return verts


def check_dxf(path, points, d):
    s = path.read_text().splitlines()
    require(len(s)%2==0, 'DXF format')
    tags = list(zip(s[::2],s[1::2]))
    circles = []
    for i,v in enumerate(tags):
        if v==('0','CIRCLE'):
            row = dict(tags[i+1:i+6])
            require(abs(2*float(row['40'])-d)<1e-9,'wrong DXF diameter')
            circles.append((float(row['10']),float(row['20'])))
    require(len(circles)==len(points) and all(math.dist(a,b)<2e-9 for a,b in zip(circles,points)),
            'DXF center mismatch')


def read_rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def audit(path, case, condition='center', detailed=False):
    h, ids = load_case(ROOT/'data/designs.json')[case]
    expected = {'center':[-1]*4, 'low':[9]*4, 'high':[5,6,6,6], 'split':[6,6,9,9]}
    parts = {}
    for j,idx in enumerate(ids):
        n,d = tile(idx)
        code = expected[condition][j]
        parts['ABCD'[j]] = (n, d+8*offset(code,0), 1000+20*offset(code,1),
                           h+160*offset(code,2),800+64*offset(code,3))
    rows=read_rows(path/'layout.csv')
    require(len(rows)==16,'array count')
    scad = (path/'assembly.scad').read_text()
    for i,r in enumerate(rows):
        y,x = divmod(i,4)
        tag = 'ABCD'[2*(y%2)+x%2]
        n,d,t,H,w = parts[tag]
        require(r['part']==tag,'layout orientation')
        require([int(r[k]) for k in ('col','row','x_mm','y_mm','n','diameter_um','length_um',
                                       'depth_um','wall_um','floor_um','total_um')]==
                [x,y,24*x,24*y,n,d,t,H,w,h+3000-H-t,h+3000], 'wrong drawing dimensions')
        require(f'translate([{x*24},{y*24},0]) cell({n},{d/1000:.3f},{t/1000:.3f},'
                f'{H/1000:.3f},{w/1000:.3f});' in scad and
                f'total={(h+3000)/1000:.3f};' in scad,'assembly arguments')
    drill = read_rows(path/'drill.csv')
    count = Counter(r['part'] for r in drill)
    require(count=={k:v[0]**2 for k,v in parts.items()}, 'drill count')
    for tag,(n,d,t,H,w) in parts.items():
        points=[((x+.5)*24/n,(y+.5)*24/n) for y in range(n) for x in range(n)]
        for i,r in enumerate(r for r in drill if r['part']==tag):
            pos = (float(r['x_local_mm']),float(r['y_local_mm']))
            require(math.dist(pos,points[i])<2e-9 and int(r['hole'])==i+1,'tool path')
            require(int(r['diameter_um'])==d and int(r['through_um'])==t,'tool size')
        check_dxf(path/f'{tag}-drill.dxf',points,d/1000)
        ht=(h+3000-t)/1000
        vertices = mesh(path/f'{tag}-cup.stl',ht,24**2*ht-(24-2*w/1000)**2*H/1000,2)
        require(len(vertices)==16,'cup corner count')
        for w0,z in [(0,0),(0,ht),(w/1000,ht),(w/1000,ht-H/1000)]:
            for x in (w0,24-w0):
                for y in (w0,24-w0):
                    require(min(math.dist(v,(x,y,z)) for v in vertices)<4e-6,'cup shape')
        mesh(path/f'{tag}-blank.stl', t/1000,24**2*t/1000,2)
        if detailed:
            area = .5*48*math.sin(math.tau/48)*(d/2000)**2
            pts=mesh(path/f'{tag}-drilled.stl',t/1000,(24**2-area*n*n)*t/1000,2-2*n*n)
            bore = Counter()
            for x,y,z in pts:
                if z>0:
                    continue
                # Map each ring vertex to its nearest expected drill center.
                j=min(n-1,int(n*y/24))*n+min(n-1,int(n*x/24))
                if abs(math.dist((x,y),points[j])-d/2000)<3e-6:
                    bore[j]+=1
            require(bore==Counter({j:48 for j in range(n*n)}),'mesh bore radii')
    return 4*sum(count.values())


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'build/cad')
    p.add_argument('--detailed',action='store_true')
    p.add_argument('--all-variants',action='store_true')
    args=p.parse_args()
    for name in load_case(ROOT/'data/designs.json'):
        for variant in (['center','low','high','split'] if args.all_variants else ['center']):
            print(name,variant,audit(args.out/name/variant,name,variant,args.detailed),'holes OK')
