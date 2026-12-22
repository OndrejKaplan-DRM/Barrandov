# Autobusy: jízdní řád PID a trasa po uliční síti (site.json) mezi zastávkami v oblasti → bus.json
import json,pickle,math,heapq,collections,csv,datetime as dt
W='/home/claude/barrandov/web/data/'; D='/home/claude/barrandov/data/'
S=json.load(open(W+'site.json')); Nd,Ed=S['nodes'],S['edges']; stops,reg,routes,trips,st=pickle.load(open(D+'gtfs_reg.pkl','rb')); O=(455400,5542500)
G=D+'gtfs/'; rd=lambda f: csv.DictReader(open(G+f,encoding='utf-8-sig')); cal={c['service_id']:c for c in rd('calendar.txt')}; ex=collections.defaultdict(dict)
for c in rd('calendar_dates.txt'): ex[c['service_id']][c['date']]=c['exception_type']
def runs(sid,d):
    k=d.strftime('%Y%m%d')
    if k in ex.get(sid,{}): return ex[sid][k]=='1'
    c=cal.get(sid); return bool(c and c['start_date']<=k<=c['end_date'] and c[['monday','tuesday','wednesday','thursday','friday','saturday','sunday'][d.weekday()]]=='1')
# hrany: délky, směrové pruhy id=2*e+dir
P=[[(p[0],p[1]) for p in e[7]] for e in Ed]; C=[]
for p in P:
    c=[0]
    for a,b in zip(p[:-1],p[1:]): c.append(c[-1]+math.dist(a,b))
    C.append(c)
out=collections.defaultdict(list)
for i,e in enumerate(Ed):
    out[e[0]].append((2*i,e[1]))
    if not e[4]: out[e[1]].append((2*i+1,e[0]))
