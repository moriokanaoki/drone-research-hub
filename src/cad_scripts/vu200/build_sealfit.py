from dataclasses import dataclass
from math import cos, sin, radians, pi, sqrt
from pathlib import Path

import cadquery as cq

OUT = Path('outputs')
PIPE_OD = 216.0
PIPE_ID = 202.0
PIPE_LENGTH = 400.0
PIPE_GAP = 5.8
BASE = 20.0
SOCKET_DEPTH = 30.0
SOCKET_OD = 217.2
SOCKET_ID = 199.5
SOCKET_LEAD = 0.6
LID_GROOVE_ID = 205.0
LID_GROOVE_OD = 215.4
LID_GROOVE_DEPTH = 2.80
GLAND_MOUNT_HOLE = 20.2
GLAND_TOOL_HOLE = 34.0
MODEL_PREFIX = 'VU200_SealFit'
END = PIPE_LENGTH + 2 * (BASE + PIPE_GAP)
BOLT_RADIUS = 131.0
INNER_SEAT_THICK = 2.0
SEAT_OD = 24.0
RIB_ANGLES = [a+offset for a in (0,90,180,270) for offset in (-10,10)]
ROD_POINTS = [(BOLT_RADIUS, 0), (0, BOLT_RADIUS), (-BOLT_RADIUS, 0), (0, -BOLT_RADIUS)]
PILOT_POINTS = [(BOLT_RADIUS*cos(radians(a)), BOLT_RADIUS*sin(radians(a))) for a in range(45, 360, 90)]
CAP_POINTS = [(BOLT_RADIUS*cos(radians(a)), BOLT_RADIUS*sin(radians(a))) for a in [22.5+45*i for i in range(8)]]

@dataclass(frozen=True)
class Part:
    name: str
    solid: cq.Shape
    color: tuple

ASA = (.2, .31, .40)
CAP = (.32, .24, .48)
PMMA = (.50, .82, .92, .72)
PMMA_BACK = (.22, .62, .76, .93)
ORANGE = (.95, .43, .12)
METAL = (.67, .70, .74)
PVC = (.82, .83, .81)
GLAND = (.28, .30, .35)

def disk(r, lo, hi):
    return cq.Solid.makeCylinder(r, hi-lo, (0, 0, lo))

def ring(outer, inner, lo, hi):
    return disk(outer, lo, hi).cut(disk(inner, lo-1, hi+1))

def holes(shape, points, diameter, lo, hi):
    return shape.cut(*(disk(diameter/2, lo, hi).translate((x, y, 0)) for x,y in points))

def hex_block(af, lo, hi, bore=0):
    outer = cq.Workplane('XY',origin=(0,0,lo)).polygon(6,2*af/sqrt(3)).extrude(hi-lo).val()
    return outer.cut(disk(bore/2,lo-1,hi+1)) if bore else outer

def compound(shapes):
    return cq.Compound.makeCompound(shapes)

def pattern(shape, points):
    return [shape.translate((x,y,0)) for x,y in points]

def other_end(shape):
    return shape.rotate((0,0,0),(1,0,0),180).translate((0,0,END))

def adapter_ribs():
    profile = (cq.Sketch().polygon([(110.5,17),(144,17),(110.5,40)])
               .vertices().fillet(2.0))
    rib = cq.Workplane('XZ').placeSketch(profile).extrude(3.0,both=True).val()
    return [rib.rotate((0,0,0),(0,0,1),angle) for angle in RIB_ANGLES]

