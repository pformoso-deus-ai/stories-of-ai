import json, sys, re
src,a,b=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
STRONG=re.compile(r"(?:\bmy (?:job|work|company|clients?|customers?|students?|patients?|boss|team|colleagues?|coworkers?|career|profession|business|thesis|employer|practice|firm|startup|studio|classes|degree|major)\b|\bi work\b|\bi(?:'m| am|’m) an? \b|\bas an? \w+|\bfor work\b|\bat work\b|\bfreelanc|\bretired\b|\bunemployed\b|\bself[- ]employed\b|\bmi (?:trabajo|empresa|negocio|jefe|equipo|carrera|profesi[oó]n|tesis|consulta|despacho)\b|\bmis (?:clientes|alumnos|estudiantes|pacientes|compañeros)\b|\bsoy (?:un |una )?\w+|\btrabajo (?:como|de|en)\b|\bjubilad|\bautónom|\bmeu (?:trabalho|emprego|negócio|chefe|escritório)\b|\bminha (?:empresa|profissão|carreira|equipe)\b|\bmeus (?:clientes|alunos|pacientes)\b|\bsou (?:um |uma )?\w+|\btrabalho (?:como|com|na|no|em)\b|\baposentad|\bje suis (?:un |une )?\w+|\bmon (?:travail|métier|boulot|entreprise|équipe|patron)\b|\bmes (?:clients|élèves|étudiants|patients|collègues)\b|\ben tant que\b|\bretraité|\bich bin \w+|\bich arbeite\b|\bmeine? (?:arbeit|beruf|firma|job|kunden|schüler|kollegen|team|unternehmen|studium)\b|\bals \w+|\bberuflich|\bsono un[ao']? ?\w+|\bil mio lavoro\b|\blavoro (?:come|in|nel|per)\b|\bi miei (?:clienti|studenti|pazienti|colleghi)\b|\bla mia (?:azienda|professione)\b|仕事|会社|業務|職場|勤務|学生|教師|教員|エンジニア|フリーランス|退職|自営|同僚|회사|직장|업무|직업|학생|교사|개발자|엔지니어|프리랜서|은퇴|동료|工作|公司|职业|職業|学生|學生|老师|老師|工程师|工程師|同事|退休|я работаю|моя работа|работаю|по професси|мои (?:клиент|студент|ученик)|я (?:программист|разработчик|инженер|студент|врач|юрист|учитель|дизайнер)|saya (?:bekerja|seorang)|pekerjaan saya|mahasiswa|klien saya)", re.I)
WEAK=re.compile(r"(?:\b(?:job|career|profession|company|clients?|students?|patients?|colleagues?|employ\w+|teach\w*|engineer\w*|developer|lawyer|nurse|research\w*|university|business|office|industry|workplace|empresa|clientes?|alumnos|pacientes|docen\w+|ingenier\w+|abogad\w+|universidad|negocio|oficina|trabajo|trabalho|travail|entreprise|arbeit|lavoro|azienda)\b)", re.I)
def windows(txt, rx, k, w=75, used=None):
    used=used or []; out=[]
    for m in rx.finditer(txt):
        s,e=max(0,m.start()-w),min(len(txt),m.end()+w)
        if any(s<ue and e>us for us,ue in used): continue
        used.append((s,e)); out.append(txt[s:e])
        if len(out)>=k: break
    return out,used
with open(src,encoding='utf-8') as f:
    for i,line in enumerate(f):
        if i<a or i>=b: continue
        d=json.loads(line)
        ut=[t['text'].replace('\n',' ').strip() for t in d['turns'] if t['role']=='user']
        q1=ut[1][:200] if len(ut)>1 else ''
        rest=' ¶ '.join(ut[1:])
        body=rest[len(q1):]
        ws,used=windows(body,STRONG,3)
        if len(ws)<3:
            w2,used=windows(body,WEAK,3-len(ws),used=used); ws+=w2
        if not ws: ws=[u[:110] for u in ut[2:5]]
        print(f"#{i} {d['id']} {d['country'] or '--'} {d['language']} | {q1} || "+' … '.join(ws))
