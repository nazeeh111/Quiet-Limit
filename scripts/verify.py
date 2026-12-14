"""Rebuild the checked public release. Run from the repository root."""
import argparse
import contextlib
import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import BadZipFile, Path as ZipPath, ZipFile
from zlib import error as CompressionError
from .spread import evaluate
from .air_guard import verify_extensions
from lab import blind, freeze
from proof import cad as readback
from proof.check import ROOT, verify
from src import cad, predict, stress, model


# The published inventory is an independent anchor for a downloaded archive.
# Hashing the ZIP wrapper instead would also pin container timestamps and compression.
INVENTORY = '9f99ea5e0a8180e34e437a545595e4efe8567427b6679dd360891a5aaf1ff831'
FABRICATION = ROOT/'output/fabrication.zip'
MANUSCRIPT = ROOT/'output/source/absorber-source.zip'


def check_source(path):
    with ZipFile(path) as archive:
        if sorted(archive.namelist()) != ['geometry.pdf', 'main.tex', 'response.pdf']:
            raise ValueError(f'{path}: unexpected LaTeX bundle contents')
        for member in archive.infolist():
            data = (ROOT/'paper'/member.filename).read_bytes()
            if member.file_size != len(data) or archive.read(member) != data:
                raise ValueError(f'{path}: stale manuscript member {member.filename}')


def check_drawings(path):
    """Compare the original packet, then run the independent reader on its members."""
    with ZipFile(path) as archive:
        names = archive.namelist()
        if len(set(names)) != len(names) or names.count('SHA256SUMS') != 1:
            raise ValueError(f'{path}: duplicate member or missing SHA256SUMS')
        with archive.open('SHA256SUMS') as stream:
            inventory = stream.read(64 * 1024)
        if sha256(inventory).hexdigest() != INVENTORY:
            raise ValueError(f'{path}: SHA256SUMS differs from the published inventory')
        expected = {line[66:]: line[:64] for line in inventory.decode().splitlines()}
        difference = set(names) ^ (expected.keys() | {'SHA256SUMS'})
        if difference:
            raise ValueError(f'{path}: unexpected or missing member {min(difference)}')
        for name, digest in expected.items():
            # Stream before parsing to keep the first pass independent of member sizes.
            actual = sha256()
            with archive.open(name) as stream:
                for block in iter(lambda: stream.read(131072), b''):
                    actual.update(block)
            if actual.hexdigest() != digest:
                raise ValueError(f'{path}: digest mismatch for {name}')
        if archive.read('data/pretest.sha256') != freeze.MANIFEST.read_bytes():
            raise ValueError('Archive and checkout use different pretest inventories')

        counts = {}
        for case in model.designs():
            for variant in cad.variants():
                packet = ZipPath(archive, f'drawings/{case}/{variant}/')
                counts[case, variant] = readback.audit(packet, case, variant, variant == 'center')
    return counts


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
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--extended',action='store_true',help='also repeat sensitivity, targets and lot QA')
    mode.add_argument('--archives-only', action='store_true',
                      help='read the public ZIPs and pretest files without regenerating anything')
    parser.add_argument('--fabrication', type=Path, default=FABRICATION,
                        help='published reference ZIP to check (default: output/fabrication.zip)')
    parser.add_argument('--source', type=Path, default=MANUSCRIPT,
                        help='published manuscript ZIP to check')
    args=parser.parse_args()
    if Path.cwd()!=ROOT:
        parser.error('start in repository root')
    try:
        pretest = freeze.check()
        check_source(args.source)
        counts = check_drawings(args.fabrication)
    except (OSError, ValueError, BadZipFile, RuntimeError, EOFError, CompressionError) as exc:
        parser.error(f'{exc}. Compare with a clean release checkout. Keep the supplied files unchanged.')
    print('pretest',pretest,flush=True)
    print(f'Matched manuscript sources and {len(counts)} archived panel drawings '
          f'({sum(counts.values()):,} positions).',flush=True)
    if args.archives_only:
        print('Archive check only. No continuous proof rerun or physical measurement.')
        return
    subprocess.run([sys.executable,'-B','-m','unittest','discover','-s','tests'],check=True)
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
