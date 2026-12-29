# -*- coding: utf-8 -*-
"""Tiny MLP in pure numpy (arms G = gradient-trained, W = LLM-written weights, WG = both).

Architecture (fixed):  D -> H (=16, tanh) -> K1 (=K+1, softmax), class 0 = normal.
alert_score = 1 - p(normal). Optional temperature T (logits / T) and causal EMA smoothing.

Weights JSON:
  {"arch": {"D":..,"H":..,"K1":..,"act":"tanh"},
   "W1": [[..H..] x D], "b1": [H], "W2": [[..K1..] x H], "b2": [K1], "T": 1.0,
   "feature_names": [...], "class_names": ["normal", <cats>...],
   "normalizer": {"mean":[..],"std":[..],"names":[..],"clip":8.0}, "meta": {...}}
The network consumes z-scored features (normalizer applied first).

CLI:
  python3 mlp_np.py info w.json        # shape / range report
"""
import sys
from typing import Dict, List, Optional, Tuple

import numpy as np

try:
    from . import common as C
    from . import features as F
except ImportError:
    import common as C
    import features as F

W_CLAMP = 10.0


def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


class MLP(object):
    def __init__(self, D, H=16, K1=12, seed=0, feature_names=None, class_names=None,
                 normalizer=None):
        self.D, self.H, self.K1 = int(D), int(H), int(K1)
        rng = np.random.RandomState(seed)
        a1 = np.sqrt(6.0 / (self.D + self.H))
        a2 = np.sqrt(6.0 / (self.H + self.K1))
        self.W1 = rng.uniform(-a1, a1, (self.D, self.H))
        self.b1 = np.zeros(self.H)
        self.W2 = rng.uniform(-a2, a2, (self.H, self.K1))
        self.b2 = np.zeros(self.K1)
        self.T = 1.0
        self.feature_names = list(feature_names) if feature_names is not None else list(
            F.FEATURE_NAMES[:self.D])
        self.class_names = list(class_names) if class_names is not None else (
            ["normal"] + ["c%d" % i for i in range(1, self.K1)])
        self.normalizer = normalizer  # type: Optional[F.Normalizer]
        self.meta = {}  # type: Dict

    # -- inference ------------------------------------------------------------
    def n_params(self):
        return self.D * self.H + self.H + self.H * self.K1 + self.K1

    def logits(self, Xn):
        h = np.tanh(np.asarray(Xn, dtype=np.float64) @ self.W1 + self.b1)
        return h @ self.W2 + self.b2

    def forward(self, X, normalized=False, T=None):
        # type: (np.ndarray, bool, Optional[float]) -> np.ndarray
        """X: raw features (normalized=False -> normalizer applied) -> probs [N, K1]."""
        X = np.atleast_2d(X)
        if not normalized:
            if self.normalizer is None:
                raise RuntimeError("model has no normalizer; pass normalized=True")
            X = self.normalizer.transform(X)
        t = self.T if T is None else T
        return softmax(self.logits(X) / max(float(t), 1e-3))

    @staticmethod
    def alert_score(probs):
        return 1.0 - probs[:, 0]

    # -- IO ---------------------------------------------------------------------
    def to_dict(self):
        d = {"arch": {"D": self.D, "H": self.H, "K1": self.K1, "act": "tanh"},
             "W1": self.W1.tolist(), "b1": self.b1.tolist(),
             "W2": self.W2.tolist(), "b2": self.b2.tolist(), "T": float(self.T),
             "feature_names": self.feature_names, "class_names": self.class_names,
             "meta": self.meta}
        if self.normalizer is not None:
            d["normalizer"] = self.normalizer.to_dict()
        return d

    @classmethod
    def from_dict(cls, d, normalizer=None):
        a = d["arch"]
        m = cls(a["D"], a["H"], a["K1"], feature_names=d.get("feature_names"),
                class_names=d.get("class_names"))
        m.W1 = np.asarray(d["W1"], dtype=np.float64).reshape(m.D, m.H)
        m.b1 = np.asarray(d["b1"], dtype=np.float64).reshape(m.H)
        m.W2 = np.asarray(d["W2"], dtype=np.float64).reshape(m.H, m.K1)
        m.b2 = np.asarray(d["b2"], dtype=np.float64).reshape(m.K1)
        m.T = float(d.get("T", 1.0))
        m.meta = d.get("meta", {}) or {}
        if d.get("normalizer"):
            m.normalizer = F.Normalizer.from_dict(d["normalizer"])
        elif normalizer is not None:
            m.normalizer = normalizer
        return m

    def save(self, path):
        C.save_json(path, self.to_dict())

    @classmethod
    def load(cls, path, normalizer=None):
        return cls.from_dict(C.load_json(path), normalizer)


