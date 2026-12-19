from math import sqrt
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import cadquery as cq
from build_m6_wetouter import (adapter, cap_fasteners, disk, lid_retainer, ring, BASE, CAP_POINTS, ROD_POINTS)

sku_cells = []
book=Path('outputs/VU200_購入一覧_指定分.xlsx')
with ZipFile(book) as z:
    root=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
    ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    for link in root.findall('m:hyperlinks/m:hyperlink',ns):
        sku_cells.append(link.attrib['ref'])
assert sku_cells == [f'E{i}' for i in range(7,18)]

EPS=1e-4
def vol(a,b):
    return a.intersect(b).Volume()
def assert_state(label,a,b,expected=False):
    result=vol(a,b)
    assert (result>EPS)==expected,(label,result,expected)
    return round(result,5)

a=adapter()
for x,y in ROD_POINTS:
    assert_state('M6 major diameter through printed flange',disk(3,-1,21).translate((x,y,0)),a)
    for hole in (6.5,6.8):
        assert_state('M6 major diameter through actual washer',disk(3,-3,1),ring(10,hole/2,-2,0))
    assert_state('M6 external washer centered vs plate',ring(10,3.25,-2,0).translate((x,y,0)),disk(118,-16,0))
assert_state('M6 washer shifted radially inward 0.8',ring(10,3.4,-2,0).translate((128.5-.8,0,0)),disk(118,-16,0),True)
for t in (13,16):
    support=lid_retainer(t)
    for x,y in CAP_POINTS:
        shaft=disk(2.5,-t-8,20.9).translate((x,y,0))
        assert_state('M5 through flange',shaft,a)
        assert_state('M5 through retainer',shaft,support)
    assert_state('236 mm disc in bracket',disk(118,-t,0),support)
    assert_state('236.6 mm disc in bracket',disk(118.3,-t,0),support,True)
    assert_state('sheet thicker by 0.2 at fixed retainer location',disk(118,-t-.2,0),support,True)
print('CAD tests passed for centered M6 hardware, M5 paths, nominal lids, and predicted adverse cases.',flush=True)
for name,design,low,high in [('blind',13,12.2,14.4),('laminated',16,14.1,17.9)]:
    nominal_projection=50-(design+6+.8+20+.8+4)
    print(name,'thickness limits',low,high,'max shortfall',round(design-low,2),'max overrun',round(high-design,2),
          'M5 projection nominal',round(nominal_projection,2),'at thick upper bound',round(nominal_projection-(high-design),2),flush=True)
for n,r0,r1,z,cs0,cs1,ids,retainer_id in [
 ('tube',99.75,108.6,5.8,6.85,7.15,(198.51,201.49),199.5),
 ('lid',102.5,107.7,2.8,3.43,3.63,(201.64,203.94),205)]:
    def stretched(d,id0):
        return d*sqrt((id0+d)/(max(id0,retainer_id)+d))
    small=stretched(cs0,ids[0])
    big=stretched(cs1,ids[1])
    print(n,'effective CS range',round(small,3),round(big,3),'squeeze mm with nominal groove depth',round(small-z,3),round(big-z,3),
          'widest free OD',round(ids[1]+2*cs1,3),'groove OD',r1*2,flush=True)
