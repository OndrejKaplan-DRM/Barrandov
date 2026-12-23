# Rozklad budovy na roviny stěn a střech
import numpy as np
def planes(T):
    """T: (n,3,3) trojúhelníky; vrátí seznam stěn dict(n, d, tri, u, bbox) a střešní trojúhelníky"""
    a,b,c=T[:,0],T[:,1],T[:,2]; N=np.cross(b-a,c-a); A=np.linalg.norm(N,axis=1); ok=A>1e-6; T=T[ok];N=N[ok]/A[ok][:,None];A=A[ok]/2
    wall=np.abs(N[:,2])<0.12; W=T[wall];WN=N[wall].copy();WA=A[wall]
    WN[:,2]=0; WN/=np.linalg.norm(WN,axis=1)[:,None]
    groups=[]
    for i in np.argsort(-WA):
        n=WN[i]; d=float((W[i]@n).mean())
        for g in groups:   # vzdálenost měřit normálou skupiny: vlastní normála trojúhelníku dá na konci 80 m stěny o 12 cm víc a stěna se rozpadne
            if n@g["n"]>0.9985 and abs(float((W[i]@g["n"]).mean())-g["d"])<0.12: g["idx"].append(i); break
        else: groups.append(dict(n=n,d=d,idx=[i]))
    out=[]
    for g in groups:
        n=g["n"]; ex=np.array([-n[1],n[0],0.0])            # doprava při pohledu zvenku na stěnu
        tri=W[g["idx"]]; u=tri@ex; z=tri[:,:,2]
        out.append(dict(n=n,d=g["d"],ex=ex,tri=tri,u0=float(u.min()),u1=float(u.max()),z0=float(z.min()),z1=float(z.max()),area=float(WA[g["idx"]].sum())))
    return out,T[~wall],N[~wall]
def split_runs(w,gap=0.6):
    """rozdělí rovinu na souvislé úseky podél zdi (dvě křídla ve stejné rovině)"""
    u=(w["tri"]@w["ex"]); s=np.stack([u.min(1),u.max(1)],1); o=np.argsort(s[:,0]); runs=[]; cur=[o[0]]; e=s[o[0],1]
    for i in o[1:]:
        if s[i,0]>e+gap: runs.append(cur); cur=[i]; e=s[i,1]
        else: cur.append(i); e=max(e,s[i,1])
    runs.append(cur); R=[]
    for r in runs:
        t=w["tri"][r]; uu=t@w["ex"]; z=t[:,:,2]; q=dict(w); q.update(tri=t,u0=float(uu.min()),u1=float(uu.max()),z0=float(z.min()),z1=float(z.max()),area=float(np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1).sum()/2)); R.append(q)
    return R
