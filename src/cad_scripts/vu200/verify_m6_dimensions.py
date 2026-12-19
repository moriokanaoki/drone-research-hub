from math import pi
from build_m6compact import (BASE, ROD_POINTS, CAP_POINTS, adapter, lid_retainer, disk, ring)
import build_sealfit as previous

a=adapter()
for x,y in ROD_POINTS:
    for bottom,top in [(0,.2),(BASE-.2,BASE)]:
        witness=ring(10 if bottom==0 else 12,3.4,bottom,top).translate((x,y,0))
        assert witness.cut(a).Volume() < .001
    tool=disk(13.25,-23,0).translate((x,y,0))
    assert tool.intersect(lid_retainer(16)).Volume() < .001
for t in (13,16):
    retainer=lid_retainer(t)
    for x,y in CAP_POINTS:
        witness=ring(6,2.75,-t-6,-t-5.8).translate((x,y,0))
        assert witness.cut(retainer).Volume() < .001

min_pipe=ring(216.7/2,200.3/2,25.8,50.5)
assert a.intersect(min_pipe).Volume() < .001
def volume(module):
    return [module.adapter().Volume(),module.lid_retainer(13).Volume(),module.lid_retainer(16).Volume()]
old,new=volume(previous),volume(__import__('build_m6compact'))
print('seat, tool, pipe envelope checks passed',flush=True)
for label,vo,vn in zip(('adapter','blind','cable'),old,new):
    print(label,round(vo/1000,2),round(vn/1000,2),round((1-vn/vo)*100,2),flush=True)
old_total=2*old[0]+old[1]+old[2]
new_total=2*new[0]+new[1]+new[2]
print('total volume',round(old_total/1000,2),round(new_total/1000,2),'drop percent',round((1-new_total/old_total)*100,2),'100% density mass reduction g',round((old_total-new_total)*.00107),flush=True)
