# -*- coding: utf-8 -*-
"""End-to-end offline replay on ds_dump JSONL files.

Steps (see README_kod.md):
  1) --build-cache : JSONL + labels -> features; fixed video-level split (splits_<ds>.json,
                     stratified by category presence, seed 0, 50/20/30) -> per-split .npz
                     + normalizer.json (fit on train)
  2) --tune-rules  : tune arm R on train+val -> rules_best_<ds>.json
  3) --train-mlp   : train arm G (Adam, early stop on val, temperature on val) -> mlp_G_<ds>.json
  4) --arm rules|mlp --split val|test : metrics (tau chosen on val at recall target) ->
                     ~/proje/sonuclar/<ds>/<arm>_<tag>_<split>.json / .md

Examples:
  python3 run_offline.py --dataset shanghaitech --build-cache --dumps ~/proje/sonuclar/dumps/shanghaitech
  python3 run_offline.py --dataset shanghaitech --tune-rules
  python3 run_offline.py --dataset shanghaitech --arm rules --params ~/proje/sonuclar/shanghaitech/rules_best.json --split test
  python3 run_offline.py --dataset shanghaitech --train-mlp --seed 0
  python3 run_offline.py --dataset shanghaitech --arm mlp --weights ~/proje/sonuclar/shanghaitech/mlp_G_s0.json --split test
"""
import glob
import os
import sys
import time
from typing import Callable, Dict, List, Optional

import numpy as np

try:
    from . import common as C
    from . import evaluate as E
    from . import features as F
    from . import mlp_np as M
    from . import rules as R
except ImportError:
    import common as C
    import evaluate as E
    import features as F
    import mlp_np as M
    import rules as R

SPLITS = ("train", "val", "test")
FRACS = (0.5, 0.2, 0.3)


def default_cache_dir(dataset):
    return os.path.join(C.SONUC, "cache", dataset)


def default_out_dir(dataset):
    return os.path.join(C.SONUC, dataset)


def default_splits_path(dataset):
    return os.path.join(C.KOD, "splits_%s.json" % dataset)


# ---------------------------------------------------------------------------
# Splits
# ---------------------------------------------------------------------------
def make_splits(cat_counts, cat_names, fracs=FRACS, seed=0):
    # type: (Dict[str, np.ndarray], List[str], tuple, int) -> Dict
    """Video-level split stratified by category presence.
    Signature of a video = its rarest present category (by #videos), or 'normal'.
    Within each signature group (shuffled with seed), videos are dealt to the split with
    the largest deficit w.r.t. the target fractions (ties -> larger global deficit)."""
    vids = sorted(cat_counts)
    pres = {v: np.asarray(cat_counts[v]) > 0 for v in vids}
    n_vid_per_cat = np.sum([pres[v] for v in vids], axis=0) if vids else np.zeros(len(cat_names))
    sig = {}
    for v in vids:
        p = np.nonzero(pres[v])[0]
        if p.size == 0:
            sig[v] = "normal"
        else:
            k = p[np.argmin(n_vid_per_cat[p])]
            sig[v] = cat_names[int(k)]
    rng = np.random.RandomState(seed)
    groups = {}
    for v in vids:
        groups.setdefault(sig[v], []).append(v)
    out = {s: [] for s in SPLITS}
    tot_cnt = np.zeros(3)
    for g in sorted(groups):
        mem = list(groups[g])
        rng.shuffle(mem)
        gcnt = np.zeros(3)
        for i, v in enumerate(mem):
            gdef = np.asarray(fracs) * (i + 1) - gcnt
            tdef = np.asarray(fracs) * (tot_cnt.sum() + 1) - tot_cnt
            j = int(np.lexsort((-tdef, -gdef))[0])  # max gdef, tie -> max tdef
            out[SPLITS[j]].append(v)
            gcnt[j] += 1
            tot_cnt[j] += 1
    for s in SPLITS:
        out[s] = sorted(out[s])
    out["seed"] = seed
    out["fracs"] = list(fracs)
    out["signature"] = sig
    return out


# ---------------------------------------------------------------------------
# Cache building
# ---------------------------------------------------------------------------
def _features_for_video(args):
    jsonl, T, fps = args
    frames = F.load_jsonl(jsonl)
    frames = F.frames_dense(frames, T, fps)
    return F.compute_features(frames, fps=fps)