def adapter():
    base = ring(150,95,0,BASE)
    socket = ring(112,95,BASE,BASE+SOCKET_DEPTH)
    body = base.fuse(socket,*adapter_ribs()).clean()
    socket_top = BASE + SOCKET_DEPTH
    body = body.cut(ring(SOCKET_OD/2,SOCKET_ID/2,BASE,socket_top+1))
    lead = cq.Solid.makeCone(
        SOCKET_OD/2, SOCKET_OD/2+SOCKET_LEAD, SOCKET_LEAD,
        (0,0,socket_top-SOCKET_LEAD)
    ).cut(disk(SOCKET_ID/2,socket_top-SOCKET_LEAD-1,socket_top+1))
    body = body.cut(lead)
    body = body.cut(ring(LID_GROOVE_OD/2,LID_GROOVE_ID/2,-1,LID_GROOVE_DEPTH))
    body = holes(body, ROD_POINTS, 10, -1, BASE+1)
    body = holes(body, PILOT_POINTS, 3, -1, BASE+1)
    return holes(body, CAP_POINTS, 5.5, -1, BASE+1).clean()

def seal_surface(center_r, center_z, w, h, free_id, free_d):
    # Sketch in the radial plane, then shift the pending wire before revolving.
    target_area = pi*free_d**2/4*(free_id+free_d)/(2*center_r)
    corner = sqrt((w*h-target_area)/(4-pi))
    assert 0 < corner < min(w,h)/2
    sketch = (cq.Sketch().rect(w,h).vertices().fillet(corner)
              .faces().reset().moved(cq.Location(cq.Vector(center_r,center_z,0))))
    return cq.Workplane('XZ').placeSketch(sketch).revolve(360,(0,0),(0,1)).val()

def lid_retainer(t):
    cap = ring(150,112,-t-6,-t)
    skirt = ring(150,118.25,-t,0)
    body = cap.fuse(skirt).clean()
    body = holes(body, ROD_POINTS, 32,-t-7,1)
    return holes(body, CAP_POINTS, 5.5, -t-7,1).clean()

def plate_points(count):
    if count == 8:
        return [(60*cos(radians(a)),60*sin(radians(a))) for a in range(0,360,45)]
    outer = [(69*cos(radians(a)),69*sin(radians(a))) for a in range(0,360,45)]
    inner = [(29*cos(radians(a)),29*sin(radians(a))) for a in [22.5+90*i for i in range(4)]]
    return outer + inner

def cap_fasteners(t):
    outer_face = -t-6
    screw_seat = outer_face-0.8
    shank = disk(2.5,screw_seat,screw_seat+50)
    head = hex_block(8,screw_seat-3.5,screw_seat)
    outer_washer = ring(6,2.65,screw_seat,outer_face)
    inner_washer = ring(6,2.65,20,20.8)
    nut = hex_block(8,20.8,24.8,5)
    return (shank.fuse(head).clean(), outer_washer, inner_washer, nut)

def gland_parts():
    # LAPP 53112025 and 52103020 simplified envelopes. Threads are omitted.
    seat = -7.0
    body = ring(10,4.7,seat,seat+12).fuse(hex_block(24,-13,seat,9.4)).clean()
    head = hex_block(24,-22,-13,9.4)
    gasket = ring(12.3,10.0,seat,-6)
    nut = hex_block(24,0,3.5,20)
    return (body.fuse(head).clean(), gasket, nut)

