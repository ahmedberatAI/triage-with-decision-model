# -*- coding: utf-8 -*-
"""Arm R: practitioner-style rule engine on the same features + tuner.

Every category has one rule = AND (or, if mode='or', OR) of threshold conditions on feature
columns, plus a persistence requirement (condition true for >= n consecutive frames).

Per-frame graded score in [0, 1] (needed for AUC):
    r      = min (AND) / max (OR) over conditions of the "ratio to threshold"
             ('>=':  value / theta,   '<=':  theta / value)
    fired  = combined condition true for >= n consecutive frames (reset at video start)
    score  = 0.5 + 0.5 * clip(r - 1, 0, 1)   if fired       (in [0.5, 1])
             0.49 * clip(r, 0, 1)            otherwise      (in [0, 0.49])
So the rule's binary alert is exactly ``score >= 0.5``; the overall alert score is the
max over enabled rules, and the predicted category is the argmax.

hand_truck: no COCO class exists -> perception gap. The only proxy is "an object of
an unlisted COCO class is present" (n_other); disabled by default, the tuner may
enable it if it helps on train+val. Report it as a perception gap.

CLI:
    python3 rules.py defaults --dataset shanghaitech --out rules_default.json
(tuning is driven from run_offline.py --tune-rules)
"""
import copy
import itertools
import sys
from typing import Dict, List, Optional, Tuple

import numpy as np

try:
    from . import common as C
    from . import features as F
except ImportError:  # script mode
    import common as C
    import features as F

# ---------------------------------------------------------------------------
# Rule definitions: category -> conditions [(feature, op, param)], default thetas, n
# ---------------------------------------------------------------------------
RULE_DEFS = {
    "bicycle": {"conds": [("conf_bicycle", ">=", "conf")], "th": {"conf": 0.40}, "n": 5},
    "car": {"conds": [("conf_car", ">=", "conf")], "th": {"conf": 0.40}, "n": 5},
    "motorcycle": {"conds": [("conf_motorcycle", ">=", "conf")], "th": {"conf": 0.40}, "n": 5},
    "skateboarding": {"conds": [("conf_skateboard", ">=", "conf")], "th": {"conf": 0.35}, "n": 5},
    "hand_truck": {"conds": [("n_other", ">=", "cnt")], "th": {"cnt": 1.0}, "n": 10,
                   "enabled": False, "note": "perception gap: no COCO class; n_other proxy"},
    "running": {"conds": [("spd_person_max", ">=", "spd")], "th": {"spd": 2.0}, "n": 5},
    "loitering": {"conds": [("loiter_dwell_s", ">=", "dwell"), ("loiter_ratio_min", "<=", "disp")],
                  "th": {"dwell": 10.0, "disp": 0.30}, "n": 1},
    # falling = sudden aspect drop OR person lying (h/w small)
    "falling": {"mode": "or", "conds": [("aspect_drop_max", ">=", "drop"), ("aspect_min", "<=", "lie")],
                "th": {"drop": 0.45, "lie": 0.9}, "n": 3},
    "fighting": {"conds": [("pp_dist_min", "<=", "dist"), ("close_pair_relspd", ">=", "relv")],
                 "th": {"dist": 1.0, "relv": 1.5}, "n": 5},
    "throwing": {"conds": [("n_small_fast", ">=", "cnt")], "th": {"cnt": 1.0}, "n": 2},
    "jumping": {"conds": [("vosc_max", ">=", "osc")], "th": {"osc": 0.25}, "n": 3},
    # C-Avenue extras
    "dancing": {"conds": [("aspect_rate_max", ">=", "rate")], "th": {"rate": 1.5}, "n": 8},
    # assumption: "too_close" = person very close to the camera (large box)
    "too_close": {"conds": [("h_person_max", ">=", "hfrac")], "th": {"hfrac": 0.55}, "n": 3},
}

COUNT_FEATURES = {"n_other", "n_small_fast", "n_close_pairs", "n_person"}
N_GRID = [1, 3, 5, 8, 12]


def default_params(cat_names):
    # type: (List[str]) -> Dict
    out = {"version": 1, "cats": {}}
    for c in cat_names:
        rd = RULE_DEFS.get(c)
        if rd is None:
            out["cats"][c] = {"enabled": False, "th": {}, "n": 1, "note": "no rule defined"}
            continue
        out["cats"][c] = {"enabled": bool(rd.get("enabled", True)), "th": dict(rd["th"]),
                          "n": int(rd["n"])}
        if "note" in rd:
            out["cats"][c]["note"] = rd["note"]
    return out


# ---------------------------------------------------------------------------
# Vectorised scoring
# ---------------------------------------------------------------------------
def run_length(cond, starts):
    # type: (np.ndarray, np.ndarray) -> np.ndarray
    """Number of consecutive True values ending at each index; resets at video starts."""
    cond = np.asarray(cond, dtype=bool)
    T = cond.size
    idx = np.arange(T)
    marker = np.full(T, -1, dtype=np.int64)
    if len(starts):
        marker[np.asarray(starts)] = np.asarray(starts) - 1
    last = np.where(~cond, idx, marker)
    last = np.maximum.accumulate(last)
    return idx - last