def build_cache(dataset, dumps_dir, cache_dir=None, splits_path=None, label_fn=None,
                fps=None, jobs=1, seed=0):
    # type: (str, str, Optional[str], Optional[str], Optional[Callable], Optional[float], int, int) -> Dict
    """label_fn(vid) -> {'anom','cats','cat_names'} (defaults to labels.load_labels)."""
    cfg = C.get_dataset_cfg(dataset)
    fps = float(fps or cfg["fps"])
    cache_dir = C.ensure_dir(cache_dir or default_cache_dir(dataset))
    splits_path = splits_path or default_splits_path(dataset)
    if label_fn is None:
        try:
            from . import labels as Lb
        except ImportError:
            import labels as Lb

        def label_fn(v):
            return Lb.load_labels(dataset, v)

    files = sorted(glob.glob(os.path.join(os.path.expanduser(dumps_dir), "*.jsonl")))
    if not files:
        raise IOError("no .jsonl in %s" % dumps_dir)
    info = {}
    for p in files:
        vid = os.path.splitext(os.path.basename(p))[0]
        try:
            L = label_fn(vid)
        except Exception as e:  # noqa
            sys.stderr.write("[build] skip %s: no labels (%s)\n" % (vid, e))
            continue
        info[vid] = (p, L)
    if not info:
        raise RuntimeError("no video has labels")
    cat_names = list(next(iter(info.values()))[1]["cat_names"])
    vids = sorted(info)
    t0 = time.time()
    tasks = [(info[v][0], int(info[v][1]["anom"].size), fps) for v in vids]
    if jobs and jobs > 1:
        import multiprocessing as mp
        with mp.Pool(jobs) as pool:
            feats = pool.map(_features_for_video, tasks)
    else:
        feats = [_features_for_video(t) for t in tasks]
    Xs = dict(zip(vids, feats))
    print("[build] features for %d videos in %.1fs" % (len(vids), time.time() - t0))

    if os.path.isfile(splits_path):
        sp = C.load_json(splits_path)
        print("[build] using existing split file", splits_path)
        missing = [v for v in vids if not any(v in sp.get(s, []) for s in SPLITS)]
        if missing:
            sys.stderr.write("[build] WARNING %d videos not in split file (ignored): %s\n"
                             % (len(missing), missing[:10]))
    else:
        sp = make_splits({v: info[v][1]["cats"].sum(0) for v in vids}, cat_names, seed=seed)
        C.save_json(splits_path, sp)
        print("[build] wrote new split file", splits_path)

    summary = {"dataset": dataset, "fps": fps, "feature_names": F.FEATURE_NAMES,
               "cat_names": cat_names, "splits": {}}
    for s in SPLITS:
        sv = [v for v in sp[s] if v in Xs]
        if not sv:
            sys.stderr.write("[build] WARNING split %s is empty\n" % s)
            continue
        X = np.concatenate([Xs[v] for v in sv], 0).astype(np.float32)
        ya = np.concatenate([info[v][1]["anom"] for v in sv]).astype(np.int8)
        yc = np.concatenate([info[v][1]["cats"] for v in sv], 0).astype(np.int8)
        vv = np.concatenate([np.array([v] * len(Xs[v])) for v in sv])
        fi = np.concatenate([np.arange(len(Xs[v]), dtype=np.int32) for v in sv])
        np.savez_compressed(os.path.join(cache_dir, s + ".npz"), X=X, y_anom=ya, y_cat=yc,
                            vid=vv, fidx=fi, feature_names=np.array(F.FEATURE_NAMES),
                            cat_names=np.array(cat_names), fps=np.array(fps))
        summary["splits"][s] = {"videos": len(sv), "frames": int(len(X)), "anom": int(ya.sum()),
                                "cat_frames": dict(zip(cat_names, yc.sum(0).tolist()))}
        if s == "train":
            F.Normalizer().fit(X).save(os.path.join(cache_dir, "normalizer.json"))
    C.save_json(os.path.join(cache_dir, "cache_meta.json"), summary)
    for s, d in summary["splits"].items():
        print("[build] %-5s videos=%3d frames=%7d anom=%6d" % (s, d["videos"], d["frames"], d["anom"]))
    return summary


def load_split(cache_dir, split):
    # type: (str, str) -> Dict
    p = os.path.join(cache_dir, split + ".npz")
    if not os.path.isfile(p):
        raise IOError("missing cache %s (run --build-cache)" % p)
    z = np.load(p, allow_pickle=False)
    d = {k: z[k] for k in z.files}
    d["feature_names"] = [str(s) for s in d["feature_names"]]
    d["cat_names"] = [str(s) for s in d["cat_names"]]
    d["fps"] = float(d["fps"])
    d["vid"] = d["vid"].astype(str)
    if d["feature_names"] != list(F.FEATURE_NAMES):
        raise RuntimeError("cache feature order differs from features.FEATURE_NAMES - rebuild cache")
    return d


