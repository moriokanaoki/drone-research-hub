import math as m, struct, zipfile, glob
p=next(p for p in glob.glob('C:/Users/naoki/Downloads/*.f3d') if '1.f3d' not in p)
with zipfile.ZipFile(p) as z:
 for n in z.namelist():
  if not ('BulkStream' in n or '.smb' in n):continue
  continue
  print(n.rsplit('/',1)[-1],[(x,b.count(struct.pack('<d',x)),b.count(struct.pack('<f',x))) for x in [10.725,10.825,21.45,21.65,9.975,10.2,10.75,.28,3.0]])
a=105; E=3000; nu=.35
for t in [8,10,12,15,18,20,22,25,30]:
 q=.0981; D=E*t**3/(12*(1-nu**2))
 w=q*a**4/(64*D)*(5+nu)/(1+nu)
 s=3*(3+nu)*q*a*a/(8*t*t)
 print(t,round(w,3),round(s,2),[(h,round(w*h/10,3),round(s*h/10,2)) for h in [1,3,5]])
for count,r in [(8,60),(12,70)]:
 print(count,2*r*m.sin(m.pi/count),95-r-10.25,102-r-10.25)
for d,rid,w,h,mid in [(7.5,200,8.5,6.2,208),(3.53,204,5.5,2.8,209.5),(3.5,204,5.5,2.8,209.5),(3.5,204,5.5,2.65,209.5),(3.5,204,5.5,2.95,209.5)]:
 print(d,h,100*(1-h/d),100*m.pi*d*d/4*(rid+d)/(w*h*mid))
