import struct, collections, math
b=open('work/model.stl','rb').read()
tri=[tuple(zip(*[iter(t[3:12])]*3)) for t in struct.iter_unpack('<12fH',b[84:])]
p=set(v for t in tri for v in t)
print(len(tri),[(min(v[i] for v in p),max(v[i] for v in p)) for i in range(3)])
for i in range(3): print(i,collections.Counter(round(v[i],4) for v in p).most_common(15))
for z,n in collections.Counter(round(v[2],4) for v in p).most_common(25): print(z,n,collections.Counter(round(math.hypot(x,y),4) for x,y,k in p if round(k,4)==z).most_common(15))
