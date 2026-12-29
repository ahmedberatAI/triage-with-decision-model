# -*- coding: utf-8 -*-
"""Scoring harness for weight-space programming (an LLM writes the MLP weights).

Commands
--------
  python3 wsp_harness.py describe  [--dataset shanghaitech] [--json out.json]
      feature names + meaning + train-split statistics per category (raw and z-scored)
  python3 wsp_harness.py template out.json [--dataset ...] [--init zeros|random]
      writes a correctly-shaped weights JSON (with the canonical normalizer) to start from
  python3 wsp_harness.py score w.json --split train|val [--report-json r.json]
      validates the weights, runs the forward pass on the cached split, prints metrics and
      feedback (10 worst false positives / negatives with z-scored feature summaries,
      confusion matrix). The test split is refused unless --split test --final is given.

Inputs come from run_offline.py --build-cache (cache dir: ~/proje/sonuclar/cache/<dataset>).
The network always consumes features z-scored with the cache's train normalizer
(normalizer.json), unless --use-weights-normalizer is given.
Deterministic; no training happens here.
"""
import os
import sys
from typing import Dict, List, Optional

import numpy as np

try:
    from . import common as C
    from . import evaluate as E
    from . import features as F
    from . import mlp_np as M
    from . import run_offline as RO
except ImportError:
    import common as C
    import evaluate as E
    import features as F
    import mlp_np as M
    import run_offline as RO

H_FIXED = 16


def _true_class(y_anom, y_cat):
    """0 = normal, k+1 = first labelled category, K+1 = anomalous without category."""
    K = y_cat.shape[1]
    t = np.zeros(len(y_anom), dtype=np.int64)
    has = y_cat.sum(1) > 0
    t[has] = np.argmax(y_cat[has], 1) + 1
    t[(y_anom > 0) & ~has] = K + 1
    return t


def _pick_spread(order, vids, fidx, fps, n, min_gap_s=1.0):
    """Take up to n indices from 'order' keeping >= min_gap_s between picks in the same video."""
    gap = int(round(min_gap_s * fps))
    picked = []
    for i in order:
        ok = True
        for j in picked:
            if vids[j] == vids[i] and abs(int(fidx[j]) - int(fidx[i])) < gap:
                ok = False
                break
        if ok:
            picked.append(int(i))
            if len(picked) >= n:
                break
    return picked


def _feat_summary(z, raw, names, k=8):
    o = np.argsort(-np.abs(z))[:k]
    return ", ".join("%s=%+.2f(%.3g)" % (names[i], z[i], raw[i]) for i in o)