def cost(l): e=Ed[l//2]; return C[l//2][-1]/max(3,e[5]/3.6)*(1+[2.0,.7,.35,.1,.05,0,0][e[2]]*1.2)*(3 if e[12] else 1)
def head(l,s):
    p,c=P[l//2],C[l//2]; k=min(max(0,next((i for i in range(len(c)-1) if c[i+1]>=s),len(c)-2)),len(c)-2); a,b=p[k],p[k+1]; d=(b[0]-a[0],b[1]-a[1]); q=math.hypot(*d) or 1; g=1 if l%2==0 else -1; return d[0]/q*g,d[1]/q*g
def cand(x,n):
    R=[]
    for i,e in enumerate(Ed):
        if min(abs(p[0]-x)+abs(p[1]-n) for p in P[i])>140: continue
        b=(1e9,0,0)
        for k,(a,q) in enumerate(zip(P[i][:-1],P[i][1:])):
            u=(q[0]-a[0],q[1]-a[1]); L=u[0]**2+u[1]**2 or 1; t=max(0,min(1,((x-a[0])*u[0]+(n-a[1])*u[1])/L)); d=math.dist((a[0]+u[0]*t,a[1]+u[1]*t),(x,n))
            if d<b[0]: b=(d,C[i][k]+t*math.sqrt(L),k)
        if b[0]>22: continue
        for dr in ((0,1) if not e[4] else (0,)):
            l=2*i+dr; h=head(l,b[1]); k=b[2]; a=P[i][k]; side=h[0]*(n-a[1])-h[1]*(x-a[0]); pen=(14 if side>1.0 else 0)+(8 if e[2]==0 else 0); s=b[1] if dr==0 else C[i][-1]-b[1]; R.append((b[0]+pen,l,s))
    return sorted(R)[:5]
def sp(l0,l1s):
    """nejrychlejší cesta z konce pruhu l0 na začátek cílových pruhů"""
    end=Ed[l0//2][1] if l0%2==0 else Ed[l0//2][0]; Dd={}; pr={}; Q=[]; tg=set(l1s); R={}
    for l,b in out[end]:
        if l//2==l0//2: continue
        heapq.heappush(Q,(0,l,b,None))
    while Q and len(R)<len(tg):
        d,l,b,p=heapq.heappop(Q)
        if l in Dd: continue
        Dd[l]=d; pr[l]=p
        if l in tg:
            q=[l]
            while pr[q[-1]] is not None: q.append(pr[q[-1]])
            R[l]=(d,q[::-1])
        for m,c in out[b]:
            if m//2==l//2: continue
            if m not in Dd: heapq.heappush(Q,(d+cost(l),m,c,l))
    return R
CA={}
def match(ids):
    K=[]
    for s in ids:
        if s not in CA: x,n=stops[s][1],stops[s][2]; CA[s]=cand(x,n)
        K.append(CA[s])
    # souvislý úsek zastávek ležících na síti
    a=0
    while a<len(K) and not K[a]: a+=1
    b=a
    while b<len(K) and K[b]: b+=1
    if b-a<2: return None
    V=[(c[0],[(c[1],c[2])],[c[1]],[0]) for c in K[a]]
    for k in range(a+1,b):
        N=[]
        ls=[c[1] for c in K[k]]; T={v[1][-1]:v for v in V}
        for c in K[k]:
            best=None
            for v in V:
                l0,s0=v[1][-1]
                if l0==c[1] and c[2]>s0+5: q=(v[0]+c[0]*.5+(c[2]-s0)/10,[])
                else:
                    r=sp(l0,[c[1]]).get(c[1])
                    if r is None: continue
                    q=(v[0]+c[0]*.5+(C[l0//2][-1]-s0)/10+r[0]+c[2]/10,r[1])
                if best is None or q[0]<best[0]: best=(q[0],v[1]+[(c[1],c[2])],v[2]+q[1],v[3]+[len(v[2])+len(q[1])-1])
            if best: N.append(best)
        if not N: return None if k-a<2 else (a,k,min(V,key=lambda v:v[0]))
        V=N
    return a,b,min(V,key=lambda v:v[0])
sec=lambda t: sum(int(v)*m for v,m in zip(t.split(':'),(3600,60,1)))
pat={}; days={'prac':dt.date(2026,12,22),'so':dt.date(2027,1,2),'ne':dt.date(2027,1,3)}; J={k:[] for k in days}; hs=[]; bad=collections.Counter()
for t,seq in st.items():
    r=routes[trips[t]['route_id']]
    if r['route_type']!='3' or len(seq)<2: continue
    dd=[k for k,d in days.items() if runs(trips[t]['service_id'],d)]
    if not dd: continue
    ids=tuple(x[1] for x in seq)
    if ids not in pat:
        m=match(ids); pat[ids]=None if m is None else (len([p for p in pat.values() if p]),m)
    if pat[ids] is None: bad[r['route_short_name']]+=1; continue
    i,(a,b,v)=pat[ids]; T=[sec(x[3]) for x in seq[a:b]]; h=trips[t]['trip_headsign']
    if h not in hs: hs.append(h)
    for k in dd: J[k].append([r['route_short_name'],i,T[0],[q-T[0] for q in T],hs.index(h)])
PT=[None]*len([p for p in pat.values() if p])
for ids,p in pat.items():
    if p: i,(a,b,v)=p; PT[i]={'l':v[2],'z':[[k,round(s,1)] for k,(l,s) in zip(v[3],v[1])],'n':[stops[x][0] for x in ids[a:b]]}
for k in J: J[k].sort(key=lambda x:x[2])
json.dump({'trasy':PT,'jr':J,'cile':hs},open(W+'bus.json','w'),ensure_ascii=False,separators=(',',':'))
print('trasy',len(PT),{k:(len(v),dict(collections.Counter(x[0] for x in v))) for k,v in J.items()},'nenapojeno',dict(bad)); 
for p in PT[:6]: print(len(p['l']),round(sum(C[l//2][-1] for l in p['l'])),p['n'])
