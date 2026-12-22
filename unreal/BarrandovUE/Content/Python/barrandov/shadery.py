"""Popis materiálů: vstupy, výstupy a kód HLSL pro uzly Custom. Bez závislosti na Unrealu, jde zkoušet zvlášť.

Vstup je dvojice (jméno v kódu, zdroj):
  uvN  souřadnice N (float2)        P    poloha ve světě v cm (float3)      kam  poloha kamery v cm (float3)
  N    normála ve světě (float3)    V    směr k pozorovateli (float3)       cas  čas v sekundách
  mpc:X   číslo ze sdílené sady M_Stav        tex:Jméno:soubor:barva|data   textura (parametr)
  cpd:Jméno:index:výchozí   číslo z dat komponenty   cpb:Jméno:index:r,g,b  barva z dat komponenty
  ins:index:výchozí   barva z dat instance    par:Jméno:výchozí  číselný parametr
Výstup je (jméno v kódu, počet složek, vlastnost materiálu); první položka „hlavni“ je návratová hodnota uzlu.
"""
SUM = '''struct Sum{
 float h(float2 p){ uint2 q=uint2(int2(floor(p)))*uint2(1597334673u,3812015801u); uint n=(q.x^q.y)*1597334673u; return float(n)*2.3283064e-10; }
 float n(float2 p){ float2 i=floor(p); float2 f=p-i; f=f*f*(3.0-2.0*f); return lerp(lerp(h(i),h(i+float2(1.0,0.0)),f.x),lerp(h(i+float2(0.0,1.0)),h(i+float2(1.0,1.0)),f.x),f.y); }
 float f(float2 p){ return (n(p)*0.5+n(p*2.03+7.1)*0.25+n(p*4.01+3.7)*0.125+n(p*8.1+1.3)*0.0625)/0.9375; }
}; Sum S;
'''


def det(t, m):
    """Detailní povrch bez viditelného opakování: dvě otočená měřítka téže textury. r světlost kolem 0,5; b, g normála."""
    return 'lerp(Texture2DSample(%s,%sSampler,p/%.2f).rgb,Texture2DSample(%s,%sSampler,float2(p.y,-p.x)*0.37/%.2f+0.31).rgb,0.38)' % (t, t, m, t, t, m)


# mokro, louže a sníh; čeká proměnné a, r, nn, p, pv (zpevněno), road (vozovka), rov (rovina)
POCASI = '''float w1=S.f(p*0.21); float w2=S.f(p*1.7+3.0); float up=saturate(nn.z);
float mk=Mokro*lerp(0.55,1.0,pv)*smoothstep(0.2,0.8,up+0.25);
a*=lerp(1.0,lerp(0.80,0.56,pv),mk); r=lerp(r,lerp(0.62,0.34,pv),mk);
float pd=Louze*rov*smoothstep(0.60,0.70,w1*0.75+w2*0.25+Louze*0.10)*pv*(1.0-Snih);
r=lerp(r,0.03,pd); a*=lerp(1.0,0.55,pd); nn=normalize(lerp(nn,float3(0.0,0.0,1.0),pd*0.96));
float th=lerp(1.05,-0.15,Snih); float sn=smoothstep(th,th+0.22,w1*0.55+w2*0.45+0.10)*smoothstep(0.45,0.75,up)*step(0.001,Snih);
sn*=lerp(1.0,lerp(0.95,0.20+0.75*smoothstep(0.42,0.60,w1),road),smoothstep(0.15,0.60,Snih));
a=lerp(a,float3(0.80,0.83,0.88)*(0.92+0.08*w2),sn); r=lerp(r,0.70,sn);
'''
TRAVA = '''float lu=dot(a,float3(0.3,0.6,0.1)); float gn=S.f(p*0.045); float ls=lerp(lu,0.115,0.45);
float n3=S.n(p*0.31+9.0)*0.6+S.n(p*1.13+4.0)*0.4; float su=smoothstep(0.50,0.78,gn*0.62+n3*0.38);
float3 leto=ls*lerp(float3(0.75,1.27,0.37),float3(1.12,1.14,0.52),su*0.85)*(0.86+0.22*gn+0.32*n3); float3 zi=ls*float3(1.55,1.32,0.78); float3 po=ls*float3(1.75,1.25,0.42);
float3 tr=lerp(a,leto,0.86-0.28*smoothstep(0.5,0.8,gn)); tr=lerp(tr,po,Podzim*(0.25+0.35*gn)); tr=lerp(tr,zi,Zima*0.62);
'''
STAV = [('Mokro', 'mpc:Mokro'), ('Louze', 'mpc:Louze'), ('Snih', 'mpc:Snih')]
OBDOBI = [('Podzim', 'mpc:Podzim'), ('Zima', 'mpc:Zima')]
VITR = '''float2 vs=float2(VitrX,VitrY); float vf=length(vs); float fz=P.x*0.0013+P.y*0.0017;
float vh=Vyska*Vyska; float vk=(sin(T*1.3+fz)*0.6+sin(T*2.9+fz*2.7)*0.25+0.55)*vh*3.4;
'''
KOLA = '''// otáčení kol kolem nápravy a posuv dveří; vrací posun v souřadnicích vozu (cm)
float2 q=float2(UV.x*100.0-Osa.x,UV.y*100.0-Osa.y); float c=cos(Kolo); float s=sin(Kolo);
float2 o=float2(q.x*c+q.y*s,-q.x*s+q.y*c)-q;
return Osa.y<-0.5?float3(Osa.x*Dvere,0.0,0.0):Osa.y>0.5?float3(o.x,0.0,o.y):float3(0.0,0.0,0.0);'''
KOLA_VSTUPY = [('UV', 'uv0'), ('Osa', 'uv3'), ('Kolo', 'cpd:Kolo:4:0'), ('Dvere', 'cpd:Dvere:6:0')]
BARVY = [('B', 'uv1'), ('G', 'uv2')]   # barva a drsnost uložené ve vrcholech

