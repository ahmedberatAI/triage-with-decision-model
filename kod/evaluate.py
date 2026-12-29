# -*- coding: utf-8 -*-
"""Metrics: frame-level AUC (overall + per category, C-ShT style), event-level
recall/precision/F1 and false alarms per hour at a recall-matched threshold,
calibration (ECE, Brier) and video-level bootstrap CIs.

Conventions
-----------
* All arrays are per-frame and concatenated over videos; ``vids`` gives the video id
  of each frame (videos must be contiguous blocks).
* Overall AUC: micro (all frames pooled), plus video-macro (mean over videos having
  both classes).
* Per-category AUC: positives = frames of that category, negatives = normal frames
  (anom == 0); frames of other anomaly categories are excluded. Pooled over videos.
  'cat_macro' = mean over categories that have positives.
* Events: maximal runs of anomalous frames in a video. Alerts: maximal runs of
  score >= tau. An event is hit if any alert overlaps [start - tol, end]; an alert is a
  true alert if it overlaps any [start - tol, end], otherwise it is a false alarm.
  FA/h = false alarms / total evaluated duration in hours.
* tau is chosen on val so that event recall ~= target (largest tau with recall >=
  target), then applied unchanged to test.
"""
import sys
from typing import Dict, List, Optional

import numpy as np

try:
    from . import common as C
except ImportError:
    import common as C


# ---------------------------------------------------------------------------
# AUC (Mann-Whitney with average ranks for ties); no sklearn needed
# ---------------------------------------------------------------------------
def _avg_ranks_fast(x):
    """Vectorised average ranks (equivalent to scipy.stats.rankdata 'average')."""
    x = np.asarray(x, dtype=np.float64)
    order = np.argsort(x, kind="mergesort")
    xs = x[order]
    n = xs.size
    if n == 0:
        return np.zeros(0)
    newgrp = np.concatenate([[True], xs[1:] != xs[:-1]])
    gid = np.cumsum(newgrp) - 1
    starts = np.nonzero(newgrp)[0]
    ends = np.concatenate([starts[1:], [n]])
    avg = (starts + ends - 1) / 2.0 + 1.0
    r = np.empty(n, dtype=np.float64)
    r[order] = avg[gid]
    return r