def _cond_ratio(v, op, th):
    th = max(float(th), 1e-6)
    if op == ">=":
        return v >= th, v / th
    return v <= th, th / np.maximum(v, 1e-6)


def _eval_conds(rd, p, get):
    """Combine the rule's conditions: mode 'and' (default) -> all true, r = min ratio;
    mode 'or' -> any true, r = max ratio. Works on arrays (batch) and scalars (online)."""
    mode = rd.get("mode", "and")
    cond, r = None, None
    for feat, op, pname in rd["conds"]:
        c, rr = _cond_ratio(get(feat), op, p["th"][pname])
        if cond is None:
            cond, r = c, rr
        elif mode == "or":
            cond, r = np.logical_or(cond, c), np.maximum(r, rr)
        else:
            cond, r = np.logical_and(cond, c), np.minimum(r, rr)
    return cond, r


def rule_score_one(X, feat_names, cat, p, starts):
    # type: (np.ndarray, List[str], str, Dict, np.ndarray) -> np.ndarray
    rd = RULE_DEFS.get(cat)
    T = X.shape[0]
    if rd is None or not p.get("enabled", True):
        return np.zeros(T, dtype=np.float32)
    fi = {n: i for i, n in enumerate(feat_names)}
    cond, r = _eval_conds(rd, p, lambda f: X[:, fi[f]].astype(np.float64))
    rl = run_length(cond, starts)
    fired = rl >= max(int(p.get("n", 1)), 1)
    s = np.where(fired, 0.5 + 0.5 * np.clip(r - 1.0, 0.0, 1.0), 0.49 * np.clip(r, 0.0, 1.0))
    return s.astype(np.float32)


def rule_scores(X, feat_names, params, cat_names, vids):
    # type: (np.ndarray, List[str], Dict, List[str], np.ndarray) -> np.ndarray
    """Per-category scores S[T, K] (column order = cat_names)."""
    starts = C.segment_starts(vids)
    S = np.zeros((X.shape[0], len(cat_names)), dtype=np.float32)
    for k, c in enumerate(cat_names):
        p = params["cats"].get(c)
        if p is None:
            continue
        S[:, k] = rule_score_one(X, feat_names, c, p, starts)
    return S


def alert_from_scores(S):
    # type: (np.ndarray) -> Tuple[np.ndarray, np.ndarray]
    """overall alert score (max over rules) and predicted category index (argmax)."""
    if S.shape[1] == 0:
        return np.zeros(S.shape[0], np.float32), np.zeros(S.shape[0], np.int64)
    return S.max(1), S.argmax(1)


# ---------------------------------------------------------------------------
# Online (streaming) version, used inside the DeepStream probe
# ---------------------------------------------------------------------------
class RuleState(object):
    def __init__(self, params, cat_names, feat_names=None):
        self.params = params
        self.cats = list(cat_names)
        fn = feat_names or F.FEATURE_NAMES
        self.fi = {n: i for i, n in enumerate(fn)}
        self.rl = [0] * len(self.cats)

    def reset(self):
        self.rl = [0] * len(self.cats)

    def step(self, x):
        # type: (np.ndarray) -> np.ndarray
        out = np.zeros(len(self.cats), dtype=np.float32)
        for k, c in enumerate(self.cats):
            rd = RULE_DEFS.get(c)
            p = self.params["cats"].get(c)
            if rd is None or p is None or not p.get("enabled", True):
                self.rl[k] = 0
                continue
            cond, r = _eval_conds(rd, p, lambda f: np.float64(x[self.fi[f]]))
            cond, r = bool(cond), float(r)
            self.rl[k] = self.rl[k] + 1 if cond else 0
            if self.rl[k] >= max(int(p.get("n", 1)), 1):
                out[k] = 0.5 + 0.5 * min(max(r - 1.0, 0.0), 1.0)
            else:
                out[k] = 0.49 * min(max(r, 0.0), 1.0)
        return out


# ---------------------------------------------------------------------------
# Tuner
# ---------------------------------------------------------------------------
def _f1(pred, pos, neg):
    tp = int(np.sum(pred & pos))
    fp = int(np.sum(pred & neg))
    fn = int(np.sum(~pred & pos))
    if tp == 0:
        return 0.0
    return 2.0 * tp / (2.0 * tp + fp + fn)


