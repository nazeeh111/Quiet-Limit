"""Issue a new local, prediction-blind fabrication lot. No network operations."""
import argparse
import csv

from pathlib import Path
import secrets
import shutil
from .freeze import check, digest, ROOT
from src.cad import panel, parts, variants, designs
from proof.cad import audit


def issue(dest):
    seal=check()
    dest=Path(dest).resolve()
    # The key and attempt records must remain outside the published inventory.
    if ROOT/'private' not in dest.parents and ROOT/'work' not in dest.parents:
        raise ValueError('select an unused folder under private/ or work/')
    dest.mkdir(mode=0o700,parents=True,exist_ok=False)
    for d in ('custodian','fabricator','tube'):
        (dest/d).mkdir(mode=0o700)
    batch=[(case,var,rep+1) for case in designs() for var,cfg in variants().items()
           for rep in range(cfg['copies'])]
    secrets.SystemRandom().shuffle(batch)
    key=dest/'custodian/key.csv'
    with key.open('x',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['build_order','build_code','tube_code','design','variant','replicate'])
        codes=[]
        for j,(case,var,rep) in enumerate(batch):
            b=secrets.token_hex(6).upper()
            m=secrets.token_hex(6).upper()
            if m in codes:
                raise ArithmeticError('code collision')
            codes.append(m)
            folder=dest/'fabricator'/b
            folder.mkdir()
            panel(folder,parts(case,var),designs()[case]['depth']+3000)
            audit(folder,case,var)
            w.writerow([j+1,b,m,case,var,rep])
    with key.open(newline='') as f:
        builds=[row['build_code'] for row in csv.DictReader(f)]
    (dest/'fabricator/order.txt').write_text('\n'.join(builds)+'\n')
    secrets.SystemRandom().shuffle(codes)
    (dest/'tube/order.txt').write_text('\n'.join(codes)+'\n')
    for src,role in [('cad/FABRICATION.md','fabricator'),('lab/TUBE.md','tube')]:
        shutil.copyfile(ROOT/src,dest/role/Path(src).name)
    for template in (ROOT/'lab/templates').glob('*.csv'):
        role='fabricator' if template.stem in ('attempts','geometry','bores','leaks') else 'tube'
        shutil.copyfile(template,dest/role/template.name)
    receipt=f'pretest_sha256 {seal}\nkey_sha256 {digest(key)}\nplanned_panels {len(batch)}\n'
    (dest/'custodian/commitment.txt').write_text(receipt)
    for role in ('fabricator','tube'):
        folder=dest/role
        checks=''.join(f'{digest(p)}  {p.relative_to(folder).as_posix()}\n'
                       for p in sorted(folder.rglob('*')) if p.is_file())
        (dest/'custodian'/f'{role}.sha256').write_text(checks)
    return receipt


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('lot',type=Path)
    print(issue(ap.parse_args().lot),end='')