def auc(y, s):
    # type: (np.ndarray, np.ndarray) -> float
    y = np.asarray(y).astype(bool).ravel()
    s = np.asarray(s, dtype=np.float64).ravel()
    n1 = int(y.sum())
    n0 = y.size - n1
    if n1 == 0 or n0 == 0:
        return float("nan")
    r = _avg_ranks_fast(s)
    return float((r[y].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def best_f1(y, s):
    # type: (np.ndarray, np.ndarray) -> Dict
    """Max frame-level F1 over thresholds; returns {'f1','tau','precision','recall'}."""
    y = np.asarray(y).astype(bool).ravel()
    s = np.asarray(s, dtype=np.float64).ravel()
    P = int(y.sum())
    if P == 0 or y.size == 0:
        return {"f1": float("nan"), "tau": float("nan"), "precision": float("nan"),
                "recall": float("nan")}
    o = np.argsort(-s, kind="mergesort")
    ss, yy = s[o], y[o]
    tp = np.cumsum(yy)
    fp = np.cumsum(~yy)
    last = np.concatenate([ss[1:] != ss[:-1], [True]])  # end of tie group
    tp, fp, th = tp[last], fp[last], ss[last]
    prec = tp / np.maximum(tp + fp, 1)
    rec = tp / P
    f1 = np.where(tp > 0, 2 * prec * rec / np.maximum(prec + rec, 1e-12), 0.0)
    i = int(np.argmax(f1))
    return {"f1": float(f1[i]), "tau": float(th[i]), "precision": float(prec[i]),
            "recall": float(rec[i])}


# ---------------------------------------------------------------------------
# Calibration
# ---------------------------------------------------------------------------
def ece(y, p, n_bins=15):
    # type: (np.ndarray, np.ndarray, int) -> float
    y = np.asarray(y, dtype=np.float64).ravel()
    p = np.clip(np.asarray(p, dtype=np.float64).ravel(), 0.0, 1.0)
    if y.size == 0:
        return float("nan")
    b = np.minimum((p * n_bins).astype(int), n_bins - 1)
    tot = 0.0
    for k in range(n_bins):
        m = b == k
        if m.any():
            tot += abs(y[m].mean() - p[m].mean()) * m.sum()
    return float(tot / y.size)


def brier(y, p):
    y = np.asarray(y, dtype=np.float64).ravel()
    p = np.clip(np.asarray(p, dtype=np.float64).ravel(), 0.0, 1.0)
    return float(np.mean((p - y) ** 2)) if y.size else float("nan")


# ---------------------------------------------------------------------------
# Event level
# ---------------------------------------------------------------------------
def _event_counts_video(y, s, tau, tol):
    ev = C.runs(y > 0)
    al = C.runs(s >= tau)
    hits = 0
    for (es, ee) in ev:
        for (a0, a1) in al:
            if a0 <= ee and a1 >= es - tol:
                hits += 1
                break
    true_al = 0
    for (a0, a1) in al:
        for (es, ee) in ev:
            if a0 <= ee and a1 >= es - tol:
                true_al += 1
                break
    return np.array([len(ev), hits, len(al), true_al, len(al) - true_al, y.size], dtype=np.int64)


def event_counts(y_anom, score, vids, tau, fps, tol_s=0.5):
    # type: (np.ndarray, np.ndarray, np.ndarray, float, float, float) -> Dict[str, np.ndarray]
    """Per-video counts [n_events, hits, n_alerts, true_alerts, false_alerts, n_frames]."""
    tol = int(round(tol_s * fps))
    out = {}
    for v, a, b in C.video_slices(vids):
        out[v] = _event_counts_video(np.asarray(y_anom[a:b]), np.asarray(score[a:b]), tau, tol)
    return out


def event_metrics_from_counts(cnt, fps):
    # type: (np.ndarray, float) -> Dict
    n_ev, hits, n_al, tr_al, fa, nfr = [float(v) for v in cnt]
    rec = hits / n_ev if n_ev > 0 else float("nan")
    prec = tr_al / n_al if n_al > 0 else float("nan")
    if np.isfinite(rec) and np.isfinite(prec) and rec + prec > 0:
        f1 = 2 * rec * prec / (rec + prec)
    else:
        f1 = 0.0 if (n_ev > 0) else float("nan")
    hours = nfr / fps / 3600.0
    return {"event_recall": rec, "event_precision": prec, "event_f1": f1,
            "false_alarms": int(fa), "fa_per_hour": (fa / hours) if hours > 0 else float("nan"),
            "n_events": int(n_ev), "n_alerts": int(n_al), "hours": hours}


def event_metrics(y_anom, score, vids, tau, fps, tol_s=0.5):
    cnts = event_counts(y_anom, score, vids, tau, fps, tol_s)
    tot = np.sum(np.stack(list(cnts.values()), 0), 0) if cnts else np.zeros(6)
    m = event_metrics_from_counts(tot, fps)
    m["tau"] = float(tau)
    return m


def choose_tau(y_anom, score, vids, fps, recall_target=0.8, tol_s=0.5, n_cand=256):
    # type: (np.ndarray, np.ndarray, np.ndarray, float, float, float, int) -> float
    """Largest tau whose event recall >= recall_target (recall is non-increasing in tau)."""
    s = np.asarray(score, dtype=np.float64)
    cand = np.unique(np.percentile(s, np.linspace(0, 100, n_cand)))
    cand = np.unique(np.concatenate([cand, [s.min()]]))
    lo, hi = 0, len(cand) - 1  # recall(cand[lo]) is the highest
    if event_metrics(y_anom, s, vids, cand[lo], fps, tol_s)["event_recall"] < recall_target:
        return float(cand[lo])
    while lo < hi:
        mid = (lo + hi + 1) // 2
        r = event_metrics(y_anom, s, vids, cand[mid], fps, tol_s)["event_recall"]
        if np.isfinite(r) and r >= recall_target:
            lo = mid
        else:
            hi = mid - 1
    return float(cand[lo])


# ---------------------------------------------------------------------------
# Frame-level AUC bundle
# ---------------------------------------------------------------------------
def frame_aucs(y_anom, y_cat, alert, cat_scores, vids, cat_names, other_as_negative=False):
    # type: (np.ndarray, np.ndarray, np.ndarray, Optional[np.ndarray], np.ndarray, List[str], bool) -> Dict
    y_anom = np.asarray(y_anom) > 0
    res = {"auc_overall": auc(y_anom, alert)}
    per_vid = []
    for _, a, b in C.video_slices(vids):
        v = auc(y_anom[a:b], alert[a:b])
        if np.isfinite(v):
            per_vid.append(v)
    res["auc_video_macro"] = float(np.mean(per_vid)) if per_vid else float("nan")
    normal = ~y_anom
    cat = {}
    for k, c in enumerate(cat_names):
        pos = np.asarray(y_cat[:, k]) > 0
        neg = (~pos) if other_as_negative else normal
        sc = cat_scores[:, k] if cat_scores is not None else alert
        if pos.any() and neg.any():
            yy = np.concatenate([np.ones(int(pos.sum())), np.zeros(int(neg.sum()))])
            cat[c] = auc(yy, np.concatenate([sc[pos], sc[neg]]))
        else:
            cat[c] = float("nan")
    res["auc_cat"] = cat
    vals = [v for v in cat.values() if np.isfinite(v)]
    res["auc_cat_macro"] = float(np.mean(vals)) if vals else float("nan")
    # alert-score per category (does the generic alert rank that category above normal?)
    cat_alert = {}
    for k, c in enumerate(cat_names):
        pos = np.asarray(y_cat[:, k]) > 0
        if pos.any() and normal.any():
            yy = np.concatenate([np.ones(int(pos.sum())), np.zeros(int(normal.sum()))])
            cat_alert[c] = auc(yy, np.concatenate([alert[pos], alert[normal]]))
        else:
            cat_alert[c] = float("nan")
    res["auc_cat_alert"] = cat_alert
    vals = [v for v in cat_alert.values() if np.isfinite(v)]
    res["auc_cat_alert_macro"] = float(np.mean(vals)) if vals else float("nan")
    return res


# ---------------------------------------------------------------------------
# Full evaluation
# ---------------------------------------------------------------------------
def evaluate(alert, cat_scores, y_anom, y_cat, vids, fps, cat_names, tau=None,
             recall_target=0.8, tol_s=0.5, n_boot=1000, seed=0, prob=None):
    # type: (np.ndarray, Optional[np.ndarray], np.ndarray, np.ndarray, np.ndarray, float, List[str], Optional[float], float, float, int, int, Optional[np.ndarray]) -> Dict
    """alert: overall alert score (already smoothed if desired); cat_scores: [T,K] per-category
    scores (or None); prob: anomaly probability for calibration (defaults to alert).
    tau: alert threshold (if None it is chosen on THIS data at recall_target - only do that on val)."""
    alert = np.asarray(alert, dtype=np.float64)
    y_anom = np.asarray(y_anom).astype(np.int8)
    vids = np.asarray(vids)
    res = {"n_frames": int(alert.size), "n_videos": int(len(C.video_slices(vids))),
           "fps": float(fps)}
    res.update(frame_aucs(y_anom, y_cat, alert, cat_scores, vids, cat_names))
    res["frame_best_f1"] = best_f1(y_anom, alert)
    tau_src = "given"
    if tau is None:
        tau = choose_tau(y_anom, alert, vids, fps, recall_target, tol_s)
        tau_src = "chosen_on_this_split"
    res["tau"] = float(tau)
    res["tau_source"] = tau_src
    res["recall_target"] = recall_target
    res["event"] = event_metrics(y_anom, alert, vids, tau, fps, tol_s)
    p = alert if prob is None else np.asarray(prob, dtype=np.float64)
    res["ece"] = ece(y_anom, p)
    res["brier"] = brier(y_anom, p)
    if n_boot and n_boot > 0:
        res["ci95"] = bootstrap(alert, cat_scores, y_anom, y_cat, vids, fps, cat_names, tau,
                                tol_s, n_boot, seed)
    return res


def bootstrap(alert, cat_scores, y_anom, y_cat, vids, fps, cat_names, tau, tol_s=0.5,
              n_boot=1000, seed=0):
    """Video-level bootstrap (resample videos with replacement) 95% CIs."""
    rng = np.random.RandomState(seed)
    sl = C.video_slices(vids)
    nv = len(sl)
    cnts = event_counts(y_anom, alert, vids, tau, fps, tol_s)
    per_cnt = np.stack([cnts[v] for v, _, _ in sl], 0)
    idx_list = [np.arange(a, b) for _, a, b in sl]
    normal = np.asarray(y_anom) == 0
    keys = ["auc_overall", "auc_cat_macro", "event_recall", "event_f1", "fa_per_hour"]
    acc = {k: [] for k in keys}
    for _ in range(n_boot):
        pick = rng.randint(0, nv, nv)
        ix = np.concatenate([idx_list[i] for i in pick])
        acc["auc_overall"].append(auc(y_anom[ix] > 0, alert[ix]))
        cats = []
        for k in range(len(cat_names)):
            pos = y_cat[ix, k] > 0
            neg = normal[ix]
            if pos.any() and neg.any():
                sc = (cat_scores[ix, k] if cat_scores is not None else alert[ix])
                yy = np.concatenate([np.ones(int(pos.sum())), np.zeros(int(neg.sum()))])
                cats.append(auc(yy, np.concatenate([sc[pos], sc[neg]])))
        acc["auc_cat_macro"].append(float(np.mean(cats)) if cats else float("nan"))
        em = event_metrics_from_counts(per_cnt[pick].sum(0), fps)
        acc["event_recall"].append(em["event_recall"])
        acc["event_f1"].append(em["event_f1"])
        acc["fa_per_hour"].append(em["fa_per_hour"])
    out = {}
    for k in keys:
        a = np.asarray(acc[k], dtype=np.float64)
        a = a[np.isfinite(a)]
        out[k] = [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))] if a.size else [
            float("nan"), float("nan")]
    out["n_boot"] = int(n_boot)
    out["seed"] = int(seed)
    return out


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------
def _fmt(v, nd=3):
    try:
        if v is None or not np.isfinite(v):
            return "nan"
    except TypeError:
        return str(v)
    return ("%." + str(nd) + "f") % v


