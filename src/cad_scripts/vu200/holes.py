exec(open('work/inspect_stl.py').read().split('print(len(tri)')[0])
from collections import defaultdict
edges=defaultdict(set)
for t in tri:
 for u,v in zip(t,t[1:]+t[:1]):
  if all(abs(q[2]-50)<.0001 and 120<math.hypot(*q[:2])<145 for q in (u,v)):
   edges[u].add(v);edges[v].add(u)
while edges:
 start=next(iter(edges)); pending=[start]; done=set()
 while pending:
  u=pending.pop()
  if u in done:continue
  done.add(u);pending.extend(edges.pop(u,set())-done)
 if len(done)<4:continue
 x=sum(u[0] for u in done)/len(done);y=sum(u[1] for u in done)/len(done)
 rr=[math.hypot(u[0]-x,u[1]-y) for u in done]
 print(len(done),round(x,3),round(y,3),round(math.hypot(x,y),3),round(min(rr),3),round(max(rr),3))
