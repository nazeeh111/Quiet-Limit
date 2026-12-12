"""Discriminating tests supplement, but never replace, the full proof."""
import cmath
import csv
from fractions import Fraction
import itertools
import json
import math
from pathlib import Path
import random
import tempfile
import unittest

from lab import reduce
from scripts.air_guard import qualifies, transfer
from proof.cad import audit
from proof.check import load_case, point, ROOT
from proof.cover import hull, invert, minkowski, cover, tile_set, cross
from proof.exclude import prune, combinations, outside
from proof.intervals import PI, S, I, constants, um, rational, log5, at_tile, tile, inverse
from src import cad, model, stress


def inside(poly,point):
    return all(cross(a,b,point)>=0 for a,b in zip(poly,poly[1:]+poly[:1]))


class Arithmetic(unittest.TestCase):
    def test_known_constants(self):
        self.assertLessEqual(PI.lo,314159265358979323846)
        self.assertGreaterEqual(PI.hi,314159265358979323847)
        self.assertLessEqual(log5().lo,160943791243410037460)
        self.assertGreaterEqual(log5().hi,160943791243410037461)
        for x,expect in zip(constants().values(),[13.9832657300825,16.12105823518,16.92711114694]):
            self.assertAlmostEqual(x.lo/S,expect,places=10)
            self.assertLess(x.hi-x.lo,10000)

    def test_inverse_signed_rectangles(self):
        for l,r in [(-7,-2),(-4,0),(-2,8),(0,1),(2,8)]:
            u,v=inverse(um(1,4),um(l,r))
            for i,j in itertools.product(range(1,5), range(l,r+1)):
                for b,k in ((u,i),(v,-j)):
                    exact=Fraction(k*S,i*i+j*j)
                    self.assertLessEqual(b.lo,exact)
                    self.assertLessEqual(exact,b.hi)

    def test_power_series_independence(self):
        for f, idx, code in itertools.product((475,500,713,1000,1050),(0,8,39,77,89,109),(-1,0,5,6,9,15)):
            n,d=tile(idx)
            p={'depth':39442,'tiles':[(n,d)]*4}
            val=model.tile_y(f,*next(model.geometry(p,[code]*4)))
            for a,b in zip(at_tile(um(f),um(39442),idx,code),(val.real,val.imag)):
                # Nonrigorous cross-implementation agreement at selected points.
                self.assertLess(abs((a.lo+a.hi)/(2*S)-b),3e-12)

    def test_geometry_operations(self):
        rng=random.Random(982)
        for _ in range(80):
            a,b=[hull([(rng.randrange(1,20),rng.randrange(-10,10)) for _ in range(10)])
                 for _ in range(2)]
            self.assertEqual(minkowski(a,b),hull((x+u,y+v) for x,y in a for u,v in b))
        p=[(S,-S),(3*S,-S),(3*S,2*S),(S,2*S)]
        image=invert(p,15)
        for i,j in itertools.product(range(20,61),range(-20,41)):
            pt=(Fraction(20*i*S,i*i+j*j),Fraction(-20*j*S,i*i+j*j))
            self.assertTrue(inside(image,pt))

    def test_parallel_mixed_bores(self):
        rng=random.Random(96)
        for f,idx in itertools.product([500,629,1000],[8,45,77,89]):
            n,d=tile(idx)
            poly=tile_set(um(f),um(39442),idx,(3,24))
            for _ in range(6):
                u=sum(1/model.plate(f,n,d+rng.uniform(-10,10),1000+rng.uniform(-25,25))
                      for i in range(n*n))/(n*n)
                z=model.chamber(f,39442+rng.uniform(-200,200),800+rng.uniform(-80,80))
                y=1/(1/u+z)
                self.assertTrue(inside(poly,(int(y.real*S),int(y.imag*S))))

    def test_screen_agrees_with_small_bruteforce(self):
        rng=random.Random(71)
        for _ in range(120):
            cuts=[([rng.randint(-8,8) for _ in range(6)],rng.randrange(-8,20)) for j in range(5)]
            expected={q for q in itertools.combinations_with_replacement(range(6),4)
                      if all(sum(s[i] for i in q)<=t for s,t in cuts)}
            pairs=list(itertools.combinations_with_replacement(range(6),2))
            actual=set(combinations(prune(pairs,cuts),cuts,stop=0))
            self.assertEqual(expected,actual)

    def test_nominal_is_not_a_box_pass(self):
        specs=load_case(ROOT/'data/designs.json')
        h,pat=specs['wide']
        self.assertLess(point(pat,h,620,[6,6,9,9]).hi/S,.728)
        self.assertLess(point(specs['robust'][1],39500,1000,[5,6,6,6]).hi/S,.8)
        for name,f,code in [('nominal',500,-1),('wide',475,-1),('robust',500,9)]:
            h,pat=specs[name]
            # The widened arm has a separate domain outside that of box witnesses.
            current = [at_tile(um(f),um(h),i,code) for i in pat]
            previous = [at_tile(um(f),um(h-1),i,code) for i in pat]
            self.assertFalse(outside(current))
            self.assertTrue(outside(previous))

    def test_reject_modified_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'bad.json'
            doc=json.loads((ROOT/'data/designs.json').read_text())
            doc['tolerance']['diameter']=9
            p.write_text(json.dumps(doc))
            with self.assertRaises(ValueError):
                load_case(p)

    def test_air_change_of_variables(self):
        transfer()
        self.assertTrue(qualifies(('343',)*2,('1.204',)*2,('0.0000182',)*2))
        self.assertFalse(qualifies(('343','346'),('1.204',)*2,('0.0000182',)*2))
        self.assertFalse(qualifies(('343',)*2,('1.204',)*2,('0.000017','0.0000182')))
        for a in (0.9995,1.0005):
            # Direct nondimensional invariants for fixed pitch and wall.
            for k in (9.1,18.4):
                t,d,h=.00102,.000693,.03928
                eta0=1.82e-5/(1.204*343)
                eta=eta0/a**3
                def invariants(k,d,t,h,v):
                    return [k*d*d/v,k*t/(d*d),k/d,math.sqrt(k*v)/(d*d),k*h]
                for x,y in zip(invariants(k,d,t,h,eta),invariants(k*a,d*a,t*a,h/a,eta0)):
                    self.assertTrue(math.isclose(x,y,rel_tol=1e-13))

    def test_passivity_and_plane_wave(self):
        for n,tiles in [(name,cad.parts(name,'center')) for name in model.designs()]:
            for f in (500,642,900,1000):
                z,r,a=model.response(f,tiles)
                self.assertGreater(z.real,0)
                self.assertTrue(0<=a<=1)
                self.assertAlmostEqual(stress.coupled(f,tiles,0),a,places=12)
                same=[tiles[0]]*4
                self.assertAlmostEqual(stress.coupled(f,same,8),model.response(f,same)[2],places=12)


