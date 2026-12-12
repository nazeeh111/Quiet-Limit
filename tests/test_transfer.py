"""Synthetic failure of a control must not invalidate another measured code."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from lab import reduce
from src.cad import parts
from src.model import response


class Roles(unittest.TestCase):
    def test_per_code_decisions(self):
        import cmath
        from math import pi
        targets={'CONTROL':parts('wide','split'),'TEST':parts('robust','high')}
        with TemporaryDirectory() as d:
            root=Path(d)
            p=root/'mock.csv'
            fields=(Path(__file__).parents[1]/'lab/templates/spectra.csv').read_text().strip().split(',')
            with p.open('w',newline='') as file:
                w=csv.DictWriter(file,fieldnames=fields)
                w.writeheader()
                for name,tiles in targets.items():
                    for f in reduce.GRID:
                        k=2*pi*f/343
                        R=response(f,tiles)[1]
                        def pressure(x):
                            return cmath.exp(1j*k*x)+R*cmath.exp(-1j*k*x)
                        H=pressure(.26)/pressure(.2)
                        for m in reduce.MOUNTS:
                            w.writerow(dict(tube_code=name,mount=m,f_hz=f,c_m_s=343,
                                loss_np_m=0,x_near_m=.2,spacing_m=.06,H_re=H.real,H_im=H.imag,
                                cal_direct_re=1,cal_direct_im=0,cal_swapped_re=1,cal_swapped_im=0,
                                coherence=.999,U_H=.0001,U_R_extra=.0001,raw_sha256='b'*64))
            result=reduce.reduce_file(p,root/'reduced')
            self.assertEqual({r[0]:r[-1] for r in result},{'CONTROL':'not demonstrated','TEST':'above'})
            self.assertEqual(result[0][3],621)