# ---------------------------------------------------------------------------
# Validation (used by wsp_harness for LLM-written weights)
# ---------------------------------------------------------------------------
def validate_weights(d, D=None, K1=None, H=None, clamp=W_CLAMP, feature_names=None):
    # type: (Dict, Optional[int], Optional[int], Optional[int], float, Optional[List[str]]) -> Tuple[Dict, Dict]
    """Check shapes / finiteness / ranges. Returns (possibly clamped dict, report).
    report['ok'] is False on fatal problems (missing keys, wrong shapes, non-finite)."""
    rep = {"ok": True, "errors": [], "warnings": [], "clamped": 0}
    try:
        a = d["arch"]
        Dd, Hd, Kd = int(a["D"]), int(a["H"]), int(a["K1"])
    except Exception as e:  # noqa
        rep["ok"] = False
        rep["errors"].append("missing/invalid 'arch': %s" % e)
        return d, rep
    if a.get("act", "tanh") != "tanh":
        rep["errors"].append("act must be 'tanh'")
        rep["ok"] = False
    for name, want in (("D", D), ("K1", K1), ("H", H)):
        got = {"D": Dd, "K1": Kd, "H": Hd}[name]
        if want is not None and got != want:
            rep["errors"].append("arch.%s=%d but expected %d" % (name, got, want))
            rep["ok"] = False
    shapes = {"W1": (Dd, Hd), "b1": (Hd,), "W2": (Hd, Kd), "b2": (Kd,)}
    out = dict(d)
    for k, shp in shapes.items():
        if k not in d:
            rep["errors"].append("missing %s" % k)
            rep["ok"] = False
            continue
        try:
            arr = np.asarray(d[k], dtype=np.float64)
        except (ValueError, TypeError) as e:
            rep["errors"].append("%s not numeric: %s" % (k, e))
            rep["ok"] = False
            continue
        if arr.shape != shp:
            rep["errors"].append("%s shape %s != %s" % (k, arr.shape, shp))
            rep["ok"] = False
            continue
        if not np.all(np.isfinite(arr)):
            rep["errors"].append("%s has non-finite values" % k)
            rep["ok"] = False
            continue
        n_big = int(np.sum(np.abs(arr) > clamp))
        if n_big:
            rep["clamped"] += n_big
            rep["warnings"].append("%s: %d values with |w|>%.1f clamped" % (k, n_big, clamp))
            arr = np.clip(arr, -clamp, clamp)
        out[k] = arr.tolist()
        rep[k + "_absmax"] = float(np.abs(arr).max()) if arr.size else 0.0
    T = d.get("T", 1.0)
    try:
        T = float(T)
        if not (np.isfinite(T) and 0.05 <= T <= 20.0):
            rep["warnings"].append("T=%r outside [0.05,20]; clipped" % T)
            T = float(np.clip(T if np.isfinite(T) else 1.0, 0.05, 20.0))
    except (TypeError, ValueError):
        rep["warnings"].append("T invalid; set to 1.0")
        T = 1.0
    out["T"] = T
    if feature_names is not None and d.get("feature_names") is not None:
        if list(d["feature_names"]) != list(feature_names):
            rep["errors"].append("feature_names differ from the harness feature order")
            rep["ok"] = False
    rep["n_params"] = Dd * Hd + Hd + Hd * Kd + Kd
    return out, rep


