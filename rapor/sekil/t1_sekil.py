# -*- coding: utf-8 -*-
"""T1 raporunun TikZ sekilleri: acilis, egri, ornekler, uzun kosu.  python t1_sekil.py   (veri: t1_veri.py, t1_kare.py)"""
import json, os, statistics as st
BU=os.path.dirname(os.path.abspath(__file__)); KOK=os.path.join(BU,"..",".."); J=lambda p: json.load(open(os.path.join(KOK,p),encoding="utf-8")); o=J("sonuclar/pc/t1_sekil.json"); E3=J("deney_kural_bilen/dogrulama/ek3.json"); KA=J("deney_kural_bilen/dogrulama/kucuk_ag.json"); M=J("deney_kural_bilen/m_duzeni.json")
s=lambda x,k=1:("%.*f"%(k,x)).replace(".",","); KCK=r"\providecommand{\kck}{\fontsize{6.8}{7.8}\selectfont}"
def yaz(a,L): open(os.path.join(BU,a),"w",encoding="utf-8",newline="\n").write("\n".join(L)+"\n"); print(a)
TAG=r"cip/.style={anchor=north west,inner xsep=3pt,inner ysep=2pt,rounded corners=1pt,font=\kck\bfseries}"
def foto(x,y,w,h,f,trim="0 0 0 0"): return r"\node[inner sep=0,anchor=north west] at (%.3f,%.3f) {\includegraphics[width=%.3fcm,height=%.3fcm,trim=%s,clip]{sekil/%s}};"%(x,y,w,h,trim,f)
# ---- 1) acilis: ayni an, iki kural takimi; tek cumle
W,G=5.75,.33; A=o["avenue"]; L=[KCK+r"\begin{tikzpicture}[x=1cm,y=1cm,font=\footnotesize,"+TAG+"]"]
def panel(i,bas,alt): x=i*(W+G); return x,[r"\node[anchor=north west,inner sep=0,text width=%.2fcm] at (%.3f,0) {\textbf{%s}\\[-.5pt]{\kck\color{black!65}%s}};"%(W,x,bas,alt)]
def saat(x,y,deg,top,renk,yazi):
    return [r"\fill[black!8,rounded corners=1.5pt] (%.3f,%.3f) rectangle (%.3f,%.3f);"%(x,y-.24,x+W,y),r"\fill[%s,rounded corners=1.5pt] (%.3f,%.3f) rectangle (%.3f,%.3f);"%(renk,x,y-.24,x+max(W*deg/top,.08),y),r"\node[anchor=north west,inner sep=0] at (%.3f,%.3f) {%s};"%(x,y-.33,yazi)]
H=W*.5; yf=-.85; trim="40 130 200 40"  # 1280x720 -> 1040x550
for i,(b,a,tag,renk,d) in enumerate((("(a) Hazır kurallar","sınırlar elle ve her saha için aynı","dans ediyor: uyarı","rakip",A["hazir"]),("(b) Kalibre kurallar","aynı an; sınırlar olaysız kayıttan ayarlı","uyarı yok","urun",A["kalibre"]))):
    x,p=panel(i,b,a); L+=p+[foto(x,yf,W,W*550/1040,"ornek_a.jpg",trim),r"\node[cip,fill=%s,text=white] at (%.3f,%.3f) {%s};"%(renk,x+.08,yf-.08,tag)]
    if i==0: L.append(r"\draw[rakip,line width=1.6pt] (%.3f,%.3f) rectangle (%.3f,%.3f);"%(x,yf,x+W,yf-W*550/1040))
    L+=saat(x,yf-W*550/1040-.16,d,60,renk,r"Olay yokken saatte \textbf{%s dakika} uyarı"%s(d))
