# -*- coding: utf-8 -*-
"""Rapor metnindeki sayilar -> sonuc dosyalari. python t1_denetim.py"""
import json, math, os, re
BU=os.path.dirname(os.path.abspath(__file__)); D=os.path.join(BU,"..","deney_kural_bilen"); J=lambda a:json.load(open(os.path.join(D,a),encoding="utf-8"))
G,Y,I,E,M,Q,S=J("t1_gelistirme.json"),J("t1_yeni.json"),J("dogrulama/sonuc.json"),J("dogrulama/ek2.json"),J("m_duzeni.json"),J("kart/ozet.json"),J("sinirlar.json"); IK=I["kol"]
T=open(os.path.join(BU,"t1_raporu.tex"),encoding="utf-8").read()
for m in re.finditer(r"\\newcommand\{\\(\w+)\}\{([^}]*)\}",open(os.path.join(BU,"tablo_t1","say.tex"),encoding="utf-8").read()): T=T.replace("\\"+m[1]+"{}",m[2]).replace("\\"+m[1],m[2])
duz=re.sub(r"[\$\{\}]|\\,","",T); n=u=0; s=lambda x,k=3:("%.*f"%(k,x)).replace(".",","); i=lambda x:("%+.3f"%x).replace(".",",")
def var(t,ad):
    global n,u
    n+=1
    if t not in duz: u+=1; print("UYMAYAN",ad,t)
fark=lambda x,ad:var("%s [%s;%s]"%tuple(map(i,x)),ad)
for k,X in (("T0",G),("T0",Y),("T1",G),("T1",Y)): var(s(X[k]["ortalama"][0]),k)
for k in ("T0","T1","R0","Ce","HEP"): var(s(IK[k]["f1"][0]),"IITB "+k)
fark(G["T0-R0A"]["ortalama"],"gel T0-R0A"); fark(Y["T0-R0A"]["ortalama"],"yeni T0-R0A"); fark(Y["T0-Ce"]["ortalama"],"yeni T0-Ce"); fark(I["fark"]["T1-R0A"],"IITB T1-R0A"); fark(I["fark"]["T1-T0"],"IITB T1-T0")
for k in ("10 T0-R0","5 T0-R0","5 T0-Ce"): fark(E[k],k)
assert E["10 T0-Ce"][1]<0<E["10 T0-Ce"][2]; var(s(E["10 T0-T1"][0]),"10 T0-T1"); var(s(E["5 T0-T1"][0]),"5 T0-T1"); var(s(E["5 f1"]["T0"]),"5 T0")
assert [IK[k]["yakalanan"] for k in ("T0","R0")]==[150,122] and IK["T0"]["olay"]==153; var("150'sini","T0 yak"); var("122'sini","R0 yak"); var(s(IK["T0"]["olaysiz"],1),"T0 olaysiz"); var(s(IK["R0"]["olaysiz"],1),"R0 olaysiz"); var(s(IK["S30e"]["auc"],1),"model AUC"); var(s(IK["R0"]["auc"],1),"R0 AUC"); var(r"\%59,6","olayli kare"); assert round(100*I["olayli_kare"],1)==59.6
assert "| 12,8 (T0'ın kendi noktası) | 0,833 | 0,834 |" in open(os.path.join(D,"dogrulama","denetci","denetim.md"),encoding="utf-8").read(); var("0,833","gevsetilmis R0"); var(i(IK["R0"]["f1"][0]-IK["HEP"]["f1"][0]),"R0-taban")
var(r"\%"+s(100*math.exp(-3.007),1),"oran"); k=M["K1"]; assert k["tekerlekli"]==[80,99] and M["K1tr"]["tekerlekli"]==[79,99]; f=k["butun_olaylar"]; var(s(f["cumlesiz"]),"cumlesiz"); var(s(f["cumleyle"]),"cumleyle"); var(s(f["butun kurallar"]),"butun kurallar"); fark(f["katki"],"cumle katkisi")
assert S["dancing"]["puan"] is None; z=Q["uzun"]; var("%s dakika kesintisiz"%s(z["dk"],0),"uzun"); var("{:,}".format(z["karar"]).replace(",",".")+" karar","uzun karar"); var(s(Q["ekle"]["cumle"]["hazir_ms"][0]/1000,1)+" saniyede hazır","cumle hazir"); var(s(Q["ekle"]["cumle"]["ilk_karar_ms"][0]/1000,1)+" saniyede vermiştir","ilk karar"); assert z["kayip_kare"]==Q["uyku"]["kayip_kare"]==0 and not z["hata"]
MI=J("m_iitb.json"); fark(MI["M-T0"],"IITB M-T0"); assert MI["yak"]==[150,151]; var(s(MI["olaysiz"][1],1)+" dakikaya","M olaysiz"); U=os.path.join(D,"kart","sonuc","t1_uzun","uzun60.jsonl")
if os.path.exists(U): L=[json.loads(l)["dec"]["score"]>=.5 for l in open(U,encoding="utf-8")]; var("saatte "+s(60*sum(L)/len(L),1)+" dakika uyarıda","canli uyari")
else: print("atlandi: uzun60.jsonl (38 MB ham canli kayit) yok; canli uyari suresi denetlenmedi")
E3,KA=J("dogrulama/ek3.json"),J("dogrulama/kucuk_ag.json")
for b in ("10","5"): fark(E3[b+" T0"]["taban"],b+" taban"); var(s(KA[b+" T0-Msde"][0]),b+" kucuk ag farki"); var(str(E3[b+" T0"]["yakalanan"]),b+" T0 yak"); assert all(E3[b+" "+k]["taban"][0]<0 for k in ("R0","T1","Ce")) or b=="10"
assert [E3[k]["yakalanan"] for k in ("10 T0","10 R0","5 T0","5 R0")]==[149,142,119,94] and KA["5"]["Msde"]["f1"][0]<E3["HEP"]["f1"]; var("149'unu","149"); var("119'unu","119"); var("142 ve 94","142/94"); var(s(E3["5 T0"]["yanlis"],1)+" dakikasını","5 T0 test yanlis"); var(s(KA["tasinan"]["Msde"]["f1"][0])+" alır ve saatte "+s(KA["tasinan"]["Msde"]["olaysiz"],1),"kucuk ag")
GV=json.load(open(os.path.join(BU,"..","sonuclar","pc","gomme_video.json"),encoding="utf-8"))["MiniLM-L6/en"]["shanghaitech"]; g=GV["f1"]; var(s(g[0] if isinstance(g,list) else g),"gomme F1"); assert GV["yakalanan"]==72; var("72 olay","gomme yak"); var("%d~ms"%round(Q["uzun"]["model_ms"][1]),"H4"); assert Q["uzun"]["model_ms"][1]<2000
SK=json.load(open(os.path.join(BU,"..","sonuclar","pc","t1_sekil.json"),encoding="utf-8")); AC=open(os.path.join(BU,"sekil","t1_acilis.tex"),encoding="utf-8").read()
for k,x in (("hazir","54,6"),("kalibre","3,6")): n+=1; u+=not(s(SK["avenue"][k],1)==x and x+" dakika" in AC)
g=SK["egri"]; assert all(max(g[k],key=lambda r:(r[0]<=b)*r[1])[1]<=max(r[1] for r in g["T0"] if r[0]<=b) for k in g for b in (5,6,7,8,9,10)); assert g["T0"][0][1]==67 and max(r[1] for r in g["T1"] if r[0]<=4.02)==90; var("67 olaya","T0 alt esik"); var("90 olay","T1 4 dk")
print("denetlenen",n,"| uymayan",u)