def _cands(v, pos, normal, op, feat, default):
    """Candidate thresholds from quantiles of positives and the normal tail."""
    if feat in COUNT_FEATURES:
        return sorted(set([1.0, 2.0, 3.0, float(default)]))
    qs = []
    if pos.any():
        qs += list(np.percentile(v[pos], [5, 15, 25, 35, 50, 65, 80]))
    if normal.any():
        if op == ">=":
            qs += list(np.percentile(v[normal], [80, 90, 95, 98, 99, 99.5, 99.9]))
        else:
            qs += list(np.percentile(v[normal], [0.1, 0.5, 1, 2, 5, 10, 20]))
    qs.append(float(default))
    qs = [float(q) for q in qs if np.isfinite(q) and q > 1e-6]
    qs = sorted(set(np.round(qs, 4).tolist()))
    if len(qs) > 14:
        qs = [qs[i] for i in np.linspace(0, len(qs) - 1, 14).round().astype(int)]
    return qs


def _auc_fast(score, pos, neg):
    try:
        from . import evaluate as E
    except ImportError:
        import evaluate as E
    s = np.concatenate([score[pos], score[neg]])
    y = np.concatenate([np.ones(int(pos.sum())), np.zeros(int(neg.sum()))])
    return E.auc(y, s)


def tune(X, y_anom, y_cat, vids, feat_names, cat_names, objective="f1", base=None, verbose=True):
    # type: (np.ndarray, np.ndarray, np.ndarray, np.ndarray, List[str], List[str], str, Optional[Dict], bool) -> Dict
    """Grid / coordinate search per category on (train+val) data.
    objective 'f1': per-category frame F1 of the binary rule (score>=0.5), positives =
    frames of that category, negatives = normal frames (other categories excluded).
    objective 'auc': per-category AUC of the graded score (same pos/neg definition).
    Then a greedy pass toggles rules on/off if that improves overall anomaly-vs-normal F1."""
    params = copy.deepcopy(base) if base is not None else default_params(cat_names)
    starts = C.segment_starts(vids)
    normal = np.asarray(y_anom) == 0
    fi = {n: i for i, n in enumerate(feat_names)}
    log = {}
    for k, cat in enumerate(cat_names):
        rd = RULE_DEFS.get(cat)
        if rd is None:
            continue
        pos = np.asarray(y_cat[:, k]) > 0
        if not pos.any():
            log[cat] = "no positives in tuning data: defaults kept"
            params["cats"][cat]["untuned"] = True
            continue
        grids = []
        for feat, op, pname in rd["conds"]:
            grids.append(_cands(X[:, fi[feat]].astype(np.float64), pos, normal, op, feat,
                                rd["th"][pname]))
        best = (-1.0, None, None)
        for combo in itertools.product(*grids):
            th = {rd["conds"][j][2]: combo[j] for j in range(len(combo))}
            for n in N_GRID:
                p = {"enabled": True, "th": th, "n": n}
                s = rule_score_one(X, feat_names, cat, p, starts)
                if objective == "auc":
                    val = _auc_fast(s, pos, normal)
                    val = -1.0 if not np.isfinite(val) else val
                else:
                    val = _f1(s >= 0.5, pos, normal)
                if val > best[0] + 1e-9:
                    best = (val, dict(th), n)
        if best[1] is not None:
            params["cats"][cat]["th"] = best[1]
            params["cats"][cat]["n"] = best[2]
            params["cats"][cat]["tune_obj"] = round(best[0], 4)
            log[cat] = "obj=%.4f th=%s n=%d" % (best[0], best[1], best[2])
        if verbose:
            print("[rules.tune] %-14s %s" % (cat, log.get(cat)))

    # greedy enable/disable pass on the overall anomaly-vs-normal frame F1
    anom = np.asarray(y_anom) > 0

    def overall_f1(pp):
        S = rule_scores(X, feat_names, pp, cat_names, vids)
        a, _ = alert_from_scores(S)
        return _f1(a >= 0.5, anom, normal)

    cur = overall_f1(params)
    improved = True
    it = 0
    while improved and it < 3:
        improved = False
        it += 1
        for cat in cat_names:
            if cat not in RULE_DEFS:
                continue
            trial = copy.deepcopy(params)
            trial["cats"][cat]["enabled"] = not trial["cats"][cat].get("enabled", True)
            f = overall_f1(trial)
            if f > cur + 1e-6:
                if verbose:
                    print("[rules.tune] toggle %-14s enabled=%s overallF1 %.4f -> %.4f"
                          % (cat, trial["cats"][cat]["enabled"], cur, f))
                params, cur = trial, f
                improved = True
    params["tuning"] = {"objective": objective, "overall_frame_f1": round(cur, 4), "log": log}
    return params


def _main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="rule engine helpers")
    sub = ap.add_subparsers(dest="cmd")
    d = sub.add_parser("defaults", help="write default rule parameters")
    d.add_argument("--dataset", default="shanghaitech")
    d.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "defaults":
        p = default_params(C.get_dataset_cfg(a.dataset)["cats"])
        C.save_json(a.out, p)
        print("wrote", a.out)
    else:
        ap.print_help()


if __name__ == "__main__":
    _main(sys.argv[1:])