x,p=panel(2,"(c) Kuralı olmayan tür: tek cümle","9 milyar parametreli karar modeli, kartta ve internetsiz"); hf=W*550/1040; w2=(W-.1)/2; h2=w2*627/1120
L+=p+[r"\node[anchor=north west,draw=urun,fill=su!22,rounded corners=2pt,line width=.6pt,text width=%.3fcm,minimum height=%.3fcm,inner sep=4pt,align=left,font=\itshape\fontsize{8}{9.4}\selectfont] at (%.3f,%.3f) {``Yaya yolunda tekerlekli bir şey var; bu yol yalnızca yayalar içindir.''};"%(W-.29,hf-h2-.1,x,yf)]
for k,(f,t) in enumerate((("canli_3.jpg","motosiklet: uyarı"),("canli_4.jpg","araç: uyarı"))): L+=[foto(x+k*(w2+.1),yf-(hf-h2),w2,h2,f),r"\node[cip,fill=urun,text=white] at (%.3f,%.3f) {%s};"%(x+k*(w2+.1)+.05,yf-(hf-h2)-.05,t)]
a,b=M["K1"]["tekerlekli"]; L+=saat(x,yf-hf-.16,a,b,"urun",r"%d tekerlekli araç olayının \textbf{%d'i} yakalandı"%(b,a))+[r"\end{tikzpicture}%"]; yaz("t1_acilis.tex",L)
# ---- 2) egri
KOL=[("Ce","Bulutun yazdığı kurallar","su!80!black","line width=.9pt"),("Msde","Küçük ağ","black!45","line width=.8pt,densely dotted"),("T1","Kural + model (ilk düzen)","black!55","line width=.8pt,dashed"),("R0","Hazır kurallar","rakip","line width=1.1pt"),("T0","Kalibre kurallar (önerilen)","urun","line width=1.7pt")]
L=[KCK+r"\begin{tikzpicture}[x=1cm,y=1cm,font=\kck]"]; PW,PH,x0,x1=3.55,3.0,4,15
def eksen(ox,y0,y1,ty,bas):
    X=lambda v:ox+(v-x0)/(x1-x0)*PW; Yy=lambda v:(v-y0)/(y1-y0)*PH; Q=[r"\node[anchor=south west,inner sep=0,font=\kck\bfseries] at (%.3f,%.3f) {%s};"%(ox-.5,PH+.12,bas)]
    for v,t in ty: Q.append(r"\draw[black!12,line width=.35pt] (%.3f,%.3f) -- (%.3f,%.3f);\node[anchor=east,inner sep=2pt,text=black!65] at (%.3f,%.3f) {%s};"%(ox,Yy(v),ox+PW,Yy(v),ox,Yy(v),t))
    for v in (5,10,15): Q.append(r"\node[anchor=north,inner sep=2.5pt,text=black!65] at (%.3f,0) {%d};"%(X(v),v))
    Q.append(r"\draw[black!50,line width=.45pt] (%.3f,0) -- (%.3f,0);"%(ox,ox+PW)); return X,Yy,Q
for ox,y0,y1,ty,bas,ix in ((0,70,155,[(80,"80"),(100,"100"),(120,"120"),(140,"140"),(153,"153")],"Yakalanan olay (153)",1),(4.55,.55,.88,[(.6,"0,6"),(.7,"0,7"),(.8,"0,8")],"Olay $F_1$",2)):
    X,Yy,Q=eksen(ox,y0,y1,ty,bas); L+=Q
    if ix==2:
        h=E3["HEP"]["f1"]; L.append(r"\draw[black!75,line width=.6pt,dash pattern=on 5pt off 2.5pt] (%.3f,%.3f) -- (%.3f,%.3f);\node[anchor=north east,inner sep=1.5pt,align=right] at (%.3f,%.3f) {hiç susmayan\\[-1pt]sistem %s (60 dk/saat)};"%(ox,Yy(h),ox+PW,Yy(h),ox+PW,Yy(h)-.02,s(h,3)))
    for k,_,r,c in KOL:
        P=[(a,q) for a,*q in o["egri"][k] if 4<=a<=15.01]; L.append(r"\draw[%s,%s,line join=round] %s;"%(r,c," -- ".join("(%.3f,%.3f)"%(X(a),Yy(q[ix-1])) for a,q in P)))
    for b in ("5","10"):
        f=E3[b+" T0"]; v=f["yakalanan"] if ix==1 else f["f1"]; g=E3[b+" R0"]; w=g["yakalanan"] if ix==1 else g["f1"]
        for u,r in ((w,"rakip"),(v,"urun")): L.append(r"\fill[%s,draw=white,line width=.5pt] (%.3f,%.3f) circle[radius=2pt];"%(r,X(float(b)),Yy(u)))
        if b=="5": L.append(r"\node[anchor=south,inner sep=3pt,text=urun,font=\kck\bfseries] at (%.3f,%.3f) {%s};\node[anchor=west,inner sep=3.5pt,text=rakip!85!black,font=\kck\bfseries] at (%.3f,%.3f) {%s};"%(X(5)-.05,Yy(v),v if ix==1 else s(v,2),X(5),Yy(w)-.05,w if ix==1 else s(w,2)))
