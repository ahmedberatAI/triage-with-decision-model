import json, os, numpy as np
import kural_bilen_pc_kos as KB, nadirlik as ND
from kural_bilen_pc_kos import r0
DEV=("shanghaitech","avenue"); tur=ND.tur; N={d:r0(d+"_normal") for d in DEV}
TB={t:ND.tablo([np.concatenate([s[:,tur(d).index(t)] for s in N[d].values()]) for d in DEV if t in tur(d)]) for t in sorted({t for d in DEV for t in tur(d)})}
QM=ND.tablo([np.concatenate(list(ND.model_puani("T1",d+"_normal").values())) for d in DEV]); g=np.linspace(0,1,100001); q=QM(g); E=4.435
def gerek(qm):
    i=np.nonzero(q<=qm)[0]; return float(g[i[0]]) if len(i) else None
o={"esik":E,"carpim":float(np.exp(-E)),"model_tek":gerek(np.exp(-E)),"tur":{}}
for t in TB:
    k=float(TB[t](np.array([.5]))[0]); x=np.exp(-E)/k; o["tur"][t]={"q":k,"gereken_q_model":min(float(x),1),"gereken_puan":0.0 if x>=1 else gerek(x)}
json.dump(o,open(os.path.join(KB.BU,"ters.json"),"w"),indent=1); print(json.dumps(o,indent=0))