MATERIALY = {
    # ---------------------------------------------------------------- země
    'M_Zem': dict(
        vstupy=[('UV', 'uv0'), ('P', 'P'), ('N', 'N'), ('K', 'kam'), ('C', 'tex:Zem:zem_0_0:barva'), ('M', 'tex:Maska:zemm_0_0:data'), ('A', 'tex:Asfalt:det_0:data'), ('D', 'tex:Dlazba:det_1:data'), ('R', 'tex:Trava:det_2:data'), ('L', 'tex:Les:det_3:data')] + STAV + OBDOBI,
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Odraz', 1, 'MP_SPECULAR'), ('Normala', 3, 'MP_NORMAL')],
        kod=SUM + '''float2 p=P.xy*0.01; float d=length(P-K)*0.01;
float3 a=Texture2DSample(C,CSampler,UV).rgb; float3 m=Texture2DSample(M,MSampler,UV).rgb; // r značení, g zpevněno, b druh povrchu
float pv=smoothstep(0.35,0.65,m.g); float road=pv*(1.0-smoothstep(0.10,0.24,m.b)); float les=(1.0-pv)*smoothstep(0.84,0.97,m.b); float dla=pv*smoothstep(0.17,0.27,m.b)*(1.0-smoothstep(0.42,0.52,m.b));
float k=smoothstep(140.0,18.0,d);
float3 dA=''' + det('A', 2.1) + ''';
float3 dD=''' + det('D', 1.7) + ''';
float3 dR=''' + det('R', 2.4) + ''';
float3 dL=''' + det('L', 2.6) + ''';
float3 e=lerp(lerp(dR,dL,les),lerp(dA,dD,dla),pv); float l=(e.r-0.5)*2.0; float2 nx=(e.bg*2.0-1.0)*float2(1.0,-1.0);
a*=1.0+l*k*lerp(0.85,0.62,pv); float lp=dot(a,float3(0.3,0.6,0.1)); a=lerp(a,lp*float3(1.02,0.995,0.95),pv*lerp(0.52,0.80,road));
''' + TRAVA + '''float fl=lerp(lu,0.085,0.6); float3 hr=lerp(fl*float3(1.22,1.0,0.58),fl*float3(0.80,1.22,0.42),smoothstep(0.35,0.62,S.f(p*0.35))*(1.0-Zima));
a=lerp(a,lerp(tr,hr,les),1.0-pv);
if(d<17.0&&pv<0.05&&les<0.1&&Zima<0.3&&Podzim<0.5&&Snih<0.1){ // sedmikrásky a pampelišky v trávníku pod nohama
 float2 c=p/0.115; float2 ic=floor(c); float hh=S.h(ic); float pa=smoothstep(0.46,0.66,S.f(p*0.21+40.0));
 if(hh<pa*0.24){ float zl=step(S.h(ic+31.0),0.22); float rk=lerp(0.0085,0.0145,zl); float dd=length((frac(c)-0.5-(float2(S.h(ic+7.0),S.h(ic+13.0))-0.5)*0.7)*0.115); float fw=max(d*0.0016,0.0008);
  a=lerp(a,lerp(float3(0.70,0.70,0.66),float3(0.72,0.50,0.02),max(zl,smoothstep(0.0036,0.0024,dd))),smoothstep(rk+fw,rk-fw*0.5,dd)*min(1.0,rk*1.6/fw)*smoothstep(17.0,9.0,d)*0.92); } }
a=lerp(a,float3(0.60,0.60,0.57)*(1.0+l*0.5),smoothstep(0.30,0.62,m.r)*saturate(0.72+0.2*l));
float3 nn=normalize(N+float3(nx,0.0)*k*lerp(1.1,0.55,pv)); float r=lerp(0.95,0.86,pv); float rov=smoothstep(0.985,0.9995,N.z);
''' + POCASI + '''Drsnost=r; Odraz=0.4; Normala=nn; return saturate(a);'''),
    # ---------------------------------------------------------------- domy
    'M_Fasada': dict(
        vstupy=[('UV', 'uv0'), ('P', 'P'), ('N', 'N'), ('K', 'kam'), ('F', 'tex:Fasada:fas_0_0:barva'), ('D', 'tex:Omitka:det_5:data'), ('Mokro', 'mpc:Mokro')],
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Odraz', 1, 'MP_SPECULAR'), ('Normala', 3, 'MP_NORMAL')],
        kod=SUM + '''float d=length(P-K)*0.01; float3 T=normalize(float3(N.y,-N.x,0.0001)); float2 p=float2(dot(P,T),-P.z)*0.01;
float3 a=Texture2DSample(F,FSampler,UV).rgb; float k=smoothstep(45.0,5.0,d);
// zblízka hladké zvětšení snímku místo kostiček po 8 cm
uint fw; uint fh; F.GetDimensions(fw,fh); float2 ts=float2(float(fw),float(fh)); float2 vb=UV*ts; float mg=smoothstep(1.0,0.45,d*0.0135/max(abs(dot(N,(K-P)/max(length(K-P),1.0))),0.15)); // stopa bodu obrazu v texelech po 8 cm, bez derivací kvůli Nanite
float2 pb=vb-0.5; float2 ib=floor(pb); float2 f1=pb-ib; float2 g1=1.0-f1; float2 w0=g1*g1*g1/6.0; float2 w1=(4.0-6.0*f1*f1+3.0*f1*f1*f1)/6.0; float2 w3=f1*f1*f1/6.0; float2 w2=1.0-w0-w1-w3; float2 q0=w0+w1; float2 q1=w2+w3; float2 h0=(ib-0.5+w1/q0)/ts; float2 h1=(ib+1.5+w3/q1)/ts;
float3 ab=(F.SampleLevel(FSampler,h0,0).rgb*q0.x+F.SampleLevel(FSampler,float2(h1.x,h0.y),0).rgb*q1.x)*q0.y+(F.SampleLevel(FSampler,float2(h0.x,h1.y),0).rgb*q0.x+F.SampleLevel(FSampler,h1,0).rgb*q1.x)*q1.y; a=lerp(a,ab,mg);
float3 o=''' + det('D', 1.6) + ''';
a*=1.0+(o.r-0.5)*0.42*k; float st=S.f(float2(p.x*1.7,p.y*0.12)); a*=1.0-Mokro*0.28*smoothstep(0.35,0.7,st);
Drsnost=lerp(0.86,0.62,Mokro*0.6); Odraz=0.35; Normala=normalize(N+(T*(o.b*2.0-1.0)+float3(0.0,0.0,1.0)*(o.g*2.0-1.0))*0.32*k); return saturate(a);'''),
    'M_Strecha': dict(
        vstupy=[('UV', 'uv0'), ('P', 'P'), ('N', 'N'), ('K', 'kam'), ('C', 'tex:Zem:zem_0_0:barva'), ('D', 'tex:Krytina:det_7:data')] + STAV, dvoustranny=True,
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Odraz', 1, 'MP_SPECULAR'), ('Normala', 3, 'MP_NORMAL')],
        kod=SUM + '''float2 p=P.xy*0.01; float d=length(P-K)*0.01; float3 a=Texture2DSample(C,CSampler,UV).rgb; float3 e=''' + det('D', 3.0) + ''';
a*=1.0+(e.r-0.5)*0.8*smoothstep(90.0,20.0,d); a=lerp(a,dot(a,float3(0.3,0.6,0.1)),0.45)*0.92; float3 nn=N; float r=0.90; float pv=1.0; float road=0.0; float rov=smoothstep(0.99,0.9999,N.z);
''' + POCASI + '''Drsnost=r; Odraz=0.35; Normala=nn; return saturate(a);'''),
    'M_Cisla': dict(
        vstupy=[('UV', 'uv0'), ('C', 'tex:Cisla:cisla:barva')],
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS')],
        kod='''Drsnost=0.32; return Texture2DSample(C,CSampler,UV).rgb*0.85;'''),
    'M_Okna': dict(
        vstupy=[('UV', 'uv0'), ('B', 'uv1'), ('G', 'uv2'), ('P', 'P'), ('K', 'kam'), ('N', 'N'), ('V', 'V'), ('Sviti', 'mpc:Okna'), ('Den', 'mpc:Den'), ('Vecer', 'mpc:Noc')],
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Odraz', 1, 'MP_SPECULAR'), ('Normala', 3, 'MP_NORMAL'), ('Zare', 3, 'MP_EMISSIVE_COLOR')],
        kod=SUM + '''// sklo s rámem a skutečně hlubokým pokojem: paprsek pohledu se protíná se stěnami místnosti
float zr=B.x; float2 sz=max(float2(G.x*6.0,G.y*4.0),0.2); float2 q=UV*sz; float3 T=normalize(float3(N.y,-N.x,0.0001)); float3 v=-V;
float3 r=float3(dot(v,T),-v.z,max(dot(v,-N),0.05)); if(abs(r.x)<0.0001)r.x=0.0001; if(abs(r.y)<0.0001)r.y=0.0001;
float sir=max(sz.x+1.6,3.4); float vys=2.62; float hl=3.2+2.2*frac(zr*7.31); float3 o=float3(q.x+(sir-sz.x)*0.5,q.y+0.42,0.0);
float tx=((r.x>0.0?sir:0.0)-o.x)/r.x; float ty=((r.y>0.0?vys:0.0)-o.y)/r.y; float tz=hl/r.z; float t=min(tx,min(ty,tz)); float3 h=o+r*t;
float3 st=lerp(float3(0.62,0.58,0.50),float3(0.50,0.56,0.60),frac(zr*13.7)); st=lerp(st,float3(0.72,0.62,0.42),step(0.7,frac(zr*5.3))); float3 c=st;
if(ty<=min(tx,tz)) c=r.y>0.0?float3(0.22,0.14,0.08):float3(0.80,0.80,0.78);
else if(tz<=tx){ float2 e=h.xy/float2(sir,vys); float2 ob=abs(e-float2(0.3+0.4*frac(zr*3.1),0.38)); c=lerp(c,float3(frac(zr*17.1),frac(zr*23.3),frac(zr*29.9))*0.5+0.08,step(max(ob.x*sir/0.42,ob.y*vys/0.30),1.0)); c=lerp(c,float3(0.17,0.10,0.06),step(0.62,e.y)*step(abs(e.x-(0.25+0.5*frac(zr*41.7)))*sir,0.75)); }
float3 lv=h-float3(sir*0.5,0.25,hl*0.5); float sv=1.0/(1.0+dot(lv,lv)*0.35); float on=step(frac(zr*57.3+0.13),Sviti);
float3 lb=lerp(float3(1.0,0.66,0.34),lerp(float3(1.0,0.80,0.56),float3(0.90,0.95,1.0),step(0.80,frac(zr*91.3))),step(0.52,frac(zr*91.3))); float jas=(60.0+150.0*frac(zr*37.7))*lerp(1.0,1.6,Vecer);
float3 vn=c*(Den*70.0*exp(-h.z*0.45)+0.02)+c*lb*on*jas*sv*1.6;
float zv=frac(zr*71.9); float rad=0.82+0.18*sin(q.x*52.0+zr*40.0); float3 lt=lerp(float3(0.78,0.76,0.70),float3(0.62,0.50,0.40),step(0.6,frac(zr*19.7)))*rad; float3 lo=lt*(Den*120.0+on*jas*0.55*lb);
float kr=(0.16+0.20*frac(zr*83.1))*sz.x; float dr=zv<0.45?step(min(q.x,sz.x-q.x),kr):0.0; vn=lerp(vn,lo,dr*0.92); vn=lerp(vn,lo,step(0.45,zv)*step(zv,0.62)*0.62);
float zal=step(0.62,zv)*step(zv,0.72)*step(q.y,sz.y*(0.3+0.7*frac(zr*11.9))); vn=lerp(vn,lo*smoothstep(0.15,0.45,abs(frac(q.y/0.05)-0.5)*2.0),zal*0.9);
float2 e2=min(q,sz-q); float nk=max(1.0,floor(sz.x/0.78+0.5)); float bu=sz.x/nk; float sl=bu*0.5-abs(frac(q.x/bu)-0.5)*bu; float w=max(length(P-K)*0.000018,0.004);
float ram=1.0-smoothstep(0.055-w*0.5,0.055+w*0.5,min(min(e2.x,e2.y),sl+0.018)); float3 br=lerp(float3(0.74,0.74,0.72),float3(0.30,0.17,0.09),step(0.86,frac(zr*2.9)));
float F=0.04+0.96*pow(1.0-saturate(dot(V,N)),5.0); Zare=vn*(1.0-F)*(1.0-ram); Drsnost=lerp(0.035,0.42,ram); Odraz=0.5; Normala=normalize(N+T*(S.n(q*1.3+zr*50.0)-0.5)*0.022*(1.0-ram)+float3(0.0,0.0,1.0)*(S.n(q*1.1+zr*90.0)-0.5)*0.016*(1.0-ram)); return br*ram+0.004;'''),
    # ---------------------------------------------------------------- pevné věci
    'M_Vrchol': dict(
        vstupy=BARVY + [('P', 'P'), ('N', 'N')] + STAV, dvoustranny=True,
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Odraz', 1, 'MP_SPECULAR')],
        kod=SUM + '''float2 p=P.xy*0.01; float3 a=float3(B.x,B.y,G.x); float r=clamp(G.y,0.05,0.95); float3 nn=N; float pv=0.6; float road=0.0; float rov=0.0;
''' + POCASI + '''Drsnost=r; Odraz=0.5; return saturate(a);'''),
    'M_Kolej': dict(
        vstupy=[('UV', 'uv0'), ('P', 'P'), ('N', 'N'), ('K', 'kam'), ('D', 'tex:Sterk:det_4:data')] + STAV, dvoustranny=True,
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Odraz', 1, 'MP_SPECULAR'), ('Normala', 3, 'MP_NORMAL')],
        kod=SUM + '''// štěrkové lože s pražci po 62 cm; UV = (staničení, vzdálenost od osy) v metrech
float2 p=P.xy*0.01; float d=length(P-K)*0.01; float dd=smoothstep(70.0,20.0,d); float3 e=''' + det('D', 1.3) + '''; float s=UV.x; float l=UV.y;
float3 a=lerp(float3(0.21,0.195,0.175),float3(0.115,0.105,0.095),saturate(0.5+(0.5-e.r)*1.6*dd))*(0.85+0.3*S.f(p*0.6)); a=lerp(a,float3(0.16,0.115,0.08),0.30*(1.0-smoothstep(0.1,0.5,abs(abs(l)-0.72))));
float f=abs(frac(s/0.62)-0.5)*0.62; float w=max(length(P-K)*0.000014,0.004); float pr=smoothstep(0.13+w,0.13-w,f)*step(abs(l),1.22)*smoothstep(0.5,0.2,w); a=lerp(a,float3(0.36,0.35,0.33)*(0.86+0.2*S.n(p*31.0)),pr*0.9);
float3 nn=normalize(N+float3((e.bg*2.0-1.0)*float2(1.0,-1.0),0.0)*1.2*dd*(1.0-pr)); float r=0.93; float pv=0.5; float road=0.0; float rov=0.0;
''' + POCASI + '''Drsnost=r; Odraz=0.35; Normala=nn; return saturate(a);'''),
    'M_Plot': dict(
        vstupy=[('UV', 'uv0'), ('P', 'P'), ('K', 'kam')] + BARVY, dvoustranny=True, michani='MASKED',
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Kryti', 1, 'MP_OPACITY_MASK')],
        kod='''// drátěné pletivo se sloupky; UV = (podél, výška) v metrech
float w=length(P-K)*0.0000115; float2 g=abs(frac(float2(UV.x+UV.y,UV.x-UV.y)/0.075)-0.5)*0.075; float dr=smoothstep(0.0024+w,0.0024,0.0375-max(g.x,g.y)); float sl=smoothstep(0.030+w,0.030,abs(frac(UV.x/2.5)-0.5)*2.5); float pr=smoothstep(0.018+w,0.018,abs(UV.y-1.58))+smoothstep(0.018+w,0.018,abs(UV.y-0.06));
Kryti=saturate(max(max(dr,lerp(0.0,0.22,saturate(w*40.0))),max(sl,pr))); Drsnost=0.55; return float3(B.x,B.y,G.x);'''),
    'M_Sklo': dict(
        vstupy=BARVY + [('N', 'N'), ('V', 'V')], dvoustranny=True, michani='TRANSLUCENT', pruhledne=True,
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Odraz', 1, 'MP_SPECULAR'), ('Kryti', 1, 'MP_OPACITY')],
        kod='''float F=0.05+0.95*pow(saturate(1.0-abs(dot(N,V))),5.0); Drsnost=0.04; Odraz=0.5; Kryti=saturate(0.16+F*0.7); return float3(B.x,B.y,G.x)*0.2;'''),
    'M_Svit': dict(
        vstupy=BARVY + [('Vecer', 'mpc:Noc')], dvoustranny=True,
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Zare', 3, 'MP_EMISSIVE_COLOR')],
        kod='''float3 a=float3(B.x,B.y,G.x); Drsnost=0.35; Zare=a*Vecer*lerp(1700.0,5200.0,step(0.1,max(a.r,max(a.g,a.b)))); return a*0.8;'''),
    # ---------------------------------------------------------------- vozidla
    'M_VrcholVuz': dict(
        vstupy=BARVY + [('Mokro', 'mpc:Mokro')], dvoustranny=True,
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Odraz', 1, 'MP_SPECULAR')],
        kod='''float r=clamp(G.y,0.05,0.95); Drsnost=lerp(r,min(r,0.35),Mokro*0.7); Odraz=0.5; return float3(B.x,B.y,G.x)*lerp(1.0,0.8,Mokro*step(0.3,r));''',
        vs=dict(vstupy=KOLA_VSTUPY, kod=KOLA, prostor='LOCAL')),
    'M_Lak': dict(
        vstupy=[('Barva', 'cpb:Barva:0:0.45,0.46,0.47'), ('P', 'P'), ('N', 'N'), ('Mokro', 'mpc:Mokro'), ('Snih', 'mpc:Snih')], dvoustranny=True, stinovani='CLEAR_COAT',
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Kov', 1, 'MP_METALLIC')],
        kod=SUM + '''float sn=smoothstep(1.0-Snih,1.25-Snih,S.f(P.xy*0.02)*0.5+0.5)*smoothstep(0.55,0.85,N.z)*step(0.02,Snih)*0.9; Drsnost=lerp(0.34,0.75,sn); Kov=lerp(0.25,0.0,sn); return lerp(Barva,float3(0.80,0.83,0.88),sn);''',
        vs=dict(vstupy=KOLA_VSTUPY, kod=KOLA, prostor='LOCAL')),
    'M_LakStojici': dict(
        vstupy=[('Barva', 'ins:0:0.45,0.46,0.47'), ('P', 'P'), ('N', 'N'), ('Snih', 'mpc:Snih')], dvoustranny=True, stinovani='CLEAR_COAT',
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Kov', 1, 'MP_METALLIC')],
        kod=SUM + '''float sn=smoothstep(1.05-Snih*1.1,1.2-Snih*1.1,S.f(P.xy*0.02)*0.4+0.6)*smoothstep(0.45,0.80,N.z)*step(0.02,Snih); Drsnost=lerp(0.34,0.75,sn); Kov=lerp(0.25,0.0,sn); return lerp(Barva,float3(0.80,0.83,0.88),sn);'''),
    'M_Svetlo': dict(
        vstupy=BARVY + [('Vecer', 'mpc:Noc'), ('Jede', 'cpd:Svetla:5:0')], dvoustranny=True,
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Zare', 3, 'MP_EMISSIVE_COLOR')],
        kod='''Drsnost=0.08; Zare=float3(1.0,0.96,0.90)*lerp(2500.0,14000.0,Vecer)*saturate(Jede-2.0*step(1.5,Jede)); return float3(0.62,0.64,0.66);'''),
    'M_Brzda': dict(
        vstupy=BARVY + [('Vecer', 'mpc:Noc'), ('Jede', 'cpd:Svetla:5:0')], dvoustranny=True,
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Zare', 3, 'MP_EMISSIVE_COLOR')],
        kod='''Drsnost=0.12; Zare=float3(1.0,0.045,0.03)*(260.0*Vecer*saturate(Jede)+1900.0*step(1.5,Jede)); return float3(0.32,0.012,0.012);'''),
    'M_Semafor': dict(
        vstupy=[('UV', 'uv0'), ('N', 'N'), ('V', 'V'), ('Vecer', 'mpc:Noc'), ('Stav', 'cpd:Stav:0:0')],
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Zare', 3, 'MP_EMISSIVE_COLOR')],
        kod='''float s=floor(Stav+0.5); float on=UV.x<0.5?fmod(s,2.0):(UV.x<1.5?fmod(floor(s*0.5),2.0):floor(s*0.25));
float3 b=UV.x<0.5?float3(1.0,0.045,0.02):(UV.x<1.5?float3(1.0,0.42,0.02):float3(0.04,1.0,0.42));
Drsnost=0.25; Zare=b*on*lerp(9000.0,2600.0,Vecer)*(0.3+0.7*pow(saturate(dot(V,N)),1.5)); return b*0.05;'''),
    'M_OknoVozu': dict(
        vstupy=[('UV', 'uv0'), ('Vecer', 'mpc:Noc'), ('N', 'N'), ('V', 'V'), ('Jede', 'cpd:Svetla:5:0')], dvoustranny=True,
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Zare', 3, 'MP_EMISSIVE_COLOR')],
        kod=SUM + '''// tmavé sklo, za ním sedadla a cestující; po setmění rozsvícený vůz
float s=UV.x/0.72; float i=floor(s); float2 q=float2(frac(s)-0.5,UV.y-1.55); float je=step(0.45,S.h(float2(i,3.0))); float hl=smoothstep(0.012,0.0,length(q-float2(0.0,0.17))-0.105); float te=smoothstep(0.02,0.0,max(abs(q.x)-0.20,abs(q.y+0.12)-0.17)); float se=smoothstep(0.02,0.0,max(abs(q.x)-0.23,abs(q.y+0.30)-0.18));
float3 c=float3(0.20,0.19,0.17)*(0.6+0.6*smoothstep(0.8,2.4,UV.y)); c=lerp(c,float3(0.05,0.07,0.12),se); c=lerp(c,float3(S.h(float2(i,5.0)),S.h(float2(i,7.0)),S.h(float2(i,9.0)))*0.16+0.02,te*je); c=lerp(c,float3(0.22,0.14,0.10),hl*je);
float F=0.04+0.96*pow(saturate(1.0-abs(dot(N,V))),5.0); Zare=c*float3(1.0,0.92,0.78)*(6.0+330.0*Vecer*saturate(Jede+0.0))*(1.0-F); Drsnost=0.045; return float3(0.006,0.008,0.010);'''),
    # ---------------------------------------------------------------- zeleň
    'M_Listi': dict(
        vstupy=[('UV', 'uv0'), ('P', 'P'), ('L', 'tex:Listi:listi:barva4'), ('Nah', 'nahoda'), ('Podzim', 'mpc:Podzim'), ('Holo', 'mpc:Holo'), ('Snih', 'mpc:Snih'), ('N', 'N'), ('K', 'kam')], dvoustranny=True, michani='MASKED', stinovani='TWO_SIDED_FOLIAGE',
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Odraz', 1, 'MP_SPECULAR'), ('Kryti', 1, 'MP_OPACITY_MASK'), ('Prosvit', 3, 'MP_SUBSURFACE_COLOR')],
        kod=SUM + '''float4 t=Texture2DSample(L,LSampler,UV); float je=step(2.5,floor(UV.x*4.0)); float3 a=t.rgb; float l=dot(a,float3(0.3,0.6,0.1)); // čtvrtý sloupec atlasu jsou jehličnany
a*=0.86+0.30*Nah; a=lerp(a,l*lerp(float3(2.2,1.35,0.25),float3(2.5,0.72,0.20),Nah),Podzim*(1.0-je)*(0.55+0.45*Nah)); float sn=Snih*smoothstep(0.1,0.7,N.z)*0.8; a=lerp(a,float3(0.80,0.83,0.88),sn);
float hs=S.h(floor(P.xy*0.09)+floor(P.z*0.09)*17.0); float zb=step(Holo*(1.0-je),hs*0.98+0.01); Kryti=t.a*zb; Drsnost=0.62; Odraz=0.16; Prosvit=a*float3(1.1,1.15,0.7)*(1.0-sn);
if(zb<0.5){ // opadané listí: na jeho kartě zůstane holá větvička s postranními pruty
 float2 u=float2(frac(UV.x*4.0),1.0-UV.y); float hk=frac(sin(dot(floor(abs(N)*97.0+0.5),float3(12.71,31.17,7.47)))*43758.55); float x=u.x-0.5+0.09*sin(u.y*4.7+hk*6.28)*u.y;
 float wi=lerp(0.013,0.005,u.y); float b=(u.y>0.98||u.y<0.01)?1.0:abs(x)-wi;
 for(int i=0;i<7;i++){ float f=float(i); float y0=0.05+0.125*f+0.05*frac(hk*7.1+f*0.37); float si=frac(f*0.5)<0.25?1.0:-1.0; float2 e=normalize(float2(0.62+0.30*frac(hk*3.3+f*0.61),0.80)); float2 q=float2(x*si,u.y-y0); float dl=0.50*(1.0-0.62*y0);
  float k=clamp(dot(q,e),0.0,dl); float w=lerp(0.0085,0.0035,k/dl); float v=length(q-e*k)-w; if(v<b){ b=v; wi=w; } }
 float w=max(length(P-K)*0.0000075,wi); Kryti=(b+wi<w&&hk>0.25&&S.h(floor(u*22.0)+floor(hk*91.0))<max(0.30,min(1.0,wi/w*1.35)))?1.0:0.0;
 a=lerp(float3(0.060,0.053,0.045)*(0.75+0.5*Nah),float3(0.80,0.83,0.88),Snih*smoothstep(0.15,0.65,abs(N.z))*0.75); Drsnost=0.95; Odraz=0.10; Prosvit=float3(0.0,0.0,0.0); }
return saturate(a);''',
        vs=dict(vstupy=[('P', 'P'), ('T', 'cas'), ('Vyska', 'uv1x'), ('VitrX', 'mpc:VitrX'), ('VitrY', 'mpc:VitrY')], prostor='WORLD',
                kod=VITR + '''float tr=sin(T*6.7+P.x*0.05+P.z*0.07)*sin(T*4.3+P.y*0.06)*vf*0.55*Vyska; return float3(vs*vk+float2(tr,-tr)*0.6,tr);''')),
    'M_Kura': dict(
        vstupy=[('UV', 'uv0'), ('C', 'tex:Kura:kura_0:barva'), ('Mokro', 'mpc:Mokro')],
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS')],
        kod='''float3 a=Texture2DSample(C,CSampler,UV).rgb; Drsnost=lerp(0.92,0.7,Mokro); return a*0.8*(1.0-0.35*Mokro);''',
        vs=dict(vstupy=[('P', 'P'), ('T', 'cas'), ('Vyska', 'uv1x'), ('VitrX', 'mpc:VitrX'), ('VitrY', 'mpc:VitrY')], prostor='WORLD', kod=VITR + 'return float3(vs*vk,0.0);')),
    # ---------------------------------------------------------------- okolí a voda
    'M_Okoli': dict(
        vstupy=[('UV', 'uv0'), ('P', 'P'), ('N', 'N'), ('C', 'tex:Okoli:okoliN_0:barva')] + STAV + OBDOBI, dvoustranny=True,
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Odraz', 1, 'MP_SPECULAR')],
        kod=SUM + '''float2 p=P.xy*0.01; float3 a=Texture2DSample(C,CSampler,UV).rgb; float ze=smoothstep(0.0,0.02,a.g-max(a.r,a.b)*0.96); float3 nn=N; float r=0.92; float pv=1.0-ze; float road=0.0; float rov=0.0;
''' + TRAVA + '''a=lerp(a,tr,ze*0.7); ''' + POCASI + '''Drsnost=r; Odraz=0.3; return saturate(a);'''),
    'M_Voda': dict(
        vstupy=[('P', 'P'), ('K', 'kam'), ('T', 'cas'), ('VitrX', 'mpc:VitrX'), ('VitrY', 'mpc:VitrY')],
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Odraz', 1, 'MP_SPECULAR'), ('Normala', 3, 'MP_NORMAL')],
        kod=SUM + '''float2 p=P.xy*0.01; float d=length(P-K)*0.01; float2 vs=float2(VitrX,VitrY); float vf=length(vs); float2 dr=normalize(vs+0.001); float2 g=float2(0.0,0.0); float e=0.05;
float2 q=p*0.42-dr*T*0.35; float c=S.f(q); g+=float2(S.f(q+float2(e,0.0))-c,S.f(q+float2(0.0,e))-c)/e*0.16; q=p*1.7+dr.yx*T*0.5; c=S.f(q); g+=float2(S.f(q+float2(e,0.0))-c,S.f(q+float2(0.0,e))-c)/e*0.10/(1.0+d*0.006);
Normala=normalize(float3(-g*(0.25+vf*0.07),1.0)); Drsnost=lerp(0.05,0.16,saturate(d/900.0)); Odraz=0.255; return float3(0.030,0.038,0.026);'''),
    # ---------------------------------------------------------------- lidé: kosti v textuře, ohýbání ve vertex shaderu
    'M_Lide': dict(
        vstupy=[('UV', 'uv0'), ('T', 'tex:Obleceni:lide_0:barva4'), ('Mokro', 'mpc:Mokro')], dvoustranny=True, michani='MASKED', normala_z_vs=True,
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Drsnost', 1, 'MP_ROUGHNESS'), ('Kryti', 1, 'MP_OPACITY_MASK')],
        kod='''float4 t=Texture2DSample(T,TSampler,UV); float3 a=t.rgb*0.82; a=lerp(dot(a,float3(0.3,0.6,0.1)),a,0.72); Kryti=t.a; Drsnost=0.80; return a*(1.0-0.18*Mokro);''',
        vs=dict(prostor='LOCAL', vystup_normala=True,
                vstupy=[('A', 'uv1'), ('W0', 'uv2'), ('W1', 'uv3'), ('P0', 'uv4'), ('P1', 'uv5'), ('P2', 'uv6'), ('T', 'cas'), ('KT', 'tex:Kosti:kosti:hdr'), ('Rada', 'cpd:Rada:0:0'), ('Snimku', 'cpd:Snimku:1:20'), ('Delka', 'cpd:Delka:2:1.2'), ('Posun', 'cpd:Posun:3:0')],
                kod='''struct Kost{ float3 b(Texture2D<float4> t,int r,int j,float3 p,float w){ int3 c=int3((r%8)*92+j*4,r/8,0); return t.Load(c).rgb*p.x+t.Load(c+int3(1,0,0)).rgb*p.y+t.Load(c+int3(2,0,0)).rgb*p.z+t.Load(c+int3(3,0,0)).rgb*w; } }; Kost O;
float s=frac((T+Posun)/max(Delka,0.05))*Snimku; int f0=int(floor(s)); float u=s-floor(s); int r0=int(Rada+0.5)+f0; int r1=int(Rada+0.5)+(f0+1>=int(Snimku+0.5)?0:f0+1);
float3 p=float3(P0.x,P0.y,P1.x); float3 n=float3(P2.x,P2.y,P1.y); int4 j=int4(int(fmod(A.x+0.5,32.0)),int((A.x+0.5)/32.0),int(fmod(A.y+0.5,32.0)),int((A.y+0.5)/32.0)); float4 w=float4(W0,W1); float3 q=float3(0.0,0.0,0.0); float3 m=float3(0.0,0.0,0.0);
for(int i=0;i<4;i++){ if(w[i]<0.01)continue; q+=lerp(O.b(KT,r0,j[i],p,1.0),O.b(KT,r1,j[i],p,1.0),u)*w[i]; m+=O.b(KT,r0,j[i],n,0.0)*w[i]; }
q/=max(w.x+w.y+w.z+w.w,0.01); m=normalize(m+0.00001); Smer=m.xzy; return (q-p).xzy*100.0;''')),
    # ---------------------------------------------------------------- obloha a srážky
    'M_Dest': dict(
        vstupy=[('UV', 'uv0'), ('Jas', 'mpc:Jas'), ('Dest', 'mpc:Dest'), ('SnehPada', 'mpc:SnehPada')], dvoustranny=True, michani='TRANSLUCENT', stinovani='UNLIT', obdoba='SURFACE',
        hlavni=(3, 'MP_EMISSIVE_COLOR'), vystupy=[('Kryti', 1, 'MP_OPACITY')],
        kod='''float2 c=UV*2.0-1.0; float ka=(1.0-abs(c.x))*smoothstep(0.0,0.3,UV.y)*smoothstep(1.0,0.7,UV.y)*0.20; float vl=saturate(1.0-dot(c,c))*0.85; Kryti=lerp(ka,vl,step(0.01,SnehPada))*saturate(max(Dest,SnehPada)*1.6); return float3(0.86,0.92,1.0)*Jas;''',
        vs=dict(prostor='WORLD', vstupy=[('UV', 'uv0'), ('A', 'uv1'), ('C', 'uv2'), ('P', 'P'), ('K', 'kam'), ('T', 'cas'), ('VitrX', 'mpc:VitrX'), ('VitrY', 'mpc:VitrY'), ('Dest', 'mpc:Dest'), ('SnehPada', 'mpc:SnehPada')],
                kod='''// krychle 26 m kolem kamery, kapky se v ní přetáčejí; mimo sílu deště se schovají
float bo=2600.0; float sn=step(0.01,SnehPada); float3 v=lerp(float3(VitrX*60.0,VitrY*60.0,-880.0-C.y*160.0),float3(VitrX*45.0+sin(T*0.9+C.y*40.0)*22.0,VitrY*45.0+cos(T*0.7+C.y*70.0)*22.0,-105.0-C.y*45.0),sn);
float3 w=float3(A,C.x)*bo+v*T; float3 re=frac((w-K)/bo)-0.5; float3 s=K+re*bo; float3 d=normalize(v); float3 k=normalize(cross(d,s-K)+float3(0.0001,0.0,0.0)); float3 up=lerp(d*-1.0,normalize(cross(k,s-K)),sn); float si=step(C.y,max(Dest,SnehPada)*1.05);
float2 r=lerp(float2(0.32,34.0),float2(1.7,1.7)*(0.6+0.8*C.y),sn)*si; return s+k*(UV.x-0.5)*r.x+up*(UV.y-0.5)*r.y-P;''')),
    'M_Mraky': dict(
        vstupy=[('P', 'P'), ('T', 'cas'), ('Obl', 'mpc:Oblacnost'), ('Zat', 'mpc:Zatazeno'), ('Spod', 'mpc:MrakSpod'), ('Vys', 'mpc:MrakVyska'), ('VitrX', 'mpc:VitrX'), ('VitrY', 'mpc:VitrY')], domena='VOLUME', michani='ADDITIVE',
        hlavni=(3, 'MP_BASE_COLOR'), vystupy=[('Hustota', 3, 'MP_SUBSURFACE_COLOR')],
        kod=SUM + '''// objemové mraky: pokrytí z plošného šumu, tvar z výšky ve vrstvě, okraje rozleptá prostorový šum; Hustota je extinkce na metr
struct Sum3{ float h(float3 p){ uint3 q=uint3(int3(floor(p)))*uint3(1597334673u,3812015801u,2798796415u); uint n=(q.x^q.y^q.z)*1597334673u; return float(n)*2.3283064e-10; }
 float m(float3 p){ float3 i=floor(p); float3 f=p-i; f=f*f*(3.0-2.0*f); return lerp(lerp(lerp(h(i),h(i+float3(1.0,0.0,0.0)),f.x),lerp(h(i+float3(0.0,1.0,0.0)),h(i+float3(1.0,1.0,0.0)),f.x),f.y),lerp(lerp(h(i+float3(0.0,0.0,1.0)),h(i+float3(1.0,0.0,1.0)),f.x),lerp(h(i+float3(0.0,1.0,1.0)),h(i+float3(1.0,1.0,1.0)),f.x),f.y),f.z); } }; Sum3 V;
float3 p=P*0.01; float vy=p.z+dot(p.xy,p.xy)/12742000.0; float h=(vy-Spod)/max(Vys,1.0); float2 o=float2(VitrX,VitrY)*T*2.2;
if(h>0.0&&h<1.0){ float c=S.f((p.xy-o)/5200.0+11.3); float ba=smoothstep(1.0-Obl-0.12,1.0-Obl+0.22,c*0.86+0.10);
 if(ba>0.0){ float pr=lerp(smoothstep(0.0,0.10,h)*smoothstep(1.0,0.25+0.55*c,h),smoothstep(0.0,0.16,h)*smoothstep(1.0,0.72,h),Zat); float3 q=p-float3(o,0.0); float d=V.m(q/860.0)*0.58+V.m(q/310.0+5.0)*0.29+V.m(q/105.0+9.0)*0.13; float hu=saturate(ba*pr*1.25-(1.0-d)*lerp(0.72,0.28,Zat)); Hustota=float3(1.0,1.0,1.0)*hu*lerp(0.075,0.040,Zat); } }
return float3(0.98,0.985,0.99);'''),
    'M_Hvezdy': dict(
        vstupy=[('V', 'V'), ('Hvezdy', 'mpc:Hvezdy')], dvoustranny=True, michani='ADDITIVE', stinovani='UNLIT',
        hlavni=(3, 'MP_EMISSIVE_COLOR'), vystupy=[],
        kod=SUM + '''float3 d=-V; float az=atan2(d.y,d.x); float el=asin(clamp(d.z,-1.0,1.0)); float2 g=float2(az*cos(el),el)*90.0; float2 i=floor(g); float2 f=frac(g)-0.5; float h=S.h(i+300.0); float2 o=float2(S.h(i+17.0),S.h(i+41.0))-0.5; float r=length(f-o*0.7);
float m=pow(S.h(i+93.0),6.0); float s=smoothstep(0.10,0.0,r)*step(0.72,h)*(0.03+m); return lerp(float3(0.75,0.85,1.0),float3(1.0,0.86,0.70),S.h(i+61.0))*s*Hvezdy*smoothstep(0.02,0.25,d.z);'''),
}
# stěny, u kterých z dat nejde poznat vnější strana (atiky, zdi mezi domy): stejný vzhled, vidět z obou stran
MATERIALY['M_Fasada2'] = dict(MATERIALY['M_Fasada'], dvoustranny=True)
