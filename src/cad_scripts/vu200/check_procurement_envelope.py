from itertools import combinations
from math import dist
from build_procurement_envelope import make_model, plate_points, END

for count in (12,8):
    parts = make_model(count)
    min_gap = min(dist(a,b) for a,b in combinations(plate_points(count),2))-32
    outline_gap = 95-max(dist(a,(0,0)) for a in plate_points(count))-16
    errors = []
    checked = 0
    for (a,x),(b,y) in combinations([(p,p.solid.BoundingBox()) for p in parts],2):

        if any(min(getattr(x,d+'max'),getattr(y,d+'max')) -
               max(getattr(x,d+'min'),getattr(y,d+'min')) < 1e-7 for d in 'xyz'):
            continue
        checked += 1
        collision = a.solid.intersect(b.solid).Volume()
        if collision > 1e-4:
            errors.append((a.name,b.name,round(collision,6)))
    print(f'{count} glands: {checked} solid intersection checks; {len(errors)} overlaps; reinforcement minimum ligaments {min_gap:.2f}, {outline_gap:.2f} mm; flange-to-flange {END:.1f} mm',flush=True)
    for error in errors:
        print(error,flush=True)
    if errors: raise RuntimeError('unexpected solid overlaps')

