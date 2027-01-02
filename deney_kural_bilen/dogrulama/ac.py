"""Videolari karisik numarayla cikarir; etiketleri (.npy) ve ad eslemesini ACMADAN kapali klasore koyar. Adlar yazilmaz."""
import json, multiprocessing as mp, os, random, shutil, sys, zipfile
Z, CIK, KAP, PAR, EK = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].encode(), sys.argv[5]
def bir(a):
    ad, yol = a
    if not os.path.exists(yol):
        with zipfile.ZipFile(Z) as z, z.open(ad, pwd=PAR) as f, open(yol + ".p", "wb") as g: shutil.copyfileobj(f, g, 1 << 20)
        os.replace(yol + ".p", yol)
    return os.path.getsize(yol)
if __name__ == "__main__":
    os.makedirs(CIK, exist_ok=True); os.makedirs(KAP, mode=0o700, exist_ok=True)
    with zipfile.ZipFile(Z) as z: N = sorted(i.filename for i in z.infolist() if not i.is_dir())
    V = [n for n in N if n.lower().endswith(".avi")]; L = [n for n in N if n.lower().endswith(".npy")]; random.Random(20270102).shuffle(V)
    E = {"%s%03d" % (EK, i + 1): n for i, n in enumerate(V)}; json.dump({"video": E, "etiket": {"e%03d" % i: n for i, n in enumerate(L)}}, open(os.path.join(KAP, "esleme.json"), "w"))
    from concurrent.futures import ProcessPoolExecutor  # surec cokerse hata verir, takilmaz; biten dosyalar atlanir
    IS = [(n, os.path.join(CIK, k + ".avi")) for k, n in E.items()] + [(n, os.path.join(KAP, "e%03d.npy" % i)) for i, n in enumerate(L)]
    for dene in range(40):
        try:
            with ProcessPoolExecutor(10, mp_context=mp.get_context("spawn")) as p: b = list(p.map(bir, IS))
            break
        except Exception as e: print("tekrar", type(e).__name__, flush=True)
    print("cikan video", len(V), "etiket (kapali)", len(L), "GB %.2f" % (sum(b) / 1e9))