def concat_splits(ds):
    # type: (List[Dict]) -> Dict
    out = dict(ds[0])
    for k in ("X", "y_anom", "y_cat", "vid", "fidx"):
        out[k] = np.concatenate([d[k] for d in ds], 0)
    return out


def load_normalizer(cache_dir):
    return F.Normalizer.load(os.path.join(cache_dir, "normalizer.json"))


# ---------------------------------------------------------------------------
# Arm scoring
# ---------------------------------------------------------------------------
def score_rules(data, params, ema=None):
    S = R.rule_scores(data["X"], data["feature_names"], params, data["cat_names"], data["vid"])
    if ema:
        S = C.ema_per_video(S, data["vid"], ema)
    alert = S.max(1) if S.shape[1] else np.zeros(len(S))
    return {"alert": alert, "cat_scores": S, "prob": None}


def score_mlp(data, model, ema=None):
    P = model.forward(data["X"])
    if ema:
        P = C.ema_per_video(P, data["vid"], ema)
    alert = 1.0 - P[:, 0]
    return {"alert": alert, "cat_scores": P[:, 1:], "prob": alert, "probs": P}


def load_model(weights_path, cache_dir):
    norm = load_normalizer(cache_dir) if os.path.isfile(os.path.join(cache_dir, "normalizer.json")) else None
    d = C.load_json(weights_path)
    d, rep = M.validate_weights(d, D=F.D, feature_names=F.FEATURE_NAMES)
    if not rep["ok"]:
        raise ValueError("invalid weights %s: %s" % (weights_path, rep["errors"]))
    return M.MLP.from_dict(d, normalizer=norm)


def eval_arm(dataset, arm, split, cache_dir=None, out_dir=None, params_path=None,
             weights_path=None, ema=None, recall_target=0.8, n_boot=1000, tau=None, tol_s=0.5,
             tag=None, seed=0, write=True):
    cache_dir = cache_dir or default_cache_dir(dataset)
    out_dir = out_dir or default_out_dir(dataset)
    if arm == "rules":
        params = C.load_json(params_path) if params_path else R.default_params(
            load_split(cache_dir, "val")["cat_names"])
        scorer = lambda d: score_rules(d, params, ema)  # noqa: E731
        tag = tag or (os.path.splitext(os.path.basename(params_path))[0] if params_path else "default")
    elif arm == "mlp":
        if not weights_path:
            raise ValueError("--weights required for arm mlp")
        model = load_model(weights_path, cache_dir)
        scorer = lambda d: score_mlp(d, model, ema)  # noqa: E731
        tag = tag or os.path.splitext(os.path.basename(weights_path))[0]
    else:
        raise ValueError(arm)
    val = load_split(cache_dir, "val")
    if tau is None:
        sv = scorer(val)
        tau = E.choose_tau(val["y_anom"], sv["alert"], val["vid"], val["fps"], recall_target, tol_s)
        tau_src = "val@recall%.2f" % recall_target
    else:
        tau_src = "given"
    data = val if split == "val" else load_split(cache_dir, split)
    sc = scorer(data)
    res = E.evaluate(sc["alert"], sc["cat_scores"], data["y_anom"], data["y_cat"], data["vid"],
                     data["fps"], data["cat_names"], tau=tau, recall_target=recall_target,
                     tol_s=tol_s, n_boot=n_boot, seed=seed, prob=sc["prob"])
    res["tau_source"] = tau_src
    res.update({"dataset": dataset, "arm": arm, "split": split, "tag": tag, "ema": ema,
                "params": params_path, "weights": weights_path})
    if write:
        C.ensure_dir(out_dir)
        base = os.path.join(out_dir, "%s_%s_%s" % (arm, tag, split))
        C.save_json(base + ".json", res)
        with open(base + ".md", "w", encoding="utf-8") as f:
            f.write(E.to_markdown(res, "%s | %s | %s | %s" % (dataset, arm, tag, split)))
        print("[eval] wrote", base + ".json")
    print(E.to_markdown(res, "%s | %s | %s | %s" % (dataset, arm, tag, split)))
    return res


