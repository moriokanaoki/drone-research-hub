exec(open('work/holes.py').read().split('while edges:')[0])
for z in [50,56.6667,63.3333,70]:
 for c in [(131,0),(92.631,92.631)]:
  print(z,c,sorted({round(math.hypot(x-c[0],y-c[1]),3) for x,y,k in p if abs(k-z)<.001 and math.hypot(x-c[0],y-c[1])<6}))
