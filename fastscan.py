"""Exact energy-only scan for equal-length SNV FASTAs. See FAST_RU.md."""
import ctypes as ct
import csv
import gzip
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path
import sys
import RNA
from Bio import SeqIO
from pipeline import ENGINE, read, grid

INF = 100000000
ROOT = Path(__file__).resolve().parent
ENC = bytes.maketrans(b'NACGT',bytes(range(5)))
COMP = str.maketrans('ACGTN','TGCAN')


class Block(ct.Structure):
    _fields_ = [('isolated',ct.c_int),('padded',ct.c_int),('count',ct.c_int),
                ('edges',ct.c_int*(325*6))]


class Solver:
    def __init__(self):
        if RNA.__version__ != '2.8.0' or RNA.MAXLOOP != 30 or not RNA.params_load_DNA_Mathews2004():
            raise RuntimeError('Requires ViennaRNA 2.8.0 with DNA Mathews 2004')
        self.lib=ct.CDLL(RNA._RNA.__file__)
        self.lib.vrna_params.restype=ct.c_void_p
        self.lib.vrna_params.argtypes=[ct.c_void_p]
        self.params=self.lib.vrna_params(None)
        if not self.params: raise MemoryError()
        self.init=RNA.param().DuplexInit
        self.core=ct.CDLL(str(ROOT/'blocks.so'))
        ptr=ct.c_void_p
        self.core.build.argtypes=[ct.c_char_p,ct.c_char_p,ct.c_int,ptr,ct.c_int,ptr,ptr,ct.POINTER(Block)]
        self.core.build.restype=None
        self.core.bridge.argtypes=[ct.POINTER(Block),ct.POINTER(Block),ptr,ptr]
        self.core.bridge.restype=ct.c_int
        self.block=lru_cache(8192)(self._block)

    def _block(self,a,b,dd):
        if len(a)!=50 or len(b)!=50 or set(a+b)-set('ACGTN'):
            raise ValueError('Expected two 50-base DNA arms')
        x,y=(a[::-1],b) if dd else (a,b[::-1])
        out=Block()
        self.core.build(x.encode().translate(ENC),y.encode().translate(ENC),dd,
                        self.params,self.init,self.lib.vrna_E_exterior_stem,self.lib.vrna_E_internal,out)
        if out.isolated>=INF:raise ValueError('No admissible single-block duplex')
        return out

    def solve(self,a,b,c,d):
        i=self.block(a,b,False)
        j=self.block(c,d,True)
        both=self.core.bridge(i,j,self.params,self.lib.vrna_E_internal)
        return (i.isolated,j.isolated,min(i.padded,j.padded,both),i.padded,j.padded,both)