class Drawing(unittest.TestCase):
    def test_clearance_and_stock(self):
        for design in model.designs().values():
            for n,d in design['tiles']:
                self.assertGreaterEqual(12000/n-880-(d+10)/2-10,20)
                self.assertGreater(24000/n-(d+10)-20,0)

    def test_mutated_drill_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            cad.panel(p,cad.parts('robust','split'),42442)
            self.assertEqual(audit(p,'robust','split'),1116)
            table=p/'drill.csv'
            table.write_text(table.read_text().replace(',692,',',700,',1))
            with self.assertRaises(ValueError):
                audit(p,'robust','split')


class Bench(unittest.TestCase):
    @staticmethod
    def simulated(f=719,R=.18-.25j):
        # Construct raw channels from the two travelling waves, not the inverse formula.
        k=2*math.pi*f/343-.003j
        p=lambda x:cmath.exp(1j*k*x)+R*cmath.exp(-1j*k*x)
        g=.99+.05j
        h=p(.26)/p(.20)
        std=.94-.32j
        row={'tube_code':'SIM','mount':'1','f_hz':f,'c_m_s':343,'loss_np_m':.003,
             'x_near_m':.2,'spacing_m':.06,'coherence':.998,'U_H':.001,
             'U_R_extra':.001,'raw_sha256':'a'*64}
        for name,v in [('H',h*g),('cal_direct',std*g),('cal_swapped',g/std)]:
            row[name+'_re']=v.real
            row[name+'_im']=v.imag
        return row

    def test_transfer_and_gain_swap(self):
        for f,R in itertools.product((500,717,1000),(0j,.6-.25j,1+0j,-.9+.1j)):
            row=self.simulated(f,R)
            x,y,a,ur,low,high=reduce.reduce_bin(row)
            self.assertLess(abs(complex(x,y)-R),1e-11)
            self.assertAlmostEqual(a,1-abs(R)**2)
            self.assertLessEqual(low,a)
            self.assertGreaterEqual(high,a)
            row['H_im']+=.0008
            x,y,*_=reduce.reduce_bin(row)
            self.assertLess(abs(complex(x,y)-R),ur)

    def test_failed_qc(self):
        for key,val in [('coherence',.96),('c_m_s',float('nan')),('U_H',100.),('U_R_extra',0)]:
            row=self.simulated()
            row[key]=val
            with self.assertRaises(ValueError):
                reduce.reduce_bin(row)
        with self.assertRaises(ValueError):
            reduce.tally(ROOT/'lab/templates/attempts.csv')

    def test_all_mounts_and_attempts(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            src=p/'sim.csv'
            with src.open('w',newline='') as s:
                w=csv.DictWriter(s,fieldnames=list(self.simulated()))
                w.writeheader()
                for j,m in enumerate(reduce.MOUNTS):
                    for f in reduce.GRID:
                        w.writerow({**self.simulated(f,R=.3+j*.01),'mount':m})
            result=reduce.reduce_file(src,p/'ok')
            self.assertEqual(result[0][-1],'above')
            self.assertAlmostEqual(result[0][-2],.32**2-.3**2)
            src.write_text('\n'.join(src.read_text().splitlines()[:-1])+'\n')
            with self.assertRaises(ValueError):
                reduce.reduce_file(src,p/'bad')
            jobs=p/'jobs.csv'
            jobs.write_text('job_id,build_code,process,started,accepted,rejected,status,reason\n'
                            '1,SIM,print,4,0,4,aborted,test\n2,SIM,print,4,3,1,partial,test\n'
                            '3,SIM,print,1,1,0,accepted,\n')
            counts=reduce.tally(jobs)
            self.assertEqual([counts[k] for k in ('print_jobs','print_parts_failed',
                             'print_jobs_with_failures','print_aborts')],[3,5,2,1])


if __name__=='__main__':
    unittest.main()