def score(weights_path, split="val", dataset="shanghaitech", cache_dir=None, final=False,
          report_json=None, ema=None, top=10, use_weights_normalizer=False, allow_any_h=False,
          quiet=False):
    # type: (str, str, str, Optional[str], bool, Optional[str], Optional[float], int, bool, bool, bool) -> Dict
    if split == "test" and not final:
        raise SystemExit("refusing to score the test split without --final")
    cache_dir = cache_dir or RO.default_cache_dir(dataset)
    data = RO.load_split(cache_dir, split)
    cats = data["cat_names"]
    K1 = len(cats) + 1
    out = {"weights": weights_path, "split": split, "dataset": dataset}

    def say(*a):
        if not quiet:
            print(*a)

    d = C.load_json(weights_path)
    d, rep = M.validate_weights(d, D=F.D, K1=K1, H=None if allow_any_h else H_FIXED,
                                feature_names=F.FEATURE_NAMES)
    out["validation"] = rep
    say("== validation: ok=%s params=%s clamped=%d" % (rep["ok"], rep.get("n_params"), rep["clamped"]))
    for e in rep["errors"]:
        say("  ERROR:", e)
    for w in rep["warnings"]:
        say("  warn :", w)
    if not rep["ok"]:
        if report_json:
            C.save_json(report_json, out)
        return out
    norm = RO.load_normalizer(cache_dir)
    model = M.MLP.from_dict(d)
    if not use_weights_normalizer or model.normalizer is None:
        model.normalizer = norm
    Z = model.normalizer.transform(data["X"])
    P = model.forward(Z, normalized=True)
    if ema:
        P = C.ema_per_video(P, data["vid"], ema)
    alert = 1.0 - P[:, 0]
    ya, yc, vids, fidx, fps = data["y_anom"], data["y_cat"], data["vid"], data["fidx"], data["fps"]

    # ---- metrics
    m = E.frame_aucs(ya, yc, alert, P[:, 1:], vids, cats)
    bf = E.best_f1(ya, alert)
    tau = E.choose_tau(ya, alert, vids, fps, 0.8)
    ev = E.event_metrics(ya, alert, vids, tau, fps)
    Ytgt, msk = M.make_targets(ya, yc)
    nll = float(-(Ytgt[msk] * np.log(np.clip(P[msk], 1e-12, 1))).sum(1).mean()) if msk.any() else float("nan")
    met = {"auc_overall": m["auc_overall"], "auc_video_macro": m["auc_video_macro"],
           "auc_cat_macro": m["auc_cat_macro"], "auc_cat": m["auc_cat"],
           "f1_best": bf["f1"], "f1_best_tau": bf["tau"], "ece": E.ece(ya, alert),
           "brier": E.brier(ya, alert), "nll": nll, "event_at_recall0.8": ev}
    out["metrics"] = met
    say("== metrics (%s, %d frames, %d videos)" % (split, len(ya), len(C.video_slices(vids))))
    say("  AUC overall %.4f | video-macro %.4f | per-category macro %.4f" % (
        met["auc_overall"], met["auc_video_macro"], met["auc_cat_macro"]))
    say("  per-category AUC: " + ", ".join("%s=%.3f" % (c, v) for c, v in m["auc_cat"].items() if np.isfinite(v)))
    say("  best frame F1 %.4f @tau=%.3f | ECE %.4f | Brier %.4f | NLL %.4f" % (
        bf["f1"], bf["tau"], met["ece"], met["brier"], nll))
    say("  events @recall0.8 (tau chosen on this split): recall %.3f prec %.3f F1 %.3f FA/h %.1f" % (
        ev["event_recall"], ev["event_precision"], ev["event_f1"], ev["fa_per_hour"]))

    # ---- feedback
    tcls = _true_class(ya, yc)
    cls_names = ["normal"] + list(cats) + ["anom_uncat"]
    pred = np.argmax(P, 1)
    fpi = np.nonzero(ya == 0)[0]
    fp = _pick_spread(fpi[np.argsort(-alert[fpi], kind="mergesort")], vids, fidx, fps, top)
    fni = np.nonzero(ya > 0)[0]
    fn = _pick_spread(fni[np.argsort(alert[fni], kind="mergesort")], vids, fidx, fps, top)
    fb = {"false_positives": [], "false_negatives": []}
    for key, idxs, title in (("false_positives", fp, "worst FALSE POSITIVES (normal frames, highest alert)"),
                             ("false_negatives", fn, "worst FALSE NEGATIVES (anomalous frames, lowest alert)")):
        say("== %s" % title)
        for i in idxs:
            e = {"vid": str(vids[i]), "frame": int(fidx[i]), "alert": float(alert[i]),
                 "true": cls_names[tcls[i]], "pred": cls_names[pred[i]], "p_pred": float(P[i, pred[i]]),
                 "z": {F.FEATURE_NAMES[j]: round(float(Z[i, j]), 3) for j in range(F.D)}}
            fb[key].append(e)
            say("  %s f%-5d alert=%.3f true=%-13s pred=%s(%.2f) | %s" % (
                e["vid"], e["frame"], e["alert"], e["true"], e["pred"], e["p_pred"],
                _feat_summary(Z[i], data["X"][i], F.FEATURE_NAMES)))
    out["feedback"] = fb
    # confusion matrix: rows = true (normal, cats, anom_uncat), cols = predicted argmax (normal, cats)
    cm = np.zeros((K1 + 1, K1), dtype=np.int64)
    np.add.at(cm, (tcls, pred), 1)
    out["confusion"] = {"rows_true": cls_names, "cols_pred": cls_names[:K1], "matrix": cm.tolist()}
    say("== confusion matrix (rows true, cols predicted argmax)")
    ab = [n[:6] for n in cls_names[:K1]]
    say("  %-12s " % "" + " ".join("%6s" % a for a in ab))
    for r in range(K1 + 1):
        if cm[r].sum() == 0:
            continue
        say("  %-12s " % cls_names[r][:12] + " ".join("%6d" % v for v in cm[r]))
    if report_json:
        C.save_json(report_json, out)
        say("wrote", report_json)
    return out


