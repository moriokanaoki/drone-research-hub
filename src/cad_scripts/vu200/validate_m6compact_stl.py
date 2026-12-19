from collections import Counter
from pathlib import Path
import math, struct
for p in sorted(Path('outputs').glob('VU200_M6_Compact*.stl')):
    data=p.read_bytes()
    n=struct.unpack_from('<I',data,80)[0]
    assert len(data)==84+50*n
    incidence=Counter()
    signed=Counter()
    volume=0
    lo=[math.inf]*3
    hi=[-math.inf]*3
    for rec in struct.iter_unpack('<12fH',data[84:]):
        a,b,c=[tuple(round(f,5) for f in rec[i:i+3]) for i in (3,6,9)]
        assert len({a,b,c}) == 3
        for u,v in [(a,b),(b,c),(c,a)]:
            edge=tuple(sorted((u,v)))
            incidence[edge]+=1
            signed[edge]+=1 if u<v else -1
        volume+=(a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0]))/6
        for axis in range(3):
            lo[axis]=min(lo[axis],a[axis],b[axis],c[axis])
            hi[axis]=max(hi[axis],a[axis],b[axis],c[axis])
    assert set(incidence.values())=={2},(p,Counter(incidence.values()))
    assert not any(signed.values()) and volume>0
    assert abs(lo[2])<1e-5
    print(p.name,n,'closed and oriented triangles',[round(y-x,3) for x,y in zip(lo,hi)],flush=True)

def fill(d,id,w,h,mid): return math.pi*d*d/4*(id+d)/(w*h*mid)*100
for name,d,i,w,h,mid in [('pipe',7,200,8.85,5.8,208.35),('lid',3.53,202.79,5.2,2.8,210.2)]:
    print(name,'nominal squeeze and fill',round(100*(1-h/d),2),round(fill(d,i,w,h,mid),2))
print('pipe range fill',fill(6.85,198.51,9.0,5.9,208.35),fill(7.15,201.49,8.7,5.7,208.35))
print('lid range fill',fill(3.43,200.51,5.3,2.85,210.2),fill(3.63,205.07,5.1,2.75,210.2))
