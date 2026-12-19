from itertools import combinations
from math import dist
from pathlib import Path
import sys

import cadquery as cq
from build_m6_wetouter import (BASE, BOLT_RADIUS, CAP_POINTS, END, PIPE_GAP,
    ROD_POINTS, adapter, cap_fasteners, disk, gland_parts, holes, lid_retainer,
    m6_inner_seat, plate_points, ring)

EPS = 1e-4

def collision(a,b):
    return a.intersect(b).Volume()

def test(name, moving, obstacles, expected_hit=False):
    hits = [(label, collision(moving, shape)) for label, shape in obstacles]
    hits = [(label, v) for label,v in hits if v>EPS]
    if hits and not expected_hit or not hits and expected_hit:
        raise AssertionError((name,hits))
    return hits

def static_export(count):
    file=Path(f'outputs/VU200_M6_Compact_WetOuter_{count}Glands.step')
    items=cq.importers.importStep(str(file)).solids().vals()
    assert len(items)==(144 if count==12 else 132), (len(items),count)
    assert all(s.isValid() for s in items)
    pairs=combination_count=len(items)*(len(items)-1)//2
    items=[(i,s,s.BoundingBox()) for i,s in enumerate(items,1)]
    candidates=0
    overlaps=[]
    for (i,s,x),(j,t,y) in combinations(items,2):
        if any(min(getattr(x,d+'max'),getattr(y,d+'max')) -
               max(getattr(x,d+'min'),getattr(y,d+'min')) < 1e-7 for d in 'xyz'):
            continue
        candidates+=1
        vol=collision(s,t)
        if vol>EPS:
            overlaps.append((i,j,round(vol,5)))
    print(f'STEP {count}: {len(items)} valid solids, {pairs} screened pairs, {candidates} BRep booleans, overlaps={overlaps}',flush=True)
    assert not overlaps

def moving_checks(count):
    a=adapter()
    pos=plate_points(count)
    blind=disk(118,-13,0)
    wet=holes(disk(118,-16,-10),pos,20.2,-17,-9)
    dry=holes(disk(118,-10,0),pos,34,-11,1)
    shape=gland_parts()[0].translate((0,0,-10))
    assert wet.BoundingBox().zmax < dry.BoundingBox().zmin+1e-5
    for eccentricity in (0,.2,.3):
        path=ring(108.35,100.15,BASE+PIPE_GAP,65).translate((eccentricity,0,0))
        test(f'pipe insertion e={eccentricity}',path,[('adapter',a)],eccentricity==.3)
    print(f'{count}: worst-diameter pipe sweep passes centered and offset 0.20; collides at offset 0.30 mm',flush=True)

    for side,t,plates in [('blind',13,[blind]),('cable',16,[wet,dry])]:
        clamp=lid_retainer(t)
        wall=clamp.intersect(disk(180,-t+.001,-.001))
        test(side+' plate insertion centered',disk(118,-t,-.001),[('retainer skirt',wall)])
        test(side+' plate insertion offset 0.30 mm',disk(118,-t,-.001).translate((.30,0,0)),[('retainer skirt',wall)],True)
        # A continuous axial sweep of the outside diameter of the plate during insertion.
        plate_sweep=disk(118,-60,0)
        washer=ring(10,3.3,-2,0)
        for n,(x,y) in enumerate(ROD_POINTS):
            washer_at=washer.translate((x,y,0))
            test(f'{side} plate sweep vs washer {n}',plate_sweep,[('outside washer',washer_at)])
            tool=disk(10,-40,-2).translate((x,y,0))
            test(f'{side} M6 tool {n}',tool,[('retainer',clamp),('plate',plate_sweep)])
            rod_path=disk(3,-30,60).translate((x,y,0))
            test(f'{side} M6 rod insertion {n}',rod_path,[('flange',a),('alignment seat',m6_inner_seat().translate((x,y,0))),('retainer',clamp)])
            sleeve_path=ring(7.5,6,22,60).translate((x,y,0))
            test(f'{side} sleeve insertion {n}',sleeve_path,[('flange or rib',a)])
        for n,(x,y) in enumerate(CAP_POINTS):
            bolt_sweep=disk(2.5,-45,30).translate((x,y,0))
            test(f'{side} M5 bolt {n}',bolt_sweep,[('flange',a),('retainer',clamp)]+[(f'plate {j}',s) for j,s in enumerate(plates)])
            nut_tool=disk(7,20.8,55).translate((x,y,0))
            test(f'{side} M5 inside wrench {n}',nut_tool,[('flange or rib',a),('pipe',ring(108,101,25.8,60))]+
                [('sleeve',ring(7.5,6,22,60).translate((rx,ry,0))) for rx,ry in ROD_POINTS])
        print(f'{count}: {side} plate, all four M6 and sleeves, all eight M5 paths pass',flush=True)

    for n,(x,y) in enumerate(pos):
        thread_sweep=disk(10,-45,-5).translate((x,y,0))
        test(f'gland stem insert {n}',thread_sweep,[('wet plate',wet),('dry plate',dry),('adapter',a)])
        tool=disk(16.25,-9.999,55).translate((x,y,0))
        test(f'M20 nut tool {n}',tool,[('dry reinforcement',dry),('wet face',wet),('adapter or rib',a),('tube',ring(108,101,25.8,60))]+
             [(f'neighbor {j}',shape.translate((rx,ry,0))) for j,(rx,ry) in enumerate(pos) if j!=n])
    print(f'{count}: all gland insertion paths and OD32.5 nut-tool paths pass (without cables); socket radial clearance 0.75 mm',flush=True)
    print(f'{count}: M5 cable thread projection {50-(16+6+.8+20+.8+4):.2f} mm; M5 blind {50-(13+6+.8+20+.8+4):.2f} mm; gland modeled projection 1.50 mm',flush=True)

if __name__=='__main__':
    count=int(sys.argv[1])
    if sys.argv[2]=='paths':
        moving_checks(count)
    else:
        static_export(count)
