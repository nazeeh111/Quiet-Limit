"""Two-microphone reduction of calibrated spectra. No curve smoothing or clipping."""
import argparse
import cmath
import csv
from collections import defaultdict, Counter
from math import isfinite, pi
from pathlib import Path

GRID=tuple(range(500,1001))
MOUNTS=('1','2','3')


def reduce_bin(row):
    """Complex channels B/A. B is farther from the specimen on the test run."""
    def val(name):
        v=float(row[name])
        if not isfinite(v):
            raise ValueError(f'nonfinite {name}')
        return v
    f,c,loss,x,sep=(val(j) for j in ('f_hz','c_m_s','loss_np_m','x_near_m','spacing_m'))
    if not (f in GRID and 325<=c<=360 and 0<=loss<1 and .19<=x<=.21 and .059<=sep<=.061):
        raise ValueError('frequency, geometry or propagation outside frozen settings')
    a=val('coherence')
    if not .99<=a<=1:
        raise ValueError('coherence failed')
    def pair(name):
        return complex(val(name+'_re'),val(name+'_im'))
    Hraw, direct, swapped=map(pair, ('H','cal_direct','cal_swapped'))
    # The channel ratio is always electrical B/A. Swapping places reverses
    # the acoustical transfer. Validate the near-unity square-root branch.
    gain=cmath.sqrt(direct*swapped)
    if abs(gain-1)>.2:
        raise ValueError('ambiguous microphone calibration, inspect independent phase check')
    H=Hraw/gain
    k=2*pi*f/c-1j*loss
    hi,hr=cmath.exp(1j*k*sep),cmath.exp(-1j*k*sep)
    ref=cmath.exp(2j*k*x)
    den=abs(hr-H)
    uh, extra = val('U_H'),val('U_R_extra')
    if not (0<uh<den and 0<extra<=1):
        raise ValueError('missing or invalid simultaneous uncertainty enclosure')
    refl=ref*(H-hi)/(hr-H)
    ur=abs(ref*(hi-hr))*uh/(den*(den-uh))+extra
    if not isfinite(ur+abs(refl)):
        raise ValueError('nonfinite reduction')
    mag=abs(refl)
    return (refl.real,refl.imag,1-mag*mag,ur,1-(mag+ur)**2,1-max(0.,mag-ur)**2)


def reduce_file(source, out):
    groups=defaultdict(dict)
    with Path(source).open(newline='') as f:
        for r in csv.DictReader(f):
            name,rep=r['tube_code'],r['mount']
            if not name or not name.isalnum() or rep not in MOUNTS or not r['raw_sha256']:
                raise ValueError('missing or invalid sample, mount or raw record')
            digest=r['raw_sha256']
            if len(digest)!=64 or not set(digest)<=set('0123456789abcdef'):
                raise ValueError('bad record digest')
            p=groups[name]
            v=reduce_bin(r)
            k=(rep,int(float(r['f_hz'])))
            if k in p:
                raise ValueError('duplicate frequency or mount')
            p[k]=v
    if not groups:
        raise ValueError('no spectra. Physical performance is open.')
    summary=[]
    for name,p in sorted(groups.items()):
        if len(p)!=len(GRID)*len(MOUNTS):
            raise ValueError(f'{name} has missing mount or frequency data')
        low=min((v[4],m,f) for (m,f),v in p.items())
        spread=max(max(p[m,f][2] for m in MOUNTS)-min(p[m,f][2] for m in MOUNTS) for f in GRID)
        summary.append((name,*low,spread,'above' if low[0]>=.8 else 'not demonstrated'))
    out=Path(out)
    out.mkdir(exist_ok=False,parents=True)
    with (out/'bins.csv').open('x',newline='') as f:
        w=csv.writer(f)
        w.writerow('tube_code mount f_hz R_re R_im A U_R A_lower A_upper'.split())
        for name,p in sorted(groups.items()):
            for (m,freq),values in sorted(p.items()):
                w.writerow([name,m,freq,*values])
    with (out/'coverage.csv').open('x',newline='') as f:
        w=csv.writer(f)
        w.writerow('tube_code min_A_lower mount f_hz max_remount_range sampled_threshold'.split())
        w.writerows(summary)
    return summary


def tally(path):
    """Count every job and every rejected component even if later remade."""
    jobs=set()
    count=Counter()
    with Path(path).open(newline='') as f:
        for row in csv.DictReader(f):
            job=row['job_id']
            if not job or job in jobs or not row['build_code'] or row['process'] not in ('print','finish','assembly'):
                raise ValueError('missing/duplicate job, missing code or unknown process')
            jobs.add(job)
            start,good,bad=(int(row[k]) for k in ('started','accepted','rejected'))
            status=row['status']
            if (min(good,bad)<0 or start<=0 or start!=good+bad or
                status not in ('accepted','partial','failed','aborted') or
                (status=='accepted' and bad) or (status=='partial' and min(good,bad)==0) or
                (status in ('failed','aborted') and good) or (bad and not row['reason'])):
                raise ValueError('incomplete or inconsistent attempt ledger')
            process=row['process']
            count[process+'_jobs']+=1
            count[process+'_parts_started']+=start
            count[process+'_parts_failed']+=bad
            count[process+'_jobs_with_failures']+=int(bad>0)
            count[process+'_complete_job_losses']+=int(good==0)
            count[process+'_aborts']+=int(status=='aborted')
    if not jobs:
        raise ValueError('no job records. Do not infer yield.')
    return dict(count)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('spectra')
    p.add_argument('out')
    p.add_argument('--attempts')
    args=p.parse_args()
    if args.attempts:
        print(tally(args.attempts))
    print(reduce_file(args.spectra,args.out))
    print('Sampled bins only. Geometry, calibration, seal and raw-data review still required.')
