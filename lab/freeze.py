"""Lock the analysis and numerical forecasts before issuing any blind codes."""
from hashlib import sha256
from pathlib import Path
import argparse

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT/'data/pretest.sha256'


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def files():
    return sorted(p for folder, masks in {
        'data': ('*.csv','*.json','certificate.txt','air.txt','spread.txt'),
        'scripts': ('air_guard.py','spread.py'),
        'src': ('*.py',), 'proof': ('*.py','README.md'),
        'lab': ('*.py','*.md','templates/*.csv'),
        'cad': ('*.md','*/assembly.scad','*/*.csv')
    }.items() for mask in masks for p in (ROOT/folder).glob(mask))


def manifest():
    return ''.join(f'{digest(p)}  {p.relative_to(ROOT).as_posix()}\n' for p in files())


def check():
    if MANIFEST.read_text()!=manifest():
        raise ValueError('Pretest input, inventory or prediction digest changed. Do not issue kits.')
    return digest(MANIFEST)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--initial',action='store_true')
    opt=p.parse_args()
    if opt.initial:
        with MANIFEST.open('x',newline='') as f:
            f.write(manifest())
    print('Pretest manifest SHA-256',check())
