export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONWARNINGS=ignore
D=$HOME/triage-with-decision-model/deney_kural_bilen/dogrulama/denetci
for i in 1 2 3 4; do timeout 500 ~/proje/ortam/venv/bin/python $D/d1.py 2>$D/hata.txt && break; tail -2 $D/hata.txt; done
python3 - <<'P'
import json,os
for p in ("~/proje/sonuclar/dumps/avenue_normal","~/proje/sonuclar/dumps/shanghaitech_normal","~/proje_iitb/sonuclar/dumps/iitb","~/proje_iitb/sonuclar/dumps/iitb_normal"):
    p=os.path.expanduser(p); m=[json.load(open(p+"/"+f)) for f in sorted(os.listdir(p)) if f.endswith("meta.json")]
    print(os.path.basename(p),len(m),{(x.get("pgie"),x.get("tracker"),x.get("analytics"),x.get("mux_w"),x.get("ok"),x.get("src_w"),x.get("kind")) for x in m}, sum(x["frames"] for x in m))
P
