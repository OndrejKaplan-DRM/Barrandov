"""Rozdíl mezi vydanou (w) a novou složkou (w2) rozdělí do dávek pro nahrání stránky: /tmp/davka<i>.json.
Soubory k nahrání kopíruje do dist/ v repu: odjinud je nahrávání nepřijme (2. 1. 2027).
Když složka w chybí (nový kontejner), sestaví se z posledního vydání: git worktree add /tmp/stara origin/vydani,
potom v ní python3 tools/sestav.py --data <data> --cil /home/claude/w; otisky porovnat se seznamem souborů živé stránky."""
import os,filecmp,json,shutil
REPO=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
A,B='/home/claude/w','/home/claude/w2'; Z=[]
for d,_,F in os.walk(B):
    for f in F:
        q=os.path.relpath(os.path.join(d,f),B)
        if q=='js/styl.css' or q=='BUILD.json' and False: continue
        a=os.path.join(A,q)
        if not os.path.exists(a) or not filecmp.cmp(a,os.path.join(B,q),False): Z.append((os.path.getsize(os.path.join(B,q)),q))
R=[os.path.relpath(os.path.join(d,f),A) for d,_,F in os.walk(A) for f in F if not os.path.exists(os.path.join(B,os.path.relpath(os.path.join(d,f),A)))]
Z.sort(reverse=True); D=[]
kod=[(s,q) for s,q in Z if not q.startswith("data/")]                 # kód až nakonec, aby stránka mezi dávkami nečetla nová data starým kódem déle, než musí
for s,q in [z for z in Z if z[1].startswith("data/")]:
    for d in D:
        if d[0]+s<44e6 and len(d[1])<200: d[0]+=s; d[1].append(q); break
    else: D.append([s,[q]])
if kod: D.append([sum(s for s,_ in kod),[q for _,q in kod]])
print('odebrat',R)
if not os.path.isdir(A): raise SystemExit('chybí '+A+', viz začátek souboru')
for _,q in Z: c=REPO+'/dist/'+q; os.makedirs(os.path.dirname(c),exist_ok=True); shutil.copy(B+'/'+q,c)
for i,d in enumerate(D): json.dump([{'as':q,'path':REPO+'/dist/'+q} for q in d[1]],open('/tmp/davka%d.json'%i,'w')); print(i,len(d[1]),'%.1f MB'%(d[0]/1e6))
