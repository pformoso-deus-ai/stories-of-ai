import json, sys, zipfile, collections, time, os
src, out = sys.argv[1], sys.argv[2]
C = collections.Counter
n=0; country=C(); lang=C(); cl=C(); cw=C(); tagc=C(); ctag=C(); nturns=C(); uwords=0; uwords_c=C(); ntags=0
qlists=C()
t0=time.time()
with zipfile.ZipFile(src) as z, z.open('transcripts.jsonl') as f:
    for line in f:
        d=json.loads(line); n+=1
        c=d.get('country') or '??'; l=d.get('language') or '??'
        country[c]+=1; lang[l]+=1; cl[c+'|'+l]+=1
        for w in d.get('content_warnings') or []: cw[w]+=1
        ts=d['turns']; nturns[min(len(ts)//10*10,100)]+=1
        w=sum(len(t['text'].split()) for t in ts if t['role']=='user'); uwords+=w; uwords_c[c]+=w
        for t in d.get('tags') or []:
            ntags+=1
            p=t.get('path') or []
            key='\t'.join([t.get('question',''),t.get('list',''),' > '.join(p),t.get('rank','')])
            tagc[key]+=1
            qlists[t.get('question','')+'\t'+t.get('list','')]+=1
            if len(p)==1: ctag[c+'\t'+t.get('question','')+'\t'+t.get('list','')+'\t'+p[0]]+=1
        if n%20000==0:
            open(out+'.progress','w').write(f'{n} {time.time()-t0:.0f}s')
json.dump(dict(n=n,secs=time.time()-t0,country=country,lang=lang,cl=cl,cw=cw,tagc=tagc,ctag=ctag,nturns=nturns,uwords=uwords,uwords_c=uwords_c,ntags=ntags,qlists=qlists),open(out,'w'),ensure_ascii=False)
open(out+'.progress','w').write(f'DONE {n} {time.time()-t0:.0f}s')
