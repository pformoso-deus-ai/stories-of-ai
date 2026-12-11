import json,sys,re,collections,math,csv,os
work=sys.argv[1]
lab={}
for l in open(os.path.join(work,'labels_all.txt')):
    p=l.split()
    if len(p)==3:
        assert int(p[0]) not in lab, p; lab[int(p[0])]=(p[1],p[2])
assert sorted(lab)==list(range(500)), (len(lab), [i for i in range(500) if i not in lab][:10])
PRE={'en': r"\b(?:i am|i'm|i’m|i work as|i have been working as|i've been working as|my job is|working as|my work as|my role as)\s+(?:an?\s+|the\s+)?",'es': r"\b(?:soy|trabajo como|trabajo de|me dedico a ser)\s+(?:un\s+|una\s+)?",'pt': r"\b(?:sou|trabalho como|atuo como)\s+(?:um\s+|uma\s+)?",'fr': r"\b(?:je suis|je travaille comme|en tant que|je travaille en tant que)\s+(?:un\s+|une\s+)?",'de': r"\b(?:ich bin|ich arbeite als|als)\s+(?:ein\s+|eine\s+|einer\s+)?"}
RX={k:re.compile(v+r"((?:[\w\-/]+\s+){0,3}[\w\-/]+)",re.I) for k,v in PRE.items()}
LEX=set("""developer engineer programmer teacher professor student designer writer lawyer attorney doctor nurse researcher scientist analyst manager consultant founder entrepreneur freelancer artist musician translator accountant architect marketer journalist physician therapist psychologist pharmacist retired unemployed ceo cto owner editor salesperson driver mechanic electrician farmer copywriter illustrator photographer admin administrator technician tutor lecturer dentist paralegal recruiter desarrollador desarrolladora programador programadora ingeniero ingeniera profesor profesora docente maestro maestra estudiante diseñador diseñadora escritor escritora abogado abogada médico médica enfermero enfermera investigador investigadora analista gerente consultor consultora emprendedor emprendedora autónomo autónoma artista músico traductor traductora contador contadora contable arquitecto arquitecta periodista psicólogo psicóloga jubilado jubilada desenvolvedor desenvolvedora engenheiro engenheira estudante advogado advogada pesquisador pesquisadora empresário développeur développeuse ingénieur ingénieure enseignant enseignante professeur étudiant étudiante avocat avocate médecin chercheur chercheuse infirmier infirmière retraité retraitée entwickler entwicklerin ingenieur ingenieurin lehrer lehrerin arzt ärztin anwalt forscher rentner softwareentwickler""".split())
rows=[]
for i,line in enumerate(open(os.path.join(work,'pilot.jsonl'),encoding='utf-8')):
    d=json.loads(line); l=d['language']; rx=False
    if l in RX:
        txt=' '.join(t['text'] for t in d['turns'] if t['role']=='user').lower()
        for m in RX[l].finditer(txt):
            if any(w in LEX for w in re.split(r'[\s/\-]+',m.group(1))): rx=True; break
    sw=any(t.get('path')==['Software and automation'] and t['question']=='The last thing they used AI for' for t in d['tags'])
    rows.append(dict(idx=i,id=d['id'],country=d['country'],language=l,family=lab[i][0],evidence=lab[i][1],regex_hit=int(rx),uses_software=int(sw)))
n=len(rows)
def wil(k,n,z=1.96):
    p=k/n; den=1+z*z/n; c=(p+z*z/(2*n))/den; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return f'{100*p:.1f}% (IC95 {100*(c-h):.0f}-{100*(c+h):.0f}%)'
known=[r for r in rows if r['family']!='UNK']
print('n',n,'con familia',len(known),wil(len(known),n))
E=sum(r['evidence']=='E' for r in rows); I=sum(r['evidence']=='I' for r in rows)
print('explicita',E,wil(E,n),'| implicita',I,wil(I,n))
rxh=sum(r['regex_hit'] for r in rows); print('regex hit en la muestra',rxh,wil(rxh,n),'| regex y con familia',sum(r['regex_hit'] and r['family']!='UNK' for r in rows))
c=collections.Counter(r['family'] for r in rows)
print('familias:')
for k,v in c.most_common(): print(f'  {k:4s} {v:4d} {100*v/n:5.1f}%   E={sum(1 for r in rows if r["family"]==k and r["evidence"]=="E")}')
g=lambda l: l if l in('en','es','pt','fr','de','ja') else 'otros'
bl=collections.defaultdict(lambda:[0,0])
for r in rows: bl[g(r['language'])][0]+=1; bl[g(r['language'])][1]+=r['family']!='UNK'
print('por idioma:',{k:f'{v[1]}/{v[0]}={100*v[1]/v[0]:.0f}%' for k,v in sorted(bl.items(),key=lambda x:-x[1][0])})
es=[r for r in rows if r['country']=='ES']; print('España en muestra',len(es),[ (r['family'],r['evidence']) for r in es])
sw=[r for r in rows if r['uses_software']]; print('ultimo uso=software',len(sw),'de ellos familia SW',sum(r['family']=='SW' for r in sw),'UNK',sum(r['family']=='UNK' for r in sw),'otras',sum(r['family'] not in('SW','UNK') for r in sw))
print('familia SW total',c['SW'],'| SW cuyo ultimo uso no es software',sum(r['family']=='SW' and not r['uses_software'] for r in rows))
with open(os.path.join(work,'piloto_profesiones_500.csv'),'w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
