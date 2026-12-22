# Obrázky buněk (barva země, masky, fasády) sloučí po čtveřicích buněk do textových balíčků b_I_J.txt: 1. řádek JSON {jméno:[od,délka]}, pak base64
import glob,os,re,json,base64,collections
D='/home/claude/barrandov/web/data/'; G=collections.defaultdict(list)
for f in glob.glob(D+'[cmf]_*.webp'):
    n=os.path.basename(f); m=re.match(r'([cmf])_(-?\d+)_(-?\d+)\.webp',n)
    if m: G[(int(m[2])>>1,int(m[3])>>1)].append(n)
for f in glob.glob(D+'b_*.txt'): os.remove(f)
t=0
for (i,j),N in G.items():
    H={}; S=''
    for n in sorted(N): b=base64.b64encode(open(D+n,'rb').read()).decode(); H[n]=[len(S),len(b)]; S+=b
    o=json.dumps(H,separators=(',',':'))+'\n'+S; open(D+f'b_{i}_{j}.txt','w').write(o); t+=len(o)
print('balíčků',len(G),'celkem %.1f MB'%(t/1e6),'největší %.2f MB'%(max(os.path.getsize(f) for f in glob.glob(D+'b_*.txt'))/1e6))
