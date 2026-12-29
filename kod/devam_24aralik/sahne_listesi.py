import sys, os, warnings; warnings.filterwarnings('ignore'); sys.path.insert(0, os.path.expanduser('~/proje/kod'))
import numpy as np, common as C, temiz_test as TT, canli_f1 as Y
for ds in sys.argv[1:]:
    fps=C.get_dataset_cfg(ds)["fps"]; ad=C.get_dataset_cfg(ds)["cats"]
    R,P=Y.yukle(ds,"kural"),Y.yukle(ds,"sc"); E=TT.etiket(ds,{v:len(R[v]) for v in P})
    for v in sorted(P):
        def ar(S):
            u=S.max(1)>=.5; return " ".join("%.1f-%.1f:%s"%(a/fps,(b+1)/fps,"/".join(sorted({ad[int(x)] for x in S[a:b+1].argmax(1)}))) for a,b in C.runs(u) if b-a>=2)
        e=" ".join("%.1f-%.1f:%s"%(a/fps,(b+1)/fps,"/".join(ad[k] for k in range(len(ad)) if E[v]["cats"][a:b+1,k].any()) or "?") for a,b in C.runs(E[v]["anom"]>0))
        print("%s %.0fs\n   OLAY  %s\n   RAKIP %s\n   URUN  %s"%(v,len(R[v])/fps,e,ar(R[v]),ar(P[v])))
