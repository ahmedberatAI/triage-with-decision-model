# her kume ve model icin: video sayisi, karar sayisi, beklenen pencere sayisi, bozuk satir, olasilik toplami
import sys, os, json, glob; sys.path.insert(0, os.path.expanduser('~/proje/kod'))
import numpy as np, common as C
PC=os.path.join(C.SONUC,"pc"); ES=os.path.join(C.SONUC,"etiketsiz")
def oku(y):
    K={}; bas=[]; boz=0; hata=0; mx=0; top=0
    for l in open(y,encoding="utf-8"):
        try: d=json.loads(l)
        except Exception: boz+=1; continue
        if "vid" not in d: bas.append(d); continue
        K.setdefault(d["vid"],[]).append(d.get("f",d.get("t")))
        if "p" not in d: hata+=1
        else: mx=max(mx,abs(sum(d["p"])-1)); top+=1
    return K,bas,boz,hata,mx,top
for h in ("ucsd","ucsd_normal","behave","caviar","caviar_normal"):
    V={os.path.basename(y)[:-6]:sum(1 for _ in open(y)) for y in glob.glob(os.path.join(C.SONUC,"dumps",h,"*.jsonl"))}
    r=[]
    for ad,y in (("S0",ES+"/%s_S0_secim.jsonl"%h),("S30",PC+"/%s_S30.jsonl"%h),("S4k400",PC+"/%s_S4k400.jsonl"%h),("S4",PC+"/%s_S4.jsonl"%h)):
        K,bas,boz,hata,mx,top=oku(y)
        r.append((ad,len(K),top,boz,hata,round(mx,4),sorted(set(V)-set(K))[:3],{v:len(x) for v,x in K.items()}))
    print(h,"video",len(V)," ".join("%s: %d video %d karar bozuk %d p'siz %d |1-top|%.4f eksik %s;"%x[:7] for x in r), "| pencereler ayni mi:", all(r[0][7]==x[7] for x in r))
