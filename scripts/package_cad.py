"""Package the public, unblinded reference CAD. No run codes or operator data."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from src import cad, model
from proof.cad import audit
from lab.freeze import ROOT, check


def main():
    target=ROOT/'output'/'fabrication.zip'
    target.parent.mkdir(exist_ok=True)
    folder=ROOT/'build/public-cad'
    files={}
    for case,p in model.designs().items():
        for v in cad.variants():
            kit=folder/case/v
            detail=v=='center'
            cad.panel(kit,cad.parts(case,v),p['depth']+3000,detailed=detail)
            count=audit(kit,case,v,detail)
            print(case,v,count,'drill positions')
            for name in ('assembly.scad','layout.csv','drill.csv'):
                files[f'drawings/{case}/{v}/{name}']=(kit/name).read_bytes()
            for letter in 'ABCD':
                for kind in (['drill.dxf','cup.stl','blank.stl']+(['drilled.stl'] if detail else [])):
                    name=f'{letter}-{kind}'
                    files[f'drawings/{case}/{v}/{name}']=(kit/name).read_bytes()
    for name in ('cad/FABRICATION.md','data/designs.json','data/variants.json','lab/PROTOCOL.md',
                 'lab/TUBE.md','data/pretest.sha256'):
        files[name]=(ROOT/name).read_bytes()
    for p in (ROOT/'lab/templates').glob('*.csv'):
        files['lab/templates/'+p.name]=p.read_bytes()
    files['README.txt']=('UNBLINDED REFERENCE DRAWINGS\n\n'
        'Read cad/FABRICATION.md first. All STL coordinates are in millimetres.\n'
        'Folders name the design and challenge. Each folder makes one 96 mm square panel.\n'
        'Use the drill data to size holes. Center folders also contain faceted fit models.\n'
        'Do not give this reference archive to a blinded operator. Use lab.blind in the\n'
        'source checkout to issue role-specific packets. No specimens have been tested.\n'
        'Pretest inventory digest (files in the full source checkout) '+check()+'\n').encode()
    files['SHA256SUMS']=''.join(f'{sha256(data).hexdigest()}  {name}\n'
                                for name,data in sorted(files.items())).encode()
    with ZipFile(target,'w') as z:
        for name,data in sorted(files.items()):
            i=ZipInfo(name,(2026,1,1,0,0,0))
            i.external_attr=0o100644<<16
            z.writestr(i,data,compress_type=ZIP_DEFLATED)
    with ZipFile(target) as z:
        if z.testzip() or any(z.read(k)!=v for k,v in files.items()):
            raise ValueError('archive mismatch')
    print('Verified',len(files),'public files',sha256(target.read_bytes()).hexdigest())


if __name__=='__main__':
    main()
