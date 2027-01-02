# ek: d2.py icinden calisir
print("--- T0 tur basina esdeger kural esigi (T0 uyarisi = en az bir turde kural puani >= bu deger)")
T = TUR["iitb"]; izg = np.unique(np.concatenate([np.linspace(0, 1, 100001)])); te = {}
for t in T:
    if t not in QK: print("  ", t, "tablo yok"); continue
    m = -np.log(QK[t](izg)) >= 3.007; te[t] = izg[np.flatnonzero(m)[0]] if m.any() else np.inf; print("  ", t, "%.4f" % te[t])
print("   esdegerlik: farkli kare", sum(int(((np.any([kural["iitb"][v][:, j] >= te[t] for j, t in enumerate(T) if t in te], 0)) != U["T0"][v]).sum()) for v in V))
for a in ("R0", "T0"):
    for k in ("iitb", "iitb_normal"):
        S = np.concatenate(list(kural[k].values())); e = [.5 if a == "R0" else te.get(t, np.inf) for t in T]; print("  ", a, k, "tur basina uyarili dk/saat", {t: round(60 * float((S[:, j] >= e[j]).mean()), 1) for j, t in enumerate(T)})
def auc(y, s): u, i, c = np.unique(s, return_inverse=True, return_counts=True); r = np.cumsum(c) - (c - 1) / 2; p = y.sum(); return 100 * (r[i][y].sum() - p * (p + 1) / 2) / (p * (len(y) - p))
def yum(x, sg=12.5): k = np.arange(-38, 39); g = np.exp(-.5 * (k / sg) ** 2); return np.convolve(np.pad(x, 38, mode="edge"), g / g.sum(), "valid")
yy = np.concatenate([Y[v] > 0 for v in V])
for a in P: print("AUC", a, "ham %.1f" % auc(yy, np.concatenate([P[a]["iitb"][v][:len(Y[v])] for v in V])), "yumusak %.1f" % auc(yy, np.concatenate([yum(P[a]["iitb"][v])[:len(Y[v])] for v in V])), "| rapor %.1f" % RAP["kol"][a]["auc"])
print("R0, T0'in turde yanlis uyari payi; iki kol da ayni uyari veriyor mu: %.3f" % np.mean(np.concatenate([U["R0"][v] == U["T0"][v] for v in V])))
print("R0 uyarisi T0'da da var:", "%.4f" % (sum((U["R0"][v] & U["T0"][v]).sum() for v in V) / sum(U["R0"][v].sum() for v in V)))
# ayristirma: kendi esigindeki kol - R0 = (R0'in ayni yanlis uyaridaki hali - R0) + kalan
for a in ("T0", "T1"):
    r = 60 * np.mean(NS[a] >= E0[a]); e, rr = esik("R0", r + 1e-9); x = say({v: R0["iitb"][v] >= e for v in V}); xb = olc(x[IX].sum(1))[0]; top = olc(B[a].sum(0))[0] - olc(B["R0"].sum(0))[0]; gev = olc(x.sum(0))[0] - olc(B["R0"].sum(0))[0]
    print("ayristirma %s: olaysiz %.2f, R0 esigi %.3f (%.2f), R0 F1 %.4f | toplam kazanc %+.4f = gevseklik %+.4f [%+.3f; %+.3f] + kalan %+.4f [%+.3f; %+.3f]" % (a, r, e, rr, olc(x.sum(0))[0], top, gev, *np.percentile(xb - BT["R0"], [2.5, 97.5]), top - gev, *np.percentile(BT[a] - xb, [2.5, 97.5])))
