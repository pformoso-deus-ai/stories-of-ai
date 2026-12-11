import json, sys, zipfile, collections, re, time
src=sys.argv[1]
PRE={
 'en': r"\b(?:i am|i'm|i’m|i work as|i have been working as|i've been working as|my job is|working as|my work as|my role as)\s+(?:an?\s+|the\s+)?",
 'es': r"\b(?:soy|trabajo como|trabajo de|me dedico a ser)\s+(?:un\s+|una\s+)?",
 'pt': r"\b(?:sou|trabalho como|atuo como)\s+(?:um\s+|uma\s+)?",
 'fr': r"\b(?:je suis|je travaille comme|en tant que|je travaille en tant que)\s+(?:un\s+|une\s+)?",
 'de': r"\b(?:ich bin|ich arbeite als|als)\s+(?:ein\s+|eine\s+|einer\s+)?",
}
RX={k:re.compile(v+r"((?:[\w\-/]+\s+){0,3}[\w\-/]+)",re.I) for k,v in PRE.items()}
LEX="""developer engineer programmer teacher professor student designer writer lawyer attorney doctor nurse researcher scientist analyst manager consultant founder entrepreneur freelancer artist musician translator accountant architect marketer journalist physician therapist psychologist pharmacist retired unemployed ceo cto owner editor salesperson driver mechanic electrician farmer copywriter illustrator photographer admin administrator technician tutor lecturer dentist paralegal recruiter
desarrollador desarrolladora programador programadora ingeniero ingeniera profesor profesora docente maestro maestra estudiante diseñador diseñadora escritor escritora abogado abogada médico médica enfermero enfermera investigador investigadora analista gerente consultor consultora emprendedor emprendedora autónomo autónoma artista músico traductor traductora contador contadora contable arquitecto arquitecta periodista psicólogo psicóloga jubilado jubilada
desenvolvedor desenvolvedora engenheiro engenheira estudante advogado advogada pesquisador pesquisadora empresário
développeur développeuse ingénieur ingénieure enseignant enseignante professeur étudiant étudiante avocat avocate médecin chercheur chercheuse infirmier infirmière retraité retraitée
entwickler entwicklerin ingenieur ingenieurin lehrer lehrerin arzt ärztin anwalt forscher rentner softwareentwickler""".split()
LEX=set(LEX)
n=collections.Counter(); hit=collections.Counter(); occ=collections.Counter(); es_n=0; es_hit=0; occ_es=collections.Counter()
ex=[]
with zipfile.ZipFile(src) as z, z.open('transcripts.jsonl') as f:
    for line in f:
        d=json.loads(line); l=d.get('language')
        if l not in RX: n['other']+=1; continue
        n[l]+=1
        txt=' '.join(t['text'] for t in d['turns'] if t['role']=='user').lower()
        found=None
        for m in RX[l].finditer(txt):
            ws=[w for w in re.split(r'[\s/\-]+',m.group(1)) if w in LEX]
            if ws: found=ws[0]; break
        isES=d.get('country')=='ES'
        if isES: es_n+=1
        if found:
            hit[l]+=1; occ[found]+=1
            if isES: es_hit+=1; occ_es[found]+=1
print('interviews by lang tested',dict(n))
for l in RX: print(l, n[l], hit[l], f'{100*hit[l]/max(n[l],1):.1f}%')
T=sum(n[l] for l in RX); H=sum(hit.values())
print('TOTAL tested',T,'declared',H,f'{100*H/T:.1f}%')
print('Spain (5 langs)',es_n,es_hit,f'{100*es_hit/max(es_n,1):.1f}%', occ_es.most_common(12))
print(occ.most_common(45))
