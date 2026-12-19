from pathlib import Path
src=Path('work/build_sealfit.py').read_text(encoding='utf-8-sig')
src=src.replace("MODEL_PREFIX = 'VU200_SealFit'","MODEL_PREFIX = 'VU200_M6_Compact'")
src=src.replace('BOLT_RADIUS = 131.0','''BOLT_RADIUS = 126.0
ROD_HOLE = 6.8
ROD_TOOL_RELIEF = 27.5''')
src=src.replace('(-10,10)','(-8.5,8.5)')
src='\n'.join(line for line in src.split('\n') if 'PILOT_POINTS' not in line)
src=src.replace('[(110.5,17),(144,17),(110.5,40)]','[(110.5,17),(134,17),(110.5,40)]')
src=src.replace('def adapter():\n    base = ring(150,95,0,BASE)', '''def lobe(angle, period, offset, reach, height):
    distance = abs((angle-offset+period/2)%period-period/2)
    return height * (1+cos(pi*distance/reach))/2 if distance<reach else 0.0

def compact_outline(z, height, flange):
    points = []
    for i in range(240):
        angle = 360*i/240
        screw = lobe(angle,45,22.5,12,14)
        rod = lobe(angle,90,0,18,21) if flange else 0
        radius = 124+max(screw,rod)
        points.append(cq.Vector(radius*cos(radians(angle)),radius*sin(radians(angle)),z))
    edge = cq.Edge.makeSpline(points,periodic=True)
    wire = cq.Wire.assembleEdges([edge])
    return cq.Solid.extrudeLinear(wire,[],(0,0,height))

def adapter():
    base = compact_outline(0,BASE,True).cut(disk(95,-1,BASE+1))''')
src=src.replace('holes(body, ROD_POINTS, 10, -1, BASE+1)','holes(body, ROD_POINTS, ROD_HOLE, -1, BASE+1)')
lo=src.index('def lid_retainer(')
hi=src.index('def plate_points(',lo)
src=src[:lo]+'''def lid_retainer(t):
    body = compact_outline(-t-6,t+6,False)
    body = body.cut(disk(109.5,-t-7,1),disk(118.25,-t,1))
    body = holes(body, ROD_POINTS, ROD_TOOL_RELIEF,-t-7,1)
    return holes(body, CAP_POINTS, 5.5,-t-7,1).clean()
    
def m6_inner_seat():
    washer = ring(SEAT_OD/2,3.3,BASE,BASE+INNER_SEAT_THICK)
    pilot = ring(5.85,3.3,BASE+INNER_SEAT_THICK,BASE+INNER_SEAT_THICK+2.5)
    return washer.fuse(pilot).clean()

'''+src[hi:]
src=src.replace('OD300 socket217_2','compact OD290 socket217_2')
src=src.replace('M8 ', 'M6 ')
src=src.replace('disk(4,-13,END+13)','disk(3,-13,END+13)')
src=src.replace('ring(SEAT_OD/2,4.3,-2,0)','ring(SEAT_OD/2,3.3,-2,0)')
src=src.replace('seat = ring(SEAT_OD/2,4.3,BASE,BASE+INNER_SEAT_THICK)','seat = m6_inner_seat()')
src=src.replace('hex_block(13,-8.5,-2,8)','hex_block(10,-7,-2,6)')
src=src.replace('VU200_SealFit_', 'VU200_M6_Compact_')
Path('work/build_m6compact.py').write_text(src,encoding='utf-8')
for kind in ('check','render'):
    source=Path('work/check_sealfit.py' if kind=='check' else 'work/render_vu200_reinforced.py').read_text(encoding='utf-8-sig')
    source=source.replace('build_sealfit','build_m6compact').replace('build_vu200_reinforced','build_m6compact')
    source=source.replace('VU200_Reinforced_preview.png','VU200_M6_Compact_preview.png')
    Path(f'work/{kind}_m6compact.py').write_text(source,encoding='utf-8')
s=Path('work/validate_sealfit_stl.py').read_text(encoding='utf-8-sig')
Path('work/validate_m6compact_stl.py').write_text(s.replace('VU200_SealFit*.stl','VU200_M6_Compact*.stl'),encoding='utf-8')
