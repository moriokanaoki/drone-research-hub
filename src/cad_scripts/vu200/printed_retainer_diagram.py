import math as m
from pathlib import Path
from xml.etree import ElementTree
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="725" viewBox="0 0 1100 725" font-family="Meiryo, sans-serif">',
'<defs><marker id="arrow" markerWidth="9" markerHeight="7" refX="8" refY="3.5" orient="auto"><path d="M0 0L9 3.5L0 7Z" fill="#22648a"/></marker></defs>',
'<rect width="1100" height="725" fill="#f8fafc"/>']
def text(x,y,v,n=16,c='#17324a',anchor='start'):
 s.append(f'<text x="{x}" y="{y}" font-size="{n}" fill="{c}" text-anchor="{anchor}">{v}</text>')
def rect(x,y,w,h,c,stroke='none'):
 s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" stroke="{stroke}"/>')
def line(x,y,a,b,c='#22648a',w=2,arrow=False):
 s.append(f'<line x1="{x}" y1="{y}" x2="{a}" y2="{b}" stroke="{c}" stroke-width="{w}"'+(' marker-end="url(#arrow)"' if arrow else '')+'/>')
def circ(x,y,r,c,st,w=1,dash=''):
 s.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" stroke="{st}" stroke-width="{w}" stroke-dasharray="{dash}"/>')
text(36,48,'VU200水密容器　締結とグランド配置',30)
text(36,80,'軸断面は模式図。下段の穴配置は蓋の中心を基準とする検討用寸法。')
rect(30,101,1040,258,'white','#dce5ec')
text(48,131,'軸断面　管を引き合わせる部材と、蓋を固定する別体の3Dプリント部品を別に設ける',18)
for y in [201,249]:
 rect(329,y,438,9,'#207eab')
for x in [234,767]:
 for y in [178,241]: rect(x,y,89,37,'#9eafbd')
for x in [209,856]: rect(x,186,25,82,'#9ed9ef','#377996')
for x in [194,881]:
 for y in [188,254]: rect(x,y,15,13,'#8e65a3')
for x in [234,310,780,856]:
 for y in [195,258]: circ(x,y,5.5,'#ffac31','#954b0a',1.5)
for y in [181,273]:
 line(211,y,879,y,'#374858',4)
 for x in [230,856]: rect(x,y-7,4,14,'#536a7b')
 for x in [217,860]: rect(x,y-6,13,12,'#374858')
for y in [213,227,241]: rect(866,y-3,37,6,'#425b6e')
for source,dest in [(135,190),(962,908)]: line(source,226,dest,226,w=3,arrow=True)
text(53,214,'外水圧',16);text(974,214,'外水圧',16)
text(548,162,'外周の通しタイロッド（4本のうち2本を表示）・両端を外側のナットで締結',15,anchor='middle')
text(548,236,'VU200　容器内',19,anchor='middle')
text(48,313,'アクリル蓋・穴なし',16)
text(810,313,'アクリル蓋・グランド側',16)
text(48,341,'橙：Oリング4か所（各リングは断面の上下に現れます）',15)
text(660,341,'紫：別体の印刷製蓋押さえ（形状は仮）',15)
for x,n,r in [(278,8,60),(816,12,70)]:
 rect(x-248,379,496,316,'white','#dce5ec')
 text(x,411,f'グランド {n}個　PCD φ{r*2} mm',20,anchor='middle')
 cy=537; scale=.98
 circ(x,cy,102*scale,'#f4fafc','#3a7892',1.4)
 circ(x,cy,95*scale,'none','#899aa8',1,'5 4')
 circ(x,cy,r*scale,'none','#b8c7d0',1,'4 4')
 for i in range(n):
  a=2*m.pi*i/n-m.pi/2
  circ(x+r*m.cos(a)*scale,cy+r*m.sin(a)*scale,10.25*scale,'#53add4','#245c7a',1.4)
 text(x,664,'仮の下穴 φ20.5 mm・周方向等配',15,anchor='middle')
 text(x,685,'実線 φ204：溝の内縁　破線 φ190：開口',14,anchor='middle')
s.append('</svg>')
p=Path('outputs/VU200-printed-lid-retainer.svg')
p.write_text('\n'.join(s),encoding='utf-8')
ElementTree.parse(p)
print(p.resolve())

