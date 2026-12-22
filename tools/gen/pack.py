# .bin → gzip → base64 .txt (hostitel stránky neumí obecné binární soubory)
import glob,gzip,base64,os
D="/home/claude/barrandov/web/data/"; t=0
for f in glob.glob(D+"*.bin"):
    o=f+".txt"
    if not os.path.exists(o) or os.path.getmtime(o)<os.path.getmtime(f): open(o,"wb").write(base64.b64encode(gzip.compress(open(f,"rb").read(),9)))
    t+=os.path.getsize(o); print(os.path.basename(o),os.path.getsize(o)//1024,"kB")
print("%.1f MB"%(t/1e6))
