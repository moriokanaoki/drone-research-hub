from pathlib import Path
from math import pi
p=Path("work/build_vu200_reinforced.py")
s=p.read_text(encoding="utf-8-sig")
s=s.replace("PIPE_GAP = 6.2","PIPE_GAP = 5.8")
s=s.replace("('Blind',False,12),('Cable',True,15)","('Blind',False,13),('Cable',True,16)")
s=s.replace("seal_surface(104,23.1,7.8,6.2,200,7.5)","seal_surface(104,22.9,7.1,5.8,200,7.0)")
s=s.replace("seal_surface(104,1.4,4,2.8,204,3.53)","seal_surface(104,1.4,4,2.8,202.79,3.53)")
s=s.replace("disk(118,-12,0)","disk(118,-13,0)").replace("disk(118,-15,-6)","disk(118,-16,-6)")
s=s.replace("ring(7,4.25,BASE+","ring(7.5,6,BASE+")
s=s.replace("27,0,4,20","24,0,3,20")
s=s.replace("20.5,-7,1","20.2,-7,1")
Path("work/build_procurement_envelope.py").write_text(s,encoding="utf-8")
check=Path("work/check_vu200_reinforced.py").read_text(encoding="utf-8-sig").replace("build_vu200_reinforced","build_procurement_envelope")
Path("work/check_procurement_envelope.py").write_text(check,encoding="utf-8")
def cases(label,ds,ids,hs,width,mid):
 f=lambda d,i,h:100*pi*d*d/4*(i+d)/(width*h*mid)
 sq=lambda d,h:100*(1-h/d)
 print(label, [round(x,2) for x in [sq(ds[0],hs[1]),sq(ds[1],hs[0]),f(ds[0],ids[0],hs[1]),f(ds[1],ids[1],hs[0])]])
cases('7mm purchase', (6.85,7.15),(198.51,201.49),(5.70,5.90),8.50,208)
cases('7.5mm illustrative tolerances current STEP', (7.35,7.65),(198.5,201.5),(6.10,6.30),8.50,208)
cases('lid EPDM broad ID allowance', (3.43,3.63),(200.51,205.07),(2.75,2.85),5.50,209.5)
I=pi*(15**4-12**4)/64
print("Euler",pi*pi*193000*I/407.6**2,"spacer nominal MPa at 2kN",2000/(pi*(15**2-12**2)/4))
