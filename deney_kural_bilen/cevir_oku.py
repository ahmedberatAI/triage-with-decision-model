# Bayrak cevirme sinamasi (3_mimari 6.1) olcutleri
import json, os, numpy as np
B=os.path.dirname(os.path.abspath(__file__)); I=json.load(open(B+"/tasarim/girdi/shanghaitech_istem.json",encoding="utf-8")); j=1+I["turler"].index("running"); M={}; A={}
for l in open(B+"/tasarim/lojit/cevir.jsonl"):
    d=json.loads(l); M.setdefault(d["kip"],{})[(d["vid"],d["f"])]=d["lg"][j]-d["lg"][0]; A.setdefault(d["kip"],[]).append(int(np.argmax(d["lg"])))
k=sorted(M["K1"]); v={q:np.array([M[q][x] for x in k]) for q in M}
print({q:(len(x),"ortanca %.2f"%np.median(x),"sifirin ustu %%%.0f"%(100*np.mean(x>0))) for q,x in v.items()})
print("en olasi secenek:",{q:{(["yok"]+I["turler"])[i]:A[q].count(i) for i in set(A[q])} for q in A})
d2,d3=np.median(v["K1"]-v["K2"]),np.median(v["K1"]-v["K3"]); a=np.mean(v["K1"]>0)<.8; b=(d2<.5,d3<.5); c=np.mean(v["K4"]>0)>.05
print("K1->K2 dusus %.2f, K1->K3 dusus %.2f | yok sayiyor: %s | kopyaliyor (K2, K3): %s | uyduruyor: %s"%(d2,d3,a,b,c))