L.append(r"\node[anchor=north,inner sep=0] at (%.3f,-.42) {olaysız kayıtta yanlış uyarı (dk/saat)};"%(4.05))
yy=PH+1.1
for i,(k,t,r,c) in enumerate([KOL[4],KOL[3],KOL[2],KOL[0],KOL[1]]):
    xx,y=((0,4.3)[i%2]-.45,yy-.3*(i//2)); L.append(r"\draw[%s,%s] (%.3f,%.3f) -- (%.3f,%.3f);\node[anchor=west,inner sep=2.5pt] at (%.3f,%.3f) {%s};"%(r,c,xx,y,xx+.5,y,xx+.5,y,t))
yaz("t1_egri.tex",L+[r"\end{tikzpicture}%"])
# ---- 3) ornekler
L=[KCK+r"\begin{tikzpicture}[x=1cm,y=1cm,font=\footnotesize,"+TAG+"]"]; H=W*630/1120
for i,(v,f,b,a,tag,r) in enumerate((("i027",191,"(a) Yakalandı","ani kaçışma; hazır kurallar kaçırır","kavga: uyarı","urun"),("i055",505,"(b) Yakalandı, türü yanlış","taşınan eşya bisiklet sanılır","bisiklet: uyarı","su!60!black"),("i111",131,"(c) Kaçırıldı","yüzünü örten kişi; ölçümlerde iz bırakmaz","uyarı yok","rakip"))):
    x,p=panel(i,b,a); q=o["iitb"][v]; T=q["T"]; L+=p+[foto(x,yf,W,H,"iitb_%s.jpg"%v),r"\node[cip,fill=%s,text=white] at (%.3f,%.3f) {%s};"%(r,x+.08,yf-.08,tag)]
    y=yf-H-.14; bx,bw=x+1.12,W-1.12
    for ad,R,c in (("Olay",q["olay"],"black!70"),("Hazır",q["R0"],"rakip"),("Kalibre",q["T0"],"urun")):
        L.append(r"\node[anchor=west,inner sep=0,font=\kck] at (%.3f,%.3f) {%s};\fill[black!7] (%.3f,%.3f) rectangle (%.3f,%.3f);"%(x,y-.09,ad,bx,y-.18,bx+bw,y))
        for m,n in R: u,z=bx+bw*m/T,bx+bw*(n+1)/T; L.append(r"\fill[%s] (%.3f,%.3f) rectangle (%.3f,%.3f);"%(c,u,y-.18,max(z,u+.03),y))
        y-=.26
    u=bx+bw*f/T; L.append(r"\draw[black!80,line width=.5pt] (%.3f,%.3f) -- (%.3f,%.3f);\node[anchor=north east,inner sep=1.5pt,font=\kck,text=black!65] at (%.3f,%.3f) {%d s};\node[anchor=north west,inner sep=1.5pt,font=\kck,text=black!65] at (%.3f,%.3f) {0};"%(u,yf-H-.1,u,y+.05,bx+bw,y+.06,round(T/25),bx,y+.06))
yaz("t1_ornekler.tex",L+[r"\end{tikzpicture}%"])
# ---- 4) uzun kosu
K=J("deney_kural_bilen/kart/sonuc/t1_uzun/uzun60.karar.json")["karar"]; I=[l.split() for l in open(os.path.join(KOK,"deney_kural_bilen/kart/sonuc/t1_uzun/izleme.txt"))]; I=[(float(a[0]),int(a[3])/1000,int(a[1])) for a in I if len(a)==8]
son=max(t for t,_,g in I if g>10); I=[(t-(son-3718.6),c) for t,c,_ in I]; I=[(t/60,c) for t,c in I if 0<=t<=3718.6]; dk=62
B={}; C={}
for q in K: B.setdefault(int(q["f"]/1500),[]).append(q["kareden_karara_ms"]/1000)
for t,c in I: C.setdefault(int(t),[]).append(c)
print("uzun kosu: dakika",len(B),"en uzun karar %.3f"%max(map(max,B.values())),"isi %.1f-%.1f"%(min(map(min,C.values())),max(map(max,C.values()))))
L=[KCK+r"\begin{tikzpicture}[x=1cm,y=1cm,font=\kck]"]; PW=7.7; X=lambda t:t/dk*PW
def pan(y,h,lo,hi,tik,bas):
    Yy=lambda v:y+(v-lo)/(hi-lo)*h; L.append(r"\node[anchor=south west,inner sep=0,font=\kck\bfseries] at (-.62,%.3f) {%s};"%(y+h+.08,bas))
    for v,t in tik: L.append(r"\draw[black!12,line width=.35pt] (0,%.3f) -- (%.3f,%.3f);\node[anchor=east,inner sep=2pt,text=black!65] at (0,%.3f) {%s};"%(Yy(v),PW,Yy(v),Yy(v),t))
    return Yy
Yy=pan(1.95,1.15,0,2.2,[(0,"0"),(1,"1"),(2,"2")],"Kareden modelin kararına (s), her dakikada ortanca ve en uzun")
L.append(r"\draw[rakip,line width=.7pt,dash pattern=on 5pt off 2.5pt] (0,%.3f) -- (%.3f,%.3f);\node[anchor=north east,inner sep=1.5pt,text=rakip!85!black] at (%.3f,%.3f) {H4 sınırı: 2 s};"%(Yy(2),PW,Yy(2),PW,Yy(2)))
mm=sorted(B); up=" -- ".join("(%.3f,%.3f)"%(X(min(m+.5,61.9)),Yy(max(B[m]))) for m in mm); dn=" -- ".join("(%.3f,%.3f)"%(X(min(m+.5,61.9)),Yy(min(B[m]))) for m in reversed(mm)); L.append(r"\fill[su!55] %s -- %s -- cycle;\draw[urun,line width=1.1pt] %s;"%(up,dn," -- ".join("(%.3f,%.3f)"%(X(min(m+.5,61.9)),Yy(st.median(B[m]))) for m in mm)))
Yy=pan(0,1.15,40,80,[(40,"40"),(60,"60"),(80,"80")],"Sıcaklık (°C)"); cc=sorted(C); L.append(r"\draw[urun,line width=1.1pt] %s;"%" -- ".join("(%.3f,%.3f)"%(X(min(m+.5,61.9)),Yy(st.mean(C[m]))) for m in cc))
for t in (0,15,30,45,60): L.append(r"\node[anchor=north,inner sep=2.5pt,text=black!65] at (%.3f,0) {%d};"%(X(t),t))
L.append(r"\node[anchor=north,inner sep=0] at (%.3f,-.4) {geçen süre (dakika)};"%(PW/2)); yaz("t1_uzun.tex",L+[r"\end{tikzpicture}%"])