def to_markdown(res, title="results"):
    # type: (Dict, str) -> str
    ci = res.get("ci95", {})

    def row(name, v, key=None, nd=3):
        c = ci.get(key) if key else None
        cs = " [%s, %s]" % (_fmt(c[0], nd), _fmt(c[1], nd)) if c else ""
        return "| %s | %s%s |" % (name, _fmt(v, nd), cs)

    ev = res.get("event", {})
    L = ["### %s" % title, "", "| metric | value [95% CI] |", "|---|---|",
         row("AUC overall (micro)", res.get("auc_overall"), "auc_overall"),
         row("AUC video-macro", res.get("auc_video_macro")),
         row("AUC per-category macro", res.get("auc_cat_macro"), "auc_cat_macro"),
         row("AUC per-category macro (alert score)", res.get("auc_cat_alert_macro")),
         row("frame best F1", res.get("frame_best_f1", {}).get("f1")),
         row("tau (%s)" % res.get("tau_source", ""), res.get("tau"), nd=4),
         row("event recall", ev.get("event_recall"), "event_recall"),
         row("event precision", ev.get("event_precision")),
         row("event F1", ev.get("event_f1"), "event_f1"),
         row("false alarms / hour", ev.get("fa_per_hour"), "fa_per_hour", nd=2),
         row("ECE (15 bins)", res.get("ece")),
         row("Brier", res.get("brier")), ""]
    cats = res.get("auc_cat", {})
    if cats:
        L += ["| category | AUC (cat score) | AUC (alert score) |", "|---|---|---|"]
        for c, v in cats.items():
            L.append("| %s | %s | %s |" % (c, _fmt(v), _fmt(res.get("auc_cat_alert", {}).get(c))))
        L.append("")
    return "\n".join(L)


if __name__ == "__main__":
    print(__doc__)
    sys.exit(0)