def make_model(count):
    result = []
    def add(name, shape, color):
        assert shape.isValid(), name
        assert all(s.Volume()>0 for s in shape.Solids()), name
        result.append(Part(name,shape,color))
    a = adapter()
    add('VU200 Pipe OD216 ID202 L400', ring(PIPE_OD/2,PIPE_ID/2,BASE+PIPE_GAP,END-BASE-PIPE_GAP), PVC)
    for side, flip, t in [('Blind',False,13),('Cable',True,16)]:
        move = other_end if flip else lambda s:s
        add(f'{side} printed reinforced adapter OD300 socket217_2',move(a),ASA)
        add(f'{side} printed lid retainer',move(lid_retainer(t)),CAP)
        add(f'{side} tube O-ring ID200 CS7 compressed',move(seal_surface(104,22.9,7.1,5.8,200,7.0)),ORANGE)
        add(f'{side} lid O-ring AS568-266 CS3_53 compressed',move(seal_surface(104.5,1.4,4,2.8,202.79,3.53)),ORANGE)
        for j,(x,y) in enumerate(CAP_POINTS,1):
            for label, shape in zip(('Screw','Outer washer','Inner washer','Nut'),cap_fasteners(t)):
                add(f'{side} M5 {label} {j:02}',move(shape.translate((x,y,0))),METAL)
    add('Blind PMMA disc 13mm no penetrations',disk(118,-13,0),PMMA)
    pos = plate_points(count)
    add('Cable PMMA wet face 6mm',other_end(holes(disk(118,-6,0),pos,GLAND_MOUNT_HOLE,-7,1)),PMMA)
    add('Cable PMMA inner reinforcement 10mm',other_end(holes(disk(118,-16,-6),pos,GLAND_TOOL_HOLE,-17,-5)),PMMA_BACK)
    for j,(x,y) in enumerate(pos,1):
        for label,shape,color in zip(('Gland envelope','Face seal','Locknut'),gland_parts(),(GLAND,ORANGE,METAL)):
            add(f'M20 {label} {j:02}',other_end(shape.translate((x,y,0))),color)
    for j,(x,y) in enumerate(ROD_POINTS,1):
        add(f'M8 longitudinal tie rod {j}',disk(4,-13,END+13).translate((x,y,0)),METAL)
        add(f'M8 stop spacer OD15 ID12 L407_6 {j}',ring(7.5,6,BASE+INNER_SEAT_THICK,END-BASE-INNER_SEAT_THICK).translate((x,y,0)),METAL)
        for side,move in [('Blind',lambda s:s),('Cable',other_end)]:
            add(f'{side} M8 outer washer {j}',move(ring(SEAT_OD/2,4.3,-2,0).translate((x,y,0))),METAL)
            seat = ring(SEAT_OD/2,4.3,BASE,BASE+INNER_SEAT_THICK)
            add(f'{side} M8 inner steel load seat {j}',move(seat.translate((x,y,0))),METAL)
            add(f'{side} M8 nut {j}',move(hex_block(13,-8.5,-2,8).translate((x,y,0))),METAL)
    # Only placed bodies are exported. No deliberate thread interference.
    return result

def export_model(count):
    parts = make_model(count)
    asm = cq.Assembly(name=f'VU200 sealed housing {count} gland layout')
    for part in parts:
        asm.add(part.solid,name=part.name,color=cq.Color(*part.color))
    path = OUT/f'{MODEL_PREFIX}_{count}Glands.step'
    asm.export(str(path),exportType='STEP',mode='default')
    imported = cq.importers.importStep(str(path)).solids().vals()
    assert len(imported)==len(parts),(len(imported),len(parts))
    assert all(s.isValid() for s in imported)
    expected = sum(p.solid.Volume() for p in parts)
    assert abs(sum(s.Volume() for s in imported)-expected)<0.05
    print(f'{path} {len(parts)} valid solids {path.stat().st_size} bytes',flush=True)
    return parts

def print_parts():
    return {
        'VU200_SealFit_Adapter_print_2x.stl': adapter(),
        'VU200_SealFit_Blind_Retainer_13mm_print_1x.stl':
            lid_retainer(13).translate((0,0,19)),
        'VU200_SealFit_Cable_Retainer_6plus10mm_print_1x.stl':
            lid_retainer(16).translate((0,0,22))
    }

def export_print_parts():
    for name, shape in print_parts().items():
        assert shape.isValid() and len(shape.Solids()) == 1, name
        bbox = shape.BoundingBox()
        assert abs(bbox.zmin)<1e-5
        path = OUT/name
        assert shape.exportStl(str(path),tolerance=0.015,angularTolerance=0.06)
        print(f'{path} {bbox.xlen:.2f} x {bbox.ylen:.2f} x {bbox.zlen:.2f} mm {path.stat().st_size} bytes',flush=True)

if __name__=='__main__':
    export_print_parts()
    for count in (12,8):
        export_model(count)



