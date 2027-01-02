# -*- coding: utf-8 -*-
"""IITB-Corridor ornek kareleri (baslar bulanik) ve Avenue karesinin denetimi (WSL).  PROJE_ROOT=~/proje_iitb python t1_kare.py"""
import json, os, sys, cv2, numpy as np
D=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ""); P=os.path.expanduser("~/proje/veri/iitb/test/"); DU=os.path.expanduser("~/proje_iitb/sonuclar/dumps/iitb/")
for v,f in (("i027",191),("i055",505),("i111",131)):
    c=cv2.VideoCapture(P+v+".avi"); 
    for _ in range(f+1): ok,im=c.read()
    L=[json.loads(l) for l in open(DU+v+".jsonl")]; B=[]
    for d in L:
        if abs(int(d["f"])-f)<=1: B+=[(o,im.shape[1]/float(d["W"]),int(d["f"])==f) for o in d["objs"] if o["c"]==0 and o["p"]>=.15]
    for o,s,_ in B:
        x,y,w,h=[int(o[k]*s) for k in("x","y","w","h")]; a,b,e,g=max(int(x+.12*w),0),max(int(y-.03*h),0),min(int(x+.88*w),im.shape[1]),min(int(y+.2*h),im.shape[0])
        if e-a>3 and g-b>3: q=max(int(w*.35)|1,15); im[b:g,a:e]=cv2.GaussianBlur(im[b:g,a:e],(q,q),0)
    im=im[90:1080,0:1760]; im=cv2.resize(im,(1120,630),interpolation=cv2.INTER_AREA); cv2.imwrite(D+"rapor/sekil/iitb_%s.jpg"%v,im,[1,88]); print(v,len(B))
o=json.load(open(D+"sonuclar/pc/t1_sekil.json")); q=o["avenue_video"]["09"]; ic=lambda R:any(a<=911<=b for a,b in R); print("Avenue 09/911 hazir",ic(q["hazir"]),"dans",ic(q["dans"]),"kalibre",ic(q["kalibre"]))
T=sum(x["T"] for x in o["avenue_video"].values()); print("yalniz dans kurali dk/saat", 60*sum(b-a+1 for x in o["avenue_video"].values() for a,b in x["dans"])/T, 60*sum(b-a for x in o["avenue_video"].values() for a,b in x["dans"])/T, 60*sum(b-a+1 for x in o["avenue_video"].values() for a,b in x["hazir"])/T)
for v in("i027","i055","i111"): print(v,o["iitb"][v])
