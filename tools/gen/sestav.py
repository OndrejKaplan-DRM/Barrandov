# Sestaví složku dist/ pro zveřejnění: bez surových .bin, bez importní mapy; vypíše počty a velikosti
import os,shutil,re,glob
W='/home/claude/barrandov/web/'; D='/home/claude/d/'
if os.path.exists(D): shutil.rmtree(D)
os.makedirs(D+'data')
for d in('js','lib','font'): shutil.copytree(W+d,D+d)
shutil.copy(W+'styl.css',D)
h=open(W+'index.html').read(); h=re.sub(r'<script type="importmap">.*?</script>\n','',h); open(D+'index.html','w').write(h)
for f in glob.glob(D+'js/*.js'):
    s=open(f).read(); s=s.replace("from 'three'","from '../lib/three.module.min.js'"); open(f,'w').write(s)
vyn={'budovy.bin'}
for f in glob.glob(W+'data/*'):
    if f.endswith('.bin') or re.match(r'[cmf]_-?\d',os.path.basename(f)): continue
    shutil.copy(f,D+'data/')
F=[(os.path.relpath(os.path.join(r,x),D),os.path.getsize(os.path.join(r,x))) for r,_,n in os.walk(D) for x in n]; print('souborů',len(F),'celkem %.1f MB'%(sum(s for _,s in F)/1e6),'největší',max(F,key=lambda x:x[1]))
