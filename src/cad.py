"""Generate 96 mm assemblies, dimensioned DXFs, drill files and watertight STLs.

Run as python3 -m src.cad. All STLs are binary, local coordinates in mm.
The drilled mesh is for fit review. Use the analytic drill data for bore size.
"""
import argparse
import csv
import json
import math
from pathlib import Path
from struct import pack
from .model import designs, geometry, ROOT

SEGMENTS = 48
PITCH = 24


def variants():
    return json.loads((ROOT/'data/variants.json').read_text())


def parts(case, condition):
    spec = designs()[case]
    var = variants()[condition]
    return list(geometry(spec,var.get('codes',[-1]*4),var['percent']))


def square(w, z):
    return [(w,w,z), (24-w,w,z), (24-w,24-w,z), (w,24-w,z)]


def quad(a,b,c,d):
    yield a,b,c
    yield a,c,d


def rim(a,b):
    for j in range(len(a)):
        k = (j+1)%len(a)
        yield from quad(a[j],a[k],b[k],b[j])


def cup(H, h, w):
    """Open-top pocket with integral rigid floor, mm."""
    lo, top = square(0,0),square(0,H)
    lip, bottom = square(w,H),square(w,H-h)
    yield from quad(*reversed(lo))
    yield from rim(lo,top)
    yield from rim(top,lip)
    yield from rim(lip,bottom)
    yield from quad(*bottom)


def blank(t):
    lo,hi = square(0,0),square(0,t)
    yield from quad(*reversed(lo))
    yield from rim(lo,hi)
    yield from quad(*hi)


def centers(n):
    for j in range(n):
        for i in range(n):
            yield ((2*i+1)*12/n,(2*j+1)*12/n)


def perforated(n,d,t):
    """Join annuli to pitch squares. Eliminate internal sidewalls by construction."""
    for cx,cy in centers(n):
        outer, inner = [],[]
        for j in range(SEGMENTS):
            theta = -math.pi/4+math.tau*j/SEGMENTS
            x,y = math.cos(theta), math.sin(theta)
            dist = (12/n)/max(abs(x),abs(y))
            outer.append((round(cx+dist*x,8)+0.,round(cy+dist*y,8)+0.,t))
            inner.append((round(cx+d*x/2,8),round(cy+d*y/2,8),t))
        back = [(x,y,0) for x,y,_ in outer]
        bore = [(x,y,0) for x,y,_ in inner]
        yield from rim(outer,inner)
        yield from rim(bore,back)
        yield from rim(inner,bore)
        for j,(x,y,_) in enumerate(outer):
            k = (j+1)%SEGMENTS
            a,b,_ = outer[k]
            if (x==a and x in (0,24)) or (y==b and y in (0,24)):
                yield from quad(back[j],back[k],outer[k],outer[j])


def write_stl(path, triangles):
    with path.open('wb') as f:
        f.write(b'mm | +z toward incident face'.ljust(80,b' ')+pack('<I',0))
        total = 0
        for a,b,c in triangles:
            x,y,z = (q-p for p,q in zip(a,b))
            u,v,w = (q-p for p,q in zip(a,c))
            n = (y*w-z*v,z*u-x*w,x*v-y*u)
            length = math.hypot(*n)
            f.write(pack('<12fH',*(q/length for q in n),*a,*b,*c,0))
            total+=1
        f.seek(80)
        f.write(pack('<I',total))


def write_dxf(path, n, d):
    """Millimetre coordinates. Analytic circles, full drill diameters."""
    rows = []
    def record(*pairs):
        for k,v in pairs:
            rows.extend((str(k),str(v)))
    record((0,'SECTION'),(2,'HEADER'),(9,'$ACADVER'),(1,'AC1015'),(9,'$INSUNITS'),
           (70,4),(0,'ENDSEC'),(0,'SECTION'),(2,'ENTITIES'))
    outline = square(0,0)
    for (x,y,z),(a,b,c) in zip(outline,outline[1:]+outline[:1]):
        record((0,'LINE'),(8,'CUT'),(10,x),(20,y),(30,z),(11,a),(21,b),(31,c))
    for x,y in centers(n):
        record((0,'CIRCLE'),(8,'BORES'),(10,f'{x:.9f}'),(20,f'{y:.9f}'),(30,0),
               (40,f'{d/2:.6f}'))
    record((0,'ENDSEC'),(0,'EOF'))
    path.write_text('\n'.join(rows)+'\n',encoding='ascii')


def panel(destination, tiles, total, detailed=False):
    """Write a kit identified only by its destination, without condition labels."""
    out = Path(destination)
    out.mkdir(parents=True,exist_ok=True)
    scad = ['// Units mm. Back at z=0. The front face is the positive z side.',
            '$fn=96;',f'total={total/1000:.3f};',
            '''module cell(n,d,t,h,w) {
  ht=total-t;
  color([0.77,0.80,0.83]) difference() {
    cube([24,24,ht]);
    translate([w,w,ht-h]) cube([24-2*w,24-2*w,h+0.01]);
  }
  color([0.28,0.50,0.56]) translate([0,0,ht]) difference() {
    cube([24,24,t]);
    for (u=[0:n-1],v=[0:n-1])
      translate([24*(u+0.5)/n,24*(v+0.5)/n,-0.01]) cylinder(d=d,h=t+0.02);
  }
}''']
    with (out/'layout.csv').open('w',newline='') as layout, (out/'drill.csv').open('w',newline='') as drill:
        lw = csv.writer(layout,lineterminator='\n')
        dw = csv.writer(drill,lineterminator='\n')
        lw.writerow('col row part x_mm y_mm n diameter_um length_um depth_um wall_um floor_um total_um'.split())
        dw.writerow('part hole x_local_mm y_local_mm diameter_um through_um'.split())
        for j,(n,d,t,h,w) in enumerate(tiles):
            if total-h-t < 1700 or t < 975 or w<720 or not 3<=n<=12:
                raise ValueError('invalid stock')
            tag = 'ABCD'[j]
            for idx,(x,y) in enumerate(centers(n)):
                if min(x,y,24-x,24-y) <= (w+d/2)/1000:
                    raise ValueError('bore crosses wall')
                dw.writerow([tag,idx+1,f'{x:.9f}',f'{y:.9f}',d,t])
            write_dxf(out/f'{tag}-drill.dxf',n,d/1000)
            write_stl(out/f'{tag}-cup.stl',cup((total-t)/1000,h/1000,w/1000))
            write_stl(out/f'{tag}-blank.stl',blank(t/1000))
            if detailed:
                write_stl(out/f'{tag}-drilled.stl',perforated(n,d/1000,t/1000))
        for row in range(4):
            for col in range(4):
                j = (row%2)*2+col%2
                n,d,t,h,w = tiles[j]
                lw.writerow([col,row,'ABCD'[j],24*col,24*row,n,d,t,h,w,total-h-t,total])
                scad.append(f'translate([{24*col},{24*row},0]) cell({n},{d/1000:.3f},'
                            f'{t/1000:.3f},{h/1000:.3f},{w/1000:.3f});')
    (out/'assembly.scad').write_text('\n'.join(scad)+'\n',encoding='ascii')


def generate(out, detailed=False, all_variants=False):
    for case,p in designs().items():
        for cond in (variants() if all_variants else ('center',)):
            panel(out/case/cond,parts(case,cond),p['depth']+3000,detailed)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'build/cad')
    p.add_argument('--detailed',action='store_true')
    p.add_argument('--all-variants',action='store_true')
    args=p.parse_args()
    generate(args.out,args.detailed,args.all_variants)