# ---------------------------------------------------------------------------
# Tuning / training drivers
# ---------------------------------------------------------------------------
def tune_rules(dataset, cache_dir=None, out_path=None, objective="f1"):
    cache_dir = cache_dir or default_cache_dir(dataset)
    d = concat_splits([load_split(cache_dir, "train"), load_split(cache_dir, "val")])
    t0 = time.time()
    p = R.tune(d["X"], d["y_anom"], d["y_cat"], d["vid"], d["feature_names"], d["cat_names"],
               objective=objective)
    p["tuning"]["seconds"] = round(time.time() - t0, 1)
    out_path = out_path or os.path.join(default_out_dir(dataset), "rules_best.json")
    C.save_json(out_path, p)
    print("[tune] wrote", out_path)
    return p


def train_mlp(dataset, cache_dir=None, out_path=None, seed=0, hidden=16, lr=3e-3, epochs=300,
              patience=25, wd=1e-4, verbose=True):
    cache_dir = cache_dir or default_cache_dir(dataset)
    tr, va = load_split(cache_dir, "train"), load_split(cache_dir, "val")
    norm = load_normalizer(cache_dir)
    Ytr, mtr = M.make_targets(tr["y_anom"], tr["y_cat"])
    Yva, mva = M.make_targets(va["y_anom"], va["y_cat"])
    Xtr, Xva = norm.transform(tr["X"]), norm.transform(va["X"])
    m = M.train(Xtr, Ytr, mtr, Xva, Yva, mva, H=hidden, seed=seed, lr=lr, epochs=epochs,
                patience=patience, wd=wd, feature_names=F.FEATURE_NAMES,
                class_names=["normal"] + list(tr["cat_names"]), normalizer=norm, verbose=verbose)
    T = M.fit_temperature(m, Xva, Yva, mva)
    m.meta["arm"] = "G"
    m.meta["dataset"] = dataset
    out_path = out_path or os.path.join(default_out_dir(dataset), "mlp_G_s%d.json" % seed)
    m.save(out_path)
    print("[train] T=%.3f params=%d wrote %s" % (T, m.n_params(), out_path))
    return m, out_path


def _main(argv):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", default="shanghaitech")
    ap.add_argument("--cache-dir")
    ap.add_argument("--out-dir")
    ap.add_argument("--splits", help="split file (default kod/splits_<dataset>.json)")
    ap.add_argument("--build-cache", action="store_true")
    ap.add_argument("--dumps", help="directory with <vid>.jsonl dumps")
    ap.add_argument("--fps", type=float, help="override dataset fps")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--tune-rules", action="store_true")
    ap.add_argument("--objective", default="f1", choices=["f1", "auc"])
    ap.add_argument("--train-mlp", action="store_true")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--hidden", type=int, default=16)
    ap.add_argument("--lr", type=float, default=3e-3)
    ap.add_argument("--epochs", type=int, default=300)
    ap.add_argument("--out", help="output path for --tune-rules / --train-mlp")
    ap.add_argument("--arm", choices=["rules", "mlp"])
    ap.add_argument("--params", help="rules params JSON (arm rules; default = untuned defaults)")
    ap.add_argument("--weights", help="MLP weights JSON (arm mlp: G, W or WG)")
    ap.add_argument("--split", default="val", choices=list(SPLITS))
    ap.add_argument("--ema", type=float, default=None, help="EMA alpha for score smoothing (e.g. 0.3)")
    ap.add_argument("--recall-target", type=float, default=0.8)
    ap.add_argument("--tau", type=float, default=None, help="fixed threshold (else chosen on val)")
    ap.add_argument("--n-boot", type=int, default=1000)
    ap.add_argument("--tag")
    a = ap.parse_args(argv)
    did = False
    if a.build_cache:
        if not a.dumps:
            ap.error("--dumps required with --build-cache")
        build_cache(a.dataset, a.dumps, a.cache_dir, a.splits, fps=a.fps, jobs=a.jobs, seed=0)
        did = True
    if a.tune_rules:
        tune_rules(a.dataset, a.cache_dir, a.out, a.objective)
        did = True
    if a.train_mlp:
        train_mlp(a.dataset, a.cache_dir, a.out, a.seed, a.hidden, a.lr, a.epochs)
        did = True
    if a.arm:
        eval_arm(a.dataset, a.arm, a.split, a.cache_dir, a.out_dir, a.params, a.weights, a.ema,
                 a.recall_target, a.n_boot, a.tau, tag=a.tag)
        did = True
    if not did:
        ap.print_help()


if __name__ == "__main__":
    _main(sys.argv[1:])
