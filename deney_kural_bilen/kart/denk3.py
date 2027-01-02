# son mimari (M) ile cevrimdisi m_duzeni ayni mi: ShanghaiTech, tekerlekli turler yerine tek cumle (K1)
import json, os, sys
os.environ["IKI_KIP"]="1"; BU=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.path.join(BU,".."),BU]
import numpy as np, nadirlik as ND, features as F, canli_t1 as T, karar as K, m_duzeni_cekirdek as M
from kural_bilen_pc_kos import C, S1
d="shanghaitech"; z=np.load(os.path.join(BU,"t1_tablo.npz")); m=T.MotorT1.__new__(T.MotorT1); m.tb={k[2:]:T.Tablo(z[k],z["q_"+k[2:]]) for k in z.files if k[:2]=="x_"}; m.qm=m.tb.pop("model"); m.km=None; m.esik=4.44; m.taban=K.sozlesme_yukle("shanghaitech_tekerlek"); m.duzen="m"; m.ilk=T.Kurulum(m.taban,m.tb,None); m.ilk.model_gerek=True
U=M.t0(d,M.TEK); W=M.mdl(d,"K1",[len(m.ilk.turler)-1]); D={}
for l in open(os.path.join(S1.PC,d+"_K1.jsonl"),encoding="utf-8"):
    x=json.loads(l)
    if "vid" in x: D.setdefault(x["vid"],[]).append(x)
f=n=0
for v in sorted(U)[::5]:
    k=T.KararT1(m,24.0); P={}
    for x in D[v]:
        p=np.zeros(len(m.ilk.turler)+1); p[0]=1.0
        if x["lg"] is not None: g=np.exp(np.array(x["lg"])-max(x["lg"])); p=g/g.sum()
        P[x["f"]+int(round(1.098*24))]=(p,m.ilk,x["f"])
    y=[]
    for i,r in enumerate(F.frames_dense(F.load_jsonl(os.path.join(C.SONUC,"dumps",d,v+".jsonl")),len(U[v]),24.0)):
        if i in P: k.son=P[i]
        y.append(k.step(dict(r))["score"]>=.5)
    k.bitir(); f+=int((np.array(y)!=(U[v]|W[v])).sum()); n+=len(y)
print("M, kart surumu - cevrimdisi: farkli kare",f,"/",n,"turler",m.ilk.turler[-1])