def affected(n,pos,steps):
    """Zero-based local starts. Exactly one changed position per sample."""
    h,u,v=steps
    for center in range(50,min(n-1150,pos+51),h):
        near = center-50<=pos<center or center<pos<=center+50
        first=center+1051
        if not near:
            # Even the latest possible fourth arm ends at k+599 inclusive.
            first += max(0,(pos-599-first+u-1)//u)*u
        for k in range(first, n-99 if near else min(n-99,pos+1), u):
            start=k+50
            end=min(n-49,k+551)
            if not near and not k<=pos<k+50:
                start+=max(0,(pos-49-start+v-1)//v)*v
                end=min(end,pos+1)
            for l in range(start,end,v):
                yield center,k,l


CHANNELS=('EnergyLeft','EnergyRight','Energy','energy_ii_only','energy_dd_only','energy_both')


def median(counts):
    n=sum(counts.values())
    def kth(k):
        for v,w in sorted(counts.items()):
            if k<w:return v
            k-=w
    return (kth((n-1)//2)+kth(n//2))/2


class Stats:
    def __init__(self):
        self.freq=Counter()
        self.missing=0
        self.max_w=-1
        self.min_d=self.max_d=None

    def add(self,r,a,coords):
        if max(r,a)>=INF:
            self.missing+=1
            return
        d=a-r
        self.freq[d]+=1
        w=d*(abs(a)+abs(r))
        if self.min_d is None or d<self.min_d:self.min_d,self.lo=d,coords
        if self.max_d is None or d>self.max_d:self.max_d,self.hi=d,coords
        if abs(w)>self.max_w:self.max_w,self.w_id,self.w=abs(w),coords,w

    def result(self):
        n=sum(self.freq.values())
        if not n:return dict(n=0,missing=self.missing)
        m=median(self.freq)
        deviations=Counter()
        for d,c in self.freq.items():deviations[abs(d-m)]+=c
        return dict(n=n,missing=self.missing,n_zero=self.freq[0],distinct_delta=len(self.freq),
                    mean_delta=sum(d*c for d,c in self.freq.items())/(100*n),
                    median_delta=m/100,mad=median(deviations)/100,
                    min_delta=self.min_d/100,max_delta=self.max_d/100,
                    max_abs_delta=max(abs(self.min_d),abs(self.max_d))/100,
                    max_abs_w=self.max_w/20000,example_signed_w=self.w/20000,
                    min_id=self.lo,max_id=self.hi,w_id=self.w_id)


def scan_one(solver,ref,alt,pos,steps,folder,save_pairs):
    @lru_cache(maxsize=65536)
    def fragment(i,is_alt,reverse):
        seq=(alt if is_alt else ref)[i:i+50]
        return seq.translate(COMP)[::-1] if reverse else seq

    def solve(starts,mutated):
        return solver.solve(*(fragment(i,mutated and i<=pos<i+50,j!=2)
                              for j,i in enumerate(starts)))

    stats=[Stats() for _ in CHANNELS]
    from contextlib import nullcontext
    with (gzip.open(folder/'pairs.csv.gz','wt',compresslevel=1,newline='') if save_pairs else nullcontext()) as stream:
        if stream:
            writer=csv.writer(stream)
            writer.writerow(['center','arm3','arm4']+[s+'_'+k for s in ('ref','alt') for k in CHANNELS])
        for center,k,l in affected(len(ref),pos,steps):
            starts=(center+1,k,center-50,l)
            r=solve(starts,False)
            a=solve(starts,True)
            coords=(center,k,l)
            for stat,x,y in zip(stats,r,a):stat.add(x,y,coords)
            if stream:writer.writerow([*coords,*[v/100 if v<INF else '' for v in r+a]])
    if not stats[2].freq:raise ValueError("No constructs overlap this position on this grid")
    with (folder/'histogram.csv').open('w',newline='') as stream:
        w=csv.writer(stream)
        w.writerow(['channel','delta','count'])
        for ch,stat in zip(CHANNELS,stats):
            w.writerows((ch,d/100,c) for d,c in sorted(stat.freq.items()))
    return dict(zip(CHANNELS,[s.result() for s in stats]))


def worker(task):
    name,ref,alt,pos,steps,root,save=task
    folder=root/name
    folder.mkdir()
    result=scan_one(Solver(),ref,alt,pos,steps,folder,save)
    (folder/'summary.json').write_text(json.dumps(result,indent=2))
    return name,result


def main():
    import argparse,hashlib,re,time
    from concurrent.futures import ProcessPoolExecutor
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--region',choices=['Full','Short_Test'],default='Short_Test')
    parser.add_argument('--steps',nargs=3,type=int,default=[50]*3)
    parser.add_argument('--workers',type=int,default=1)
    parser.add_argument('--pairs',action='store_true')
    args=parser.parse_args()
    if args.workers<1 or min(args.steps)<1:parser.error('Positive steps and workers required')
    spec=grid(read(ENGINE/'src/settings.json'),args.steps)
    if (spec['ArmSize'],spec['Loop1MinimalSize'],spec['Loop2MaximalSize'])!=(50,1000,500):
        parser.error('This solver requires the 50/1000/500 geometry')
    info=read(ENGINE/'Sequences/reference_sequence_information.json')['g38_Mt']
    seq=str(SeqIO.read(ENGINE/'Sequences'/info['Path'],'fasta').seq)
    lo,hi=(1,len(seq)+1) if args.region=='Full' else info['SubSequences'][args.region]
    ref=seq[lo-1:hi-1]
    tasks=[]
    manifest=dict(mode='fast',model='oriented',region=args.region,steps=args.steps,first_base=lo,parameters='DNA Mathews 2004',
                  temperature=37,reference_sha256=hashlib.sha256(seq.encode()).hexdigest(),samples={})
    for f in sorted(args.input.glob('*.fasta')):
        alt=str(SeqIO.read(f,'fasta').seq)
        if not re.fullmatch(r'[A-Za-z0-9_]+',f.stem) or len(alt)!=len(seq) or set(alt)-set('ACGTN'):
            parser.error(f'Expected full length FASTA with safe ID: {f}')
        positions=[i for i,(r,a) in enumerate(zip(seq,alt),1) if r!=a]
        if len(positions)!=1 or not lo<=positions[0]<hi or alt[positions[0]-1]=='N' or seq[positions[0]-1]=='N':
            parser.error(f'Expected exactly one SNV inside selected region: {f}')
        manifest['samples'][f.stem]=dict(pos=positions[0],sha256=hashlib.sha256(alt.encode()).hexdigest())
        tasks.append((f.stem,ref,alt[lo-1:hi-1],positions[0]-lo,args.steps,args.output,args.pairs))
    if not tasks:parser.error('No .fasta files')
    args.output.mkdir(parents=True)
    start=time.monotonic()
    with ProcessPoolExecutor(max_workers=min(len(tasks),args.workers)) as pool:
        result=dict(pool.map(worker,tasks))
    manifest['seconds']=time.monotonic()-start
    (args.output/'summary.json').write_text(json.dumps(result,indent=2))
    (args.output/'manifest.json').write_text(json.dumps(manifest,indent=2))
    print('Completed',len(tasks),'samples in',round(manifest['seconds'],2),'seconds')


if __name__=='__main__':main()
