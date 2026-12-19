exec(open('work/inspect_stl.py').read().split('print(len(tri)')[0])
def section(a):
 c,s=math.cos(a),math.sin(a)
 seg=[]
 for t in tri:
  u=[(x*c+y*s,-x*s+y*c,z) for x,y,z in t]
  hit=[]
  for (r,v,z),(R,V,Z) in zip(u,u[1:]+u[:1]):
   if v*V<0:
    f=v/(v-V); hit.append((r+f*(R-r),z+f*(Z-z)))
  if len(hit)==2 and min(r for r,z in hit)>0: seg.append(hit)
 return seg
for a in [.002,.23,.92]:
 seg=section(a)
 print(a, sorted({round(r,4) for pair in seg for r,z in pair if 94<r<113}))
 for pair in seg:
  if all(94<r<113 for r,z in pair): print([(round(r,4),round(z,4)) for r,z in pair])
