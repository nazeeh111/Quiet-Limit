"""Rebuild the checked public release. Run from the repository root."""
import argparse
import contextlib
import csv
from io import StringIO
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile
from .spread import evaluate
from .air_guard import verify_extensions
from lab import blind, freeze
from proof import cad as readback
from proof.check import ROOT, verify
from src import cad, predict, stress, model


def compare_predictions(folder, names):
    for name in names:
        with (ROOT/'data'/name).open(newline='') as a, (folder/name).open(newline='') as b:
            ra,rb=csv.reader(a),csv.reader(b)
            if next(ra)!=next(rb):
                raise ValueError(f'{name} header')
            count=0
            for i,(row,ref) in enumerate(zip(ra,rb,strict=True),start=2):
                for k,(x,y) in enumerate(zip(row,ref,strict=True)):
                    if x==y:
                        continue
                    # Allow floating-point variation in the independently rerun simulation.
                    threshold=5e-4 if name=='shape.csv' and k!=3 else 3e-8
                    if not abs(float(x)-float(y))<threshold:
                        raise ValueError((name,i,k,x,y))
                count+=1
        print(name,count,'data rows match',flush=True)


def audit_lot(root):
    with (root/'custodian/key.csv').open(newline='') as f:
        records=list(csv.DictReader(f))
    if len(records)!=20 or not (root/'custodian/commitment.txt').read_text().startswith('pretest_sha256 '+freeze.check()):
        raise ValueError('allocation or lock mismatch')
    for role,col in [('tube','tube_code'),('fabricator','build_code')]:
        order=(root/role/'order.txt').read_text().splitlines()
        if len(order)!=20 or set(order)!={r[col] for r in records} or len(set(order))!=20:
            raise ValueError('missing blinded codes')
        if list((root/role).rglob('key.csv')) or list((root/role).rglob('predictions.csv')):
            raise ValueError('private key or predictions in handoff')
        inventory=(root/'custodian'/f'{role}.sha256').read_text().splitlines()
        for line in inventory:
            digest,relpath=line.split('  ',1)
            if freeze.digest(root/role/relpath)!=digest:
                raise ValueError('blind handoff mismatch')
    print('20 mock allocations verified. No physical specimens.',flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--extended',action='store_true',help='also repeat sensitivity, targets and lot QA')
    args=parser.parse_args()
    if Path.cwd()!=ROOT:
        raise ValueError('start in repository root')
    print('pretest',freeze.check(),flush=True)
    subprocess.run([sys.executable,'-B','-m','unittest','discover','-s','tests'],check=True)
    source=ROOT/'output/source/absorber-source.zip'
    if source.exists():
        with ZipFile(source) as z:
            if sorted(z.namelist())!=['geometry.pdf','main.tex','response.pdf'] or z.testzip():
                raise ValueError('unexpected LaTeX bundle')
            for member in z.namelist():
                if z.read(member)!=(ROOT/'paper'/member).read_bytes():
                    raise ValueError('stale manuscript bundle')
    print('Running continuous proof and thickness exclusion',flush=True)
    output=StringIO()
    with contextlib.redirect_stdout(output):
        verify()
    if output.getvalue()!=(ROOT/'data/certificate.txt').read_text():
        print(output.getvalue())
        raise ValueError('certificate transcript drift')
    print(output.getvalue(),end='',flush=True)
    extra=StringIO()
    with contextlib.redirect_stdout(extra):
        evaluate(5)
        if evaluate(1)[0] < 2562188*10**14:
            raise ValueError('spread lower bound drift')
    if extra.getvalue()!=(ROOT/'data/spread.txt').read_text():
        raise ValueError('spread transcript drift')
    print(extra.getvalue(),end='',flush=True)
    extra=StringIO()
    with contextlib.redirect_stdout(extra):
        verify_extensions()
    if extra.getvalue()!=(ROOT/'data/air.txt').read_text():
        raise ValueError('air transcript drift')
    print(extra.getvalue(),end='',flush=True)
    out=ROOT/'build/cad'
    cad.generate(out,detailed=True)
    for case in model.designs():
        packet=out/case/'center'
        print('STL and drill readback',case,readback.audit(packet,case,detailed=True),flush=True)
        for member in ('assembly.scad','layout.csv','drill.csv'):
            if (packet/member).read_bytes()!=(ROOT/'cad'/case/member).read_bytes():
                raise ValueError(('stale public drawing',case,member))
    if args.extended:
        data=ROOT/'build/prediction'
        predict.generate(data)
        stress.generate(data)
        compare_predictions(data,['predictions.csv','integrals.csv','shape.csv','sensitivity.csv'])
        (ROOT/'work').mkdir(exist_ok=True)
        # Retain a private, clearly labelled synthetic allocation receipt locally.
        tmp=Path(tempfile.mkdtemp(prefix='mock-',dir=ROOT/'work'))
        lot=tmp/'mock'
        blind.issue(lot)
        audit_lot(lot)
        print('Synthetic lot retained only in',tmp.relative_to(ROOT),flush=True)
    print('Release checks passed',flush=True)


if __name__=='__main__':
    main()
