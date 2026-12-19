exec(open('work/section.py').read().split('for a in [.002')[0])
from pathlib import Path
from xml.etree import ElementTree
V=lambda d,ID: math.pi**2*d*d*(ID+d)/4
for ID,OD,h,d,ring in [(199.5,214.5,6,7.5,200),(199.5,214.5,5.75,7.5,200),(204,215,2.8,7.5,200),(199.5,217.5,6,7.5,200),(199.5,219.5,5.8,7.5,200),(199.5,219.5,5.55,7.5,200),(199.5,219.5,6.05,7.5,200),(199.5,219.5,5.8,7,200)]:
 print(ID,OD,h,d,round(100*(1-h/d),2),round(100*V(d,ring)/(math.pi*h*(OD**2-ID**2)/4),2))
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="650" viewBox="0 0 1100 650" font-family="Yu Gothic, Meiryo, sans-serif">','<rect width="1100" height="650" fill="#f8fafc"/>']
def label(x,y,s,size=18,color='#172d45'):
 parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{s}</text>')
def rect(x,y,w,h,fill,opacity=1,stroke='none'):
 parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" opacity="{opacity}" stroke="{stroke}"/>')
def line(x,y,x2,y2,c='#183d55',w=2,dash=''):
 parts.append(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" stroke-dasharray="{dash}"/>')
label(38,48,'VU200とOリングの軸断面',32)
label(38,80,'管軸から外に向かう片側を表示。STLは1単位＝1 mmとして換算。')
for a,b in [(30,505),(565,505)]: rect(a,105,b,459,'white',1,'#dbe4ec')
label(48,137,'STL断面（周方向 13.2°）',21)
label(585,137,'深い溝に管とリングを重ねた仮想断面',21)
label(585,164,'管下端と溝底の間隔を 6.0 mm と仮定',16)
X=lambda r: 64+(r-93)*8
Y=lambda z: 534-(z-47)*6.85
for (r,z),(R,Z) in section(.23): line(X(r),Y(z),X(R),Y(Z))
label(59,193,'Z = 100',15)
label(190,356,'Z = 70、深い溝の底',16)
label(190,512,'Z = 50、反対側の面',16)
label(190,538,'浅い溝の底は Z = 52.8',16)
label(345,200,'半径方向 →',16)
C=lambda r: 599+(r-97)*27
D=lambda z: 483-(z-70)*27
rect(C(97),D(70),27*17,25,'#b5c9da')
rect(C(97),D(80),27*2.75,270,'#b5c9da')
rect(C(107.25),D(80),27*6.75,270,'#b5c9da')
rect(C(101),D(80.7),189,27*4.7,'#2585bf',.32,'#10669a')
rect(C(107.25),D(80),27*.75,27*4,'#d7373d',.82)
parts.append(f'<circle cx="{C(103.75)}" cy="{D(73.75)}" r="{3.75*27}" fill="#eeaa42" fill-opacity=".34" stroke="#bf7210" stroke-width="2" stroke-dasharray="5 4"/>')
line(C(99.75),D(70),C(107.25),D(70))
label(846,204,'赤：管と溝壁の重なり',15,'#a4262b')
line(914,210,C(107.625),D(78),'#a4262b',1)
label(596,528,'溝内縁 r99.75 / 外縁 r107.25 mm',16)
label(596,550,'管内周 r101 / 外周 r108 mm（基準寸法）',16)
label(38,600,'青：VU200　橙：自由形状のOリング（つぶす前）　灰：アタッチメント',16)
label(38,628,'右図の重なりは干渉量の説明用。組立後の変形や接触圧は表していません。',16)
parts.append('</svg>')
p=Path('outputs/VU200-section.svg')
p.write_text('\n'.join(parts),encoding='utf-8')
ElementTree.parse(p)
print(p.resolve())