# ---------------------------------------------------------------------------
# Training (arm G)
# ---------------------------------------------------------------------------
def make_targets(y_anom, y_cat):
    # type: (np.ndarray, np.ndarray) -> Tuple[np.ndarray, np.ndarray]
    """Soft targets [N, K+1]. Normal -> class 0. Anomalous frames with category labels ->
    uniform over their categories. Anomalous frames without any category -> masked out."""
    y_anom = np.asarray(y_anom) > 0
    yc = np.asarray(y_cat, dtype=np.float64)
    N, K = yc.shape
    Y = np.zeros((N, K + 1))
    Y[~y_anom, 0] = 1.0
    s = yc.sum(1)
    has = y_anom & (s > 0)
    Y[has, 1:] = yc[has] / s[has, None]
    mask = (~y_anom) | has
    return Y, mask


def class_weights(Y, mask, power=0.5, lo=0.1, hi=30.0):
    n_c = Y[mask].sum(0)
    N = float(mask.sum())
    K1 = Y.shape[1]
    w = np.zeros(K1)
    nz = n_c > 0
    w[nz] = (N / (K1 * n_c[nz])) ** power
    return np.clip(w, lo, hi) * nz


def _loss_grad(m, Xn, Y, sw, wd):
    h = np.tanh(Xn @ m.W1 + m.b1)
    z = h @ m.W2 + m.b2
    p = softmax(z)
    S = max(sw.sum(), 1e-12)
    loss = float(-(sw[:, None] * Y * np.log(np.clip(p, 1e-12, 1.0))).sum() / S)
    loss += 0.5 * wd * (float((m.W1 ** 2).sum()) + float((m.W2 ** 2).sum()))
    gz = sw[:, None] * (p - Y) / S
    gW2 = h.T @ gz + wd * m.W2
    gb2 = gz.sum(0)
    gh = (gz @ m.W2.T) * (1.0 - h * h)
    gW1 = Xn.T @ gh + wd * m.W1
    gb1 = gh.sum(0)
    return loss, {"W1": gW1, "b1": gb1, "W2": gW2, "b2": gb2}


def weighted_loss(m, Xn, Y, sw, wd=0.0):
    return _loss_grad(m, Xn, Y, sw, wd)[0]


