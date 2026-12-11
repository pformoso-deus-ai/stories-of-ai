import json, sys, zipfile, random
src,out,K=sys.argv[1],sys.argv[2],int(sys.argv[3])
rnd=random.Random(20261211); res=[]; n=0
with zipfile.ZipFile(src) as z, z.open('transcripts.jsonl') as f:
    for line in f:
        if b'"content_warnings": []' not in line and b'"content_warnings":[]' not in line: continue
        n+=1
        if len(res)<K: res.append(line)
        else:
            j=rnd.randrange(n)
            if j<K: res[j]=line
rnd.shuffle(res)
with open(out,'wb') as o:
    for l in res: o.write(l)
print('eligible',n,'sampled',len(res))