def describe(dataset="shanghaitech", cache_dir=None, json_out=None, quiet=False):
    cache_dir = cache_dir or RO.default_cache_dir(dataset)
    tr = RO.load_split(cache_dir, "train")
    norm = RO.load_normalizer(cache_dir)
    X, ya, yc = tr["X"].astype(np.float64), tr["y_anom"], tr["y_cat"]
    Z = norm.transform(X).astype(np.float64)
    groups = [("normal", ya == 0)]
    for k, c in enumerate(tr["cat_names"]):
        msk = yc[:, k] > 0
        if msk.any():
            groups.append((c, msk))
    unc = (ya > 0) & (yc.sum(1) == 0)
    if unc.any():
        groups.append(("anom_uncat", unc))
    info = {"dataset": dataset, "input": "z = clip((x - mean) / std, -8, 8) with train mean/std",
            "arch": "z[D=%d] -> tanh(z W1 + b1)[H=%d] -> softmax((h W2 + b2) / T)[K1=%d]" % (
                F.D, H_FIXED, len(tr["cat_names"]) + 1),
            "class_order": ["normal"] + list(tr["cat_names"]),
            "alert": "1 - p(normal)", "group_sizes": {g: int(m.sum()) for g, m in groups},
            "features": []}
    p = print if not quiet else (lambda *a: None)
    p("# %s | %s" % (dataset, info["arch"]))
    p("# input: %s" % info["input"])
    p("# classes (W2 columns): %s" % ", ".join(info["class_order"]))
    p("# train frames per group: %s" % ", ".join("%s=%d" % kv for kv in info["group_sizes"].items()))
    for j, name in enumerate(F.FEATURE_NAMES):
        fe = {"index": j, "name": name, "meaning": F.FEATURE_DESC[name],
              "train_mean": float(norm.mean[j]), "train_std": float(norm.std[j]), "groups": {}}
        p("\n[%2d] %s : %s   (train mean %.4g, std %.4g)" % (j, name, F.FEATURE_DESC[name],
                                                             norm.mean[j], norm.std[j]))
        for g, msk in groups:
            x, z = X[msk, j], Z[msk, j]
            st = {"n": int(msk.sum()), "mean": float(x.mean()), "std": float(x.std()),
                  "p10": float(np.percentile(x, 10)), "p50": float(np.percentile(x, 50)),
                  "p90": float(np.percentile(x, 90)), "z_mean": float(z.mean()),
                  "z_p50": float(np.percentile(z, 50)), "z_p90": float(np.percentile(z, 90))}
            fe["groups"][g] = st
            p("   %-13s mean %8.3g sd %8.3g p10 %8.3g p50 %8.3g p90 %8.3g | z_mean %+6.2f z_p50 %+6.2f z_p90 %+6.2f"
              % (g, st["mean"], st["std"], st["p10"], st["p50"], st["p90"], st["z_mean"], st["z_p50"], st["z_p90"]))
        info["features"].append(fe)
    if json_out:
        C.save_json(json_out, info)
        p("wrote", json_out)
    return info


def template(out_path, dataset="shanghaitech", cache_dir=None, init="zeros", seed=0):
    cache_dir = cache_dir or RO.default_cache_dir(dataset)
    cats = RO.load_split(cache_dir, "train")["cat_names"]
    m = M.MLP(F.D, H_FIXED, len(cats) + 1, seed=seed, feature_names=F.FEATURE_NAMES,
              class_names=["normal"] + list(cats), normalizer=RO.load_normalizer(cache_dir))
    if init == "zeros":
        m.W1[:] = 0
        m.W2[:] = 0
    m.meta = {"arm": "W", "template": init}
    m.save(out_path)
    print("wrote", out_path, "params", m.n_params())


def _main(argv):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("score")
    s.add_argument("weights")
    s.add_argument("--split", default="val", choices=["train", "val", "test"])
    s.add_argument("--final", action="store_true", help="required to touch the test split")
    s.add_argument("--report-json")
    s.add_argument("--ema", type=float)
    s.add_argument("--top", type=int, default=10)
    s.add_argument("--use-weights-normalizer", action="store_true")
    s.add_argument("--allow-any-h", action="store_true")
    d = sub.add_parser("describe")
    d.add_argument("--json")
    t = sub.add_parser("template")
    t.add_argument("out")
    t.add_argument("--init", default="zeros", choices=["zeros", "random"])
    for p in (s, d, t):
        p.add_argument("--dataset", default="shanghaitech")
        p.add_argument("--cache-dir")
    a = ap.parse_args(argv)
    if a.cmd == "score":
        r = score(a.weights, a.split, a.dataset, a.cache_dir, a.final, a.report_json, a.ema, a.top,
                  a.use_weights_normalizer, a.allow_any_h)
        return 0 if r.get("validation", {}).get("ok") else 2
    if a.cmd == "describe":
        describe(a.dataset, a.cache_dir, a.json)
        return 0
    if a.cmd == "template":
        template(a.out, a.dataset, a.cache_dir, a.init)
        return 0
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