def train(Xtr_n, Ytr, mtr, Xva_n, Yva, mva, H=16, seed=0, lr=3e-3, epochs=300, batch=256,
          patience=25, wd=1e-4, cw_power=0.5, feature_names=None, class_names=None,
          normalizer=None, verbose=True):
    """Adam + class-weighted soft cross-entropy, early stopping on weighted val loss.
    X*_n are already z-scored. Returns the best MLP (by val loss)."""
    Xtr_n = np.asarray(Xtr_n, dtype=np.float64)[mtr]
    Ytr = np.asarray(Ytr, dtype=np.float64)[mtr]
    Xva_n = np.asarray(Xva_n, dtype=np.float64)[mva]
    Yva = np.asarray(Yva, dtype=np.float64)[mva]
    D, K1 = Xtr_n.shape[1], Ytr.shape[1]
    cw = class_weights(Ytr, np.ones(len(Ytr), bool), power=cw_power)
    sw_tr = Ytr @ cw
    sw_va = Yva @ cw
    m = MLP(D, H, K1, seed=seed, feature_names=feature_names, class_names=class_names,
            normalizer=normalizer)
    rng = np.random.RandomState(seed + 1)
    names = ["W1", "b1", "W2", "b2"]
    mom = {k: np.zeros_like(getattr(m, k)) for k in names}
    vel = {k: np.zeros_like(getattr(m, k)) for k in names}
    b1_, b2_, eps = 0.9, 0.999, 1e-8
    step = 0
    best = (np.inf, None, -1)
    bad = 0
    N = len(Xtr_n)
    for ep in range(epochs):
        perm = rng.permutation(N)
        for s in range(0, N, batch):
            ix = perm[s:s + batch]
            if sw_tr[ix].sum() <= 0:
                continue
            _, g = _loss_grad(m, Xtr_n[ix], Ytr[ix], sw_tr[ix], wd)
            step += 1
            for k in names:
                mom[k] = b1_ * mom[k] + (1 - b1_) * g[k]
                vel[k] = b2_ * vel[k] + (1 - b2_) * g[k] * g[k]
                mh = mom[k] / (1 - b1_ ** step)
                vh = vel[k] / (1 - b2_ ** step)
                setattr(m, k, getattr(m, k) - lr * mh / (np.sqrt(vh) + eps))
        vl = weighted_loss(m, Xva_n, Yva, sw_va) if len(Xva_n) else weighted_loss(
            m, Xtr_n, Ytr, sw_tr)
        if vl < best[0] - 1e-5:
            best = (vl, {k: getattr(m, k).copy() for k in names}, ep)
            bad = 0
        else:
            bad += 1
        if verbose and (ep % 20 == 0 or bad == 0 and ep < 5):
            print("[mlp] epoch %3d val_loss %.4f (best %.4f @%d)" % (ep, vl, best[0], best[2]))
        if bad >= patience:
            break
    if best[1] is not None:
        for k in names:
            setattr(m, k, best[1][k])
    m.meta = {"trained": True, "seed": seed, "best_epoch": int(best[2]),
              "best_val_loss": float(best[0]), "lr": lr, "wd": wd, "H": H,
              "class_weights": cw.tolist()}
    return m


def fit_temperature(m, Xva_n, Yva, mva):
    # type: (MLP, np.ndarray, np.ndarray, np.ndarray) -> float
    """1-D search for T minimising (unweighted) NLL on val. Sets m.T and returns it."""
    Xv = np.asarray(Xva_n, dtype=np.float64)[mva]
    Yv = np.asarray(Yva, dtype=np.float64)[mva]
    if len(Xv) == 0:
        m.T = 1.0
        return 1.0
    z = m.logits(Xv)

    def nll(T):
        p = softmax(z / T)
        return float(-(Yv * np.log(np.clip(p, 1e-12, 1))).sum(1).mean())

    grid = np.exp(np.linspace(np.log(0.05), np.log(20.0), 61))
    vals = [nll(T) for T in grid]
    i = int(np.argmin(vals))
    lo = grid[max(i - 1, 0)]
    hi = grid[min(i + 1, len(grid) - 1)]
    # golden-section refine in log space
    a, b = np.log(lo), np.log(hi)
    gr = (np.sqrt(5) - 1) / 2
    c, d = b - gr * (b - a), a + gr * (b - a)
    for _ in range(40):
        if nll(np.exp(c)) < nll(np.exp(d)):
            b = d
        else:
            a = c
        c, d = b - gr * (b - a), a + gr * (b - a)
    T = float(np.exp((a + b) / 2))
    m.T = T
    m.meta["T_val_nll"] = nll(T)
    m.meta["T1_val_nll"] = nll(1.0)
    return T


def _main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="MLP weights helper")
    sub = ap.add_subparsers(dest="cmd")
    i = sub.add_parser("info")
    i.add_argument("weights")
    a = ap.parse_args(argv)
    if a.cmd == "info":
        d = C.load_json(a.weights)
        _, rep = validate_weights(d)
        for k, v in rep.items():
            print("%-12s %s" % (k, v))
    else:
        ap.print_help()


if __name__ == "__main__":
    _main(sys.argv[1:])
