"""Filtro gratuito (sin modelo) de fragmentos candidatos para el grafo de historias.
uso: fragmentos.py transcripts.jsonl.zip salida.jsonl PARTE NPARTES
"""
import json, sys, zipfile, re, collections, time, hashlib
src, out, part, nparts = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
QLABEL = {1:"The last thing they used AI for",2:"Their most memorable moment with AI",3:"A time AI made something better",4:"A time AI made something worse",5:"What they won't use AI for, or are uneasy about",6:"What they'd like AI to help change",7:"What they wouldn't want AI to change",8:"What they'd want Anthropic to do",9:"Anything else they wanted to share"}
A = {
1: r"last thing you used ai|últim[oa]\b.{0,45}usaste|última coisa .{0,30}você usou|dernière chose pour laquelle|(?:一番最近|直近で?|最近) ?ai ?(?:を|は)|zuletzt (?:genutzt|verwendet|benutzt|eingesetzt)|wofür (?:haben sie|hast du) (?:ki|ai) zuletzt|l'ultima cosa per cui|마지막으로 ai|가장 최근에 ai|последн\w+,? для чего|上一次使用|最近一次使用|terakhir (?:kali )?(?:anda |kamu )?(?:gunakan|menggunakan|pakai)",
2: r"most memorable moment|momento más memorable|momento mais (?:memorável|marcante)|moment le plus (?:mémorable|marquant)|印象に残|記憶に残|einprägsamst|denkwürdigst|unvergesslichst|momento più memorabile|기억에 남는|запомнивш|最难忘|最難忘|印象最深|paling berkesan|paling (?:tak )?terlupakan",
3: r"made something better|mejor[óo] algo|mejorara algo|mejorado algo|hizo que algo (?:fuera|fuese) mejor|algo mejor|tornou (?:algo|alguma coisa) melhor|melhorou|deixou algo melhor|\bia\b.{0,40}\bmelhor|amélioré quelque chose|rendu quelque chose meilleur|quelque chose de mieux|良くな|よくな|良くし|より良|改善|etwas (?:\w+ ){0,3}besser gemacht|verbessert hat|migliorato qualcosa|reso qualcosa migliore|더 좋|나아[진졌지]|좋아[진졌]|개선|сделал\w* что-то лучше|улучшил|变得更好|變得更好|menjadi lebih baik|membuat sesuatu (?:jadi |menjadi )?lebih baik",
4: r"made something worse|empeor|algo peor|hizo que algo (?:fuera|fuese) peor|piorou|tornou (?:algo|alguma coisa) pior|\bpior\b|empir|rendu quelque chose (?:de )?pire|aggrav|détérior|moins bien|悪くな|悪化|悪くし|悪影響|schlechter gemacht|verschlechtert|verschlimmert|peggiorato|reso qualcosa peggiore|나쁘게|나빠[진졌지]|악화|сделал\w* что-то хуже|ухудшил|变得更糟|變得更糟|变差|menjadi lebih buruk|memperburuk",
5: r"decided not to use ai|decidido no usar|decidiste no usar|decidiu não usar|tenha decidido não|décidé de ne pas (?:utiliser|faire|confier|recourir)|使わないと決め|使わないようにし|bewusst nicht (?:nutz|verwend|einsetz|benutz)|entschieden (?:haben|hast|hat)?,? ?(?:ki|ai) nicht|(?:ki|ai) nicht zu (?:nutzen|verwenden)|deciso di non usare|사용하지 않기로|쓰지 않기로|마음이 (?:좀 )?불편|решил\w* не использовать|决定不用|決定不用|决定不使用|memutuskan (?:untuk )?tidak menggunakan",
6: r"how the world works|funciona el mundo|funcionamiento del mundo|mundo funciona|funcionamento do mundo|fonctionnement du monde|monde fonctionne|世の中の仕組み|世界の仕組み|社会の仕組み|世の中のあり方|welt funktioniert|funktionsweise der welt|funzionamento del mondo|funziona il mondo|세상이 돌아가는|세상이 작동|как устроен мир|世界运转|世界運作|世界的运作|cara dunia bekerja|cara kerja dunia",
7: r"wouldn't want ai to change|would not want ai to change|no te gustaría que la ia camb|no quisieras que la ia camb|no querrías que la ia camb|não gostaria que a ia mud|ne voudri(?:ez|ais) pas que l[’']ia change|n[’']aimeri(?:ez|ais) pas que l[’']ia change|変えてほしくない|変わってほしくない|nicht möchte\w*,? dass (?:ki|ai)|(?:ki|ai) .{0,40}nicht veränder|non vorre(?:sti|bbe) che l[’']ia cambi|바꾸지 않았으면|바뀌지 않았으면|변화시키지 않았으면|не хотел\w* бы,? чтобы ии менял|不希望 ?ai ?改变|不希望 ?ai ?改變|tidak ingin (?:ai )?(?:diubah|mengubah)",
9: r"didn't cover|did not cover|no cubrimos|no hayamos cubierto|no hemos cubierto|no hayamos tocado|não cobrimos|não abordamos|não tenhamos abordado|n[’']avons pas abordé|pas abordé|pas couvert|触れられなかった|触れなかった|触れていない|お話しできなかった|nicht angesprochen|nicht behandelt|nicht abgedeckt|non abbiamo (?:toccato|trattato|coperto|affrontato)|다루지 못한|다루지 않은|꼭 알아야|не затронули|не обсудили|没有涉及|沒有涉及|没有谈到|belum kita bahas|belum (?:sempat )?dibahas",
}
A = {k: re.compile(v, re.I) for k, v in A.items()}
URL = re.compile(r"https?://|www\.|\S+@\S+\.\w{2,}|(?<!\w)@\w{3,}|\d[\d\s().-]{6,}\d")
PASTE = re.compile(r"```|\*\*|^#{1,4} |✅|❌|→|^\s*[-•*] ", re.M)
CJK = re.compile(r"[぀-ヿ㐀-鿿가-힯]")
FP = {"en": r"\b(?:i|my|me|i'm|i've|we|our)\b", "es": r"\b(?:yo|me|mi|mis|conmigo|nosotros|nuestr\w+)\b", "pt": r"\b(?:eu|me|meu|minha|meus|minhas|nós|noss\w+)\b", "fr": r"\b(?:je|j|me|mon|ma|mes|moi|nous|notre)\b", "de": r"\b(?:ich|mir|mich|mein\w*|wir|unser\w*)\b", "it": r"\b(?:io|mi|mio|mia|miei|mie|noi|nostr\w+)\b", "ja": r"私|僕|自分|俺|わたし", "ko": r"저는|제가|나는|내가|저의|제 ", "zh": r"我", "ru": r"\b(?:я|мне|меня|мой|моя|мои|мы|наш\w*)\b", "id": r"\b(?:saya|aku|kami|kita)\b"}
NAR = {"en": r"\b(?:when|once|one day|last (?:week|month|year|night)|yesterday|remember|ago|ended up|turned out|realized)\b", "es": r"\b(?:cuando|una vez|un día|recuerdo|ayer|hace (?:un|unos|dos|tres|poco)|el año pasado|la semana pasada|terminé|resultó|me di cuenta)\b", "pt": r"\b(?:quando|uma vez|um dia|lembro|ontem|ano passado|semana passada|acabei|percebi)\b", "fr": r"\b(?:quand|lorsque|une fois|un jour|souviens|hier|l'année dernière|la semaine dernière|il y a|rendu compte)\b", "de": r"\b(?:als|einmal|eines tages|erinnere|gestern|letzt\w+ (?:woche|jahr|monat)|vor (?:einigen|ein paar|zwei|drei)|gemerkt)\b", "it": r"\b(?:quando|una volta|un giorno|ricordo|ieri|l'anno scorso|la settimana scorsa|mi sono res\w+ conto)\b", "ja": r"とき|時に|ました|先日|昨日|去年|以前", "ko": r"때|었|했|어제|작년|지난", "zh": r"时候|時候|当时|當時|去年|昨天|上周|有一次", "ru": r"\b(?:когда|однажды|помню|вчера|в прошлом|назад|понял\w*)\b", "id": r"\b(?:ketika|waktu|saat|pernah|kemarin|tahun lalu|ingat)\b"}
FP = {k: re.compile(v, re.I) for k, v in FP.items()}; NAR = {k: re.compile(v, re.I) for k, v in NAR.items()}
SPLIT = re.compile(r"(?<=[.!?。！？\n])\s*")
st = collections.Counter(); chap_found = collections.defaultdict(collections.Counter); nint = collections.Counter(); seen = set()
t0 = time.time()
with zipfile.ZipFile(src) as z, z.open("transcripts.jsonl") as f, open(out, "w", encoding="utf-8") as o:
    for ln, line in enumerate(f):
        if ln % nparts != part: continue
        if b'"content_warnings":[]' not in line and b'"content_warnings": []' not in line: st["excl_aviso"] += 1; continue
        d = json.loads(line); l = d["language"]; nint[l] += 1
        main = {}
        for t in d["tags"]:
            if t["rank"] == "main":
                k = (t["question"], t["list"])
                if len(t["path"]) > len(main.get(k, [])): main[k] = t["path"]
        ch = 0; lastq = ""; k = 0; found = set(); buf = []
        for t in d["turns"]:
            txt = t["text"]
            if t["role"] == "assistant":
                k += 1; low = txt.lower()
                for q in range(ch + 1, 10):
                    if q == 8:
                        hit = k >= 6 and "anthropic" in low and ("?" in txt or "？" in txt)
                    else:
                        hit = A[q].search(low) is not None
                    if hit: ch = q; found.add(q); break
                if ch == 0 and k == 2: ch = 1; found.add(1)
                qs = [s.strip() for s in SPLIT.split(txt) if s.strip().endswith(("?", "？"))]
                lastq = (qs[-1] if qs else txt.strip())[-220:]
                continue
            if ch == 0: continue
            st["turnos_usuario"] += 1
            txt = txt.strip(); c = len(CJK.findall(txt)); w = (len(txt) - c) + 2.2 * c
            if w < 220: st["corto"] += 1; continue
            if w > 800: st["largo"] += 1; continue
            if URL.search(txt): st["datos_contacto"] += 1; continue
            if PASTE.search(txt) or txt.count("\n") >= 4: st["pegado"] += 1; continue
            h = hashlib.md5(re.sub(r"\W+", "", txt.lower()).encode()).digest()[:8]
            if h in seen: st["duplicado"] += 1; continue
            seen.add(h)
            fp = len(FP[l].findall(txt)) if l in FP else 1; nar = len(NAR[l].findall(txt)) if l in NAR else 0
            score = min(fp, 4) * 0.5 + min(nar, 3) * 0.7 + max(0.0, 1 - abs(w - 450) / 350)
            ql = QLABEL[ch]
            buf.append({"id": d["id"], "c": d["country"], "l": l, "ch": ch, "i": t["idx"], "q": lastq, "t": txt, "s": round(score, 2),
                        "tags": [[ls, p] for (qq, ls), p in main.items() if qq == ql]})
            st["candidatos"] += 1; st["cap_%d" % ch] += 1
        for r in buf:
            r["ok"] = int(len(found) >= 7); o.write(json.dumps(r, ensure_ascii=False) + "\n")
        for q in found: chap_found[l][q] += 1
        chap_found[l]["n7"] += len(found) >= 7
print("seg", round(time.time() - t0), dict(st))
print("deteccion de capitulos por idioma (% entrevistas): idioma n | >=7 caps | q1..q9")
for l, n in nint.most_common(14):
    print(f"{l:3s} {n:6d} | {100*chap_found[l]['n7']/n:4.0f}% | " + " ".join(f"{100*chap_found[l][q]/n:3.0f}" for q in range(1, 10)))
