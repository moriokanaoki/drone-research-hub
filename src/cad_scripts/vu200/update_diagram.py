from pathlib import Path
from xml.etree import ElementTree
p=Path('work/enclosure_diagram.py')
s=p.read_text(encoding='utf-8-sig')
s=s.replace("for y in [168,279]:\n rect(234,y,622,8,'#47637a')\n","")
s=s.replace("for x in [209,856]: rect(x,179,25,99,'#9ed9ef','#377996')","for x in [209,856]: rect(x,186,25,82,'#9ed9ef','#377996')")
s=s.replace("for y in [174,266]: rect(x,y,15,19,'#526f82')","for y in [188,254]: rect(x,y,15,13,'#526f82')")
s=s.replace("for y in [190,266]: circ", "for y in [195,258]: circ")
s=s.replace("for y in [213,227,241]:",'''for y in [181,273]:
 line(211,y,879,y,'#374858',4)
 for x in [230,856]: rect(x,y-7,4,14,'#536a7b')
 for x in [217,860]: rect(x,y-6,13,12,'#374858')
for y in [213,227,241]:''')
s=s.replace("引張部材（周方向4本のうち2本を表示）","外周の通しタイロッド（4本のうち2本を表示）・両端を外側のナットで締結")
s=s.replace("VU200-assembly-and-glands.svg","VU200-tie-rods-and-glands.svg")
p=Path('work/tie_rods_diagram.py')
p.write_text(s,encoding='utf-8')
