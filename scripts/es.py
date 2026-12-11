import json,sys,collections
s=json.load(open(sys.argv[1])); N=s['n']; cn=s['country']
g=collections.Counter(); es=collections.Counter(); hisp=collections.Counter()
H=['MX','AR','CO','CL','PE','EC','BO','DO','GT','CR','PY','UY','PA','SV','HN','NI']
nh=sum(cn.get(c,0) for c in H)
for k,v in s['ctag'].items():
    c,q,l,p=k.split('\t'); key=l+' :: '+p
    g[key]+=v
    if c=='ES': es[key]+=v
    if c in H: hisp[key]+=v
rows=[]
for k,v in g.items():
    if v<1500: continue
    gs=100*v/N; e=100*es[k]/cn['ES']; h=100*hisp[k]/nh
    rows.append((e-gs,k,gs,e,h))
rows.sort()
print('ES n',cn['ES'],'LatAm-es n',nh)
print('--- Spain UNDER-indexes (pp vs global | global% ES% LatAm%)')
for r in rows[:12]: print(f'{r[0]:+5.1f}  {r[2]:5.1f} {r[3]:5.1f} {r[4]:5.1f}  {r[1]}')
print('--- Spain OVER-indexes')
for r in rows[-14:][::-1]: print(f'{r[0]:+5.1f}  {r[2]:5.1f} {r[3]:5.1f} {r[4]:5.1f}  {r[1]}')
# dev subtags
print('--- software subtags (any rank)')
c=collections.Counter()
for k,v in s['tagc'].items():
    q,l,p,r=k.split('\t')
    if p.startswith('Software and automation > '): c[q+' :: '+p.split(' > ',1)[1]]+=v
for k,v in c.most_common(18): print(f'{v:6d} {k}')
print('--- sample of level-2 tags under "What went wrong"')
c=collections.Counter()
for k,v in s['tagc'].items():
    q,l,p,r=k.split('\t')
    if l=='What went wrong' and p.count(' > ')==1: c[p]+=v
for k,v in c.most_common(25): print(f'{v:6d} {k}')
