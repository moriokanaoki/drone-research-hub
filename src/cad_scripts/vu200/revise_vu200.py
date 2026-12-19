from pathlib import Path
p=Path('work/build_vu200.py')
s=p.read_text(encoding='utf-8-sig')
s=s.replace('BOLT_RADIUS = 131.0','''BOLT_RADIUS = 131.0
INNER_SEAT_THICK = 2.0
SEAT_OD = 24.0
RIB_ANGLES = [a+offset for a in (0,90,180,270) for offset in (-10,10)]''')
s=s.replace('def adapter():','''def adapter_ribs():
    profile = (cq.Sketch().polygon([(110.5,17),(144,17),(110.5,40)])
               .vertices().fillet(2.0).finalize())
    rib = cq.Workplane('XZ').placeSketch(profile).extrude(3.0,both=True).val()
    return [rib.rotate((0,0,0),(0,0,1),angle) for angle in RIB_ANGLES]

def adapter():''')
s=s.replace('body = base.fuse(socket).clean()','body = base.fuse(socket,*adapter_ribs()).clean()')
s=s.replace('printed adapter OD300 socket216_5','printed reinforced adapter OD300 socket216_5')
s=s.replace('ring(7,4.25,BASE,END-BASE)','ring(7,4.25,BASE+INNER_SEAT_THICK,END-BASE-INNER_SEAT_THICK)')
s=s.replace('ID8_5 L412_4','ID8_5 L408_4')
s=s.replace("add(f'{side} M8 washer {j}',move(ring(12,4.3,-2,0).translate((x,y,0))),METAL)","""add(f'{side} M8 outer washer {j}',move(ring(SEAT_OD/2,4.3,-2,0).translate((x,y,0))),METAL)
            seat = ring(SEAT_OD/2,4.3,BASE,BASE+INNER_SEAT_THICK)
            add(f'{side} M8 inner steel load seat {j}',move(seat.translate((x,y,0))),METAL)""")
s=s.replace("VU200_Assembly_{count}Glands.step","VU200_Reinforced_{count}Glands.step")
Path('work/build_vu200_reinforced.py').write_text(s,encoding='utf-8')
for stem in ('check','render'):
 src=Path(f'work/{stem}_vu200.py').read_text(encoding='utf-8-sig')
 src=src.replace('from build_vu200 import','from build_vu200_reinforced import')
 src=src.replace('VU200_Assembly_preview.png','VU200_Reinforced_preview.png')
 if stem=='render':
  src=src.replace('camera.SetPosition(820,500,810)','camera.SetPosition(920,635,535)').replace('camera.SetParallelScale(240)','camera.SetParallelScale(250)')
 Path(f'work/{stem}_vu200_reinforced.py').write_text(src,encoding='utf-8')
