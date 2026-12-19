from pathlib import Path
src=Path('work/build_procurement_envelope.py').read_text(encoding='utf-8-sig')
src=src.replace("SOCKET_DEPTH = 30.0","""SOCKET_DEPTH = 30.0
SOCKET_OD = 217.2
SOCKET_ID = 199.5
SOCKET_LEAD = 0.6
LID_GROOVE_ID = 205.0
LID_GROOVE_OD = 215.4
LID_GROOVE_DEPTH = 2.80
GLAND_MOUNT_HOLE = 20.2
GLAND_TOOL_HOLE = 34.0
MODEL_PREFIX = 'VU200_SealFit'""")
src=src.replace("""    body = body.cut(ring(108.25,99.75,BASE,BASE+SOCKET_DEPTH+1))
    body = body.cut(ring(107.5,102,-1,2.8))""","""    socket_top = BASE + SOCKET_DEPTH
    body = body.cut(ring(SOCKET_OD/2,SOCKET_ID/2,BASE,socket_top+1))
    lead = cq.Solid.makeCone(
        SOCKET_OD/2, SOCKET_OD/2+SOCKET_LEAD, SOCKET_LEAD,
        (0,0,socket_top-SOCKET_LEAD)
    ).cut(disk(SOCKET_ID/2,socket_top-SOCKET_LEAD-1,socket_top+1))
    body = body.cut(lead)
    body = body.cut(ring(LID_GROOVE_OD/2,LID_GROOVE_ID/2,-1,LID_GROOVE_DEPTH))""")
start=src.index('def compressed_o_ring(')
end=src.index('def seal_surface(',start)
src=src[:start]+src[end:]
start=src.index('def cap_fasteners(')
end=src.index('def make_model(',start)
src=src[:start]+'''def cap_fasteners(t):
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

'''+src[end:]
src=src.replace('socket216_5','socket217_2').replace('ID200 CS7_5','ID200 CS7').replace('ID204 CS3_53','AS568-266 CS3_53').replace('seal_surface(104,1.4','seal_surface(104.5,1.4').replace("('Screw','Washer','Nut')","('Screw','Outer washer','Inner washer','Nut')").replace('disc 12mm','disc 13mm').replace('reinforcement 9mm','reinforcement 10mm').replace(',pos,20.2,-7,1)',',pos,GLAND_MOUNT_HOLE,-7,1)').replace(',pos,32,-16,-5)',',pos,GLAND_TOOL_HOLE,-17,-5)').replace('OD14 ID8_5 L408_4','OD15 ID12 L407_6').replace("f'VU200_Reinforced_{count}Glands.step'","f'{MODEL_PREFIX}_{count}Glands.step'")
src=src.replace("""if __name__=='__main__':
    for count in (12,8):
        export_model(count)""","""def print_parts():
    return {
        'VU200_SealFit_Adapter_print_2x.stl': adapter(),
        'VU200_SealFit_Blind_Retainer_13mm_print_1x.stl':
            lid_retainer(13).rotate((0,0,0),(1,0,0),180).translate((0,0,-19)),
        'VU200_SealFit_Cable_Retainer_6plus10mm_print_1x.stl':
            lid_retainer(16).rotate((0,0,0),(1,0,0),180).translate((0,0,-22))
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
        export_model(count)""")
Path('work/build_sealfit.py').write_text(src,encoding='utf-8')
check=Path('work/check_procurement_envelope.py').read_text(encoding='utf-8-sig')
check=check.replace('build_procurement_envelope','build_sealfit').replace(')-32',')-34').replace(')-16',')-17')
Path('work/check_sealfit.py').write_text(check,encoding='utf-8')
