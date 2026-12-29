# -*- coding: utf-8 -*-
"""JSONL (ds_dump.py output) -> per-frame causal window features.

* Causal: the row for frame t only uses frames <= t (the extractor is incremental;
  compute_features() just feeds frames one by one, so offline and online
  (inside the DeepStream probe) features are identical by construction).
* Geometric quantities are normalised by the object's own box height
  ("body heights" for persons), so they are roughly scale/camera invariant.
* Window ~1 s for kinematics, ~2 s track history for shape changes; loitering
  statistics are accumulated over the whole life of a track.

Usage:
    from features import load_jsonl, compute_features, FEATURE_NAMES, Normalizer
    X = compute_features(load_jsonl("01_0014.jsonl"), fps=24)
    python3 features.py dump.jsonl  # prints a short summary
"""
import json
import math
import os
import sys
from collections import deque
from typing import Dict, List, Optional

import numpy as np

try:
    from . import common as C
except ImportError:  # script mode
    import common as C

# ---------------------------------------------------------------------------
# Feature catalogue (name, meaning). Order == column order of X.
# ---------------------------------------------------------------------------
FEATURES = [
    # --- counts / presence (all boxes in the frame, tracked or not)
    ("n_person", "number of person boxes in the frame"),
    ("n_bicycle", "number of bicycle boxes"),
    ("n_car", "number of car boxes"),
    ("n_motorcycle", "number of motorcycle boxes"),
    ("n_skateboard", "number of skateboard boxes"),
    ("n_truckbus", "number of truck + bus boxes"),
    ("n_other", "number of boxes of any other COCO class"),
    ("conf_bicycle", "max detector confidence of bicycle boxes (0 if none)"),
    ("conf_car", "max detector confidence of car boxes (0 if none)"),
    ("conf_motorcycle", "max detector confidence of motorcycle boxes (0 if none)"),
    ("conf_skateboard", "max detector confidence of skateboard boxes (0 if none)"),
    # --- kinematics over a ~1 s window (tracks with >= 3 observations in window)
    ("spd_max", "max speed over tracked objects of any class [own box heights / s]"),
    ("spd_mean", "mean speed over tracked objects [box heights / s]"),
    ("acc_max", "max |acceleration| (2nd-half vs 1st-half window velocity) [box heights / s^2]"),
    ("spd_person_max", "speed of the fastest person [body heights / s] (running)"),
    # --- shape
    ("h_person_max", "largest person box height / frame height (person close to camera)"),
    ("aspect_min", "min person box aspect h/w in frame (lying person -> small; 3.0 if no person)"),
    ("aspect_drop_max", "max relative drop of person aspect h/w within ~2 s track history (falling) [0..1]"),
    ("aspect_rate_max", "max |d(aspect)/dt| / mean aspect over ~1 s (sudden posture change) [1/s]"),
    ("vosc_max", "max vertical centre oscillation (detrended range) over ~1 s [body heights] (jumping)"),
    # --- dwell
    ("age_person_max", "age of the oldest person track [s]"),
    ("loiter_dwell_s", "max age [s] of a person track whose net/path displacement ratio <= 0.35"),
    ("loiter_ratio_min", "min net/path displacement ratio among person tracks older than 3 s (1.0 if none)"),
    # --- interactions
    ("pp_dist_min", "min person-person centre distance / mean body height of the pair (10 if <2 persons)"),
    ("n_close_pairs", "number of person pairs with normalised distance <= 1.0"),
    ("close_pair_relspd", "mean |d(relative position)/dt| of the closest person pair over ~1 s "
                          "[body heights / s] (fighting; path-based, captures oscillation)"),
    # --- small fast objects (throwing proxy)
    ("n_small_fast", "tracked boxes with area < 0.5% of frame moving >= 0.25 frame heights / s"),
    ("n_throwable", "number of sports-ball / frisbee boxes (COCO 32, 29)"),
    # --- scene
    ("n_enter", "number of present tracks that appeared within the last ~1 s"),
    ("n_leave", "number of tracks that disappeared within the last ~1 s"),
    ("motion_energy", "sum of speeds of all tracked objects [box heights / s]"),
    # --- nvdsanalytics semantics
    ("an_overcrowd", "1 if any nvdsanalytics overcrowding ROI is flagged in this frame"),
    ("an_lc_rate", "nvdsanalytics line crossings (all lines) during the last ~1 s"),
]
FEATURE_NAMES = [n for n, _ in FEATURES]
FEATURE_DESC = dict(FEATURES)
D = len(FEATURE_NAMES)
_IDX = {n: i for i, n in enumerate(FEATURE_NAMES)}

# Values used when the quantity is undefined in a frame (e.g. no person)
DEFAULTS = {"aspect_min": 3.0, "pp_dist_min": 10.0, "loiter_ratio_min": 1.0}

_EPS = 1e-6


def fidx(name):
    # type: (str) -> int
    return _IDX[name]


# ---------------------------------------------------------------------------
# JSONL IO
# ---------------------------------------------------------------------------
def load_jsonl(path):
    # type: (str) -> List[Dict]
    """Read a ds_dump JSONL file; malformed lines are skipped. Sorted by frame number."""
    frames = []
    bad = 0
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                bad += 1
                continue
            if isinstance(d, dict) and "f" in d:
                frames.append(d)
    if bad:
        sys.stderr.write("[features] %s: skipped %d malformed lines\n" % (path, bad))
    frames.sort(key=lambda d: int(d["f"]))
    return frames


def frames_dense(frames, T, fps):
    # type: (List[Dict], int, float) -> List[Dict]
    """Align frames to label indices 0..T-1 (by 'f'). Missing frames become empty frames,
    extra frames (f >= T) are dropped. Returns a list of length T."""
    by_f = {}
    for d in frames:
        try:
            by_f[int(d["f"])] = d
        except (KeyError, ValueError, TypeError):
            continue
    out = []
    missing = 0
    W = H = None
    for d in frames:
        if d.get("W") and d.get("H"):
            W, H = d["W"], d["H"]
            break
    for i in range(T):
        d = by_f.get(i)
        if d is None:
            missing += 1
            d = {"f": i, "t": i / float(fps), "W": W, "H": H, "objs": [], "an": {}}
        out.append(d)
    extra = sum(1 for k in by_f if k >= T or k < 0)
    if missing or extra:
        sys.stderr.write("[features] frames_dense: %d missing frames filled, %d extra dropped (T=%d)\n"
                         % (missing, extra, T))
    return out


# ---------------------------------------------------------------------------
# Incremental extractor
# ---------------------------------------------------------------------------
class _Track(object):
    __slots__ = ("tid", "cls", "obs", "first_t", "first_c", "last_t", "last_c", "path")

    def __init__(self, tid, t, cx, cy, w, h, cls):
        self.tid = tid
        self.cls = cls
        self.obs = deque()  # (t, cx, cy, w, h)
        self.first_t = t
        self.first_c = (cx, cy)
        self.last_t = None  # type: Optional[float]
        self.last_c = (cx, cy)
        self.path = 0.0

    def add(self, t, cx, cy, w, h, cls):
        if self.last_t is not None:
            if t <= self.last_t:
                return False
            self.path += math.hypot(cx - self.last_c[0], cy - self.last_c[1])
        self.obs.append((t, cx, cy, w, h))
        self.last_t = t
        self.last_c = (cx, cy)
        self.cls = cls
        return True


def _median3(a):
    # type: (np.ndarray) -> np.ndarray
    if a.size < 3:
        return a
    b = a.copy()
    b[1:-1] = np.median(np.stack([a[:-2], a[1:-1], a[2:]], 0), axis=0)
    return b


class FeatureExtractor(object):
    """Incremental, causal feature extractor. Call update(frame_dict) once per frame
    in order; returns float32[D]."""

    def __init__(self, fps=25.0, win_s=1.0, hist_s=2.0, min_pts=3):
        self.fps = float(fps)
        self.win_s = float(win_s)
        self.hist_s = float(hist_s)
        self.min_pts = int(min_pts)
        self.tracks = {}  # type: Dict[int, _Track]
        self.W = None
        self.H = None
        self.lc_hist = deque()  # (t, cumulative line crossings)
        self.last_t = None  # type: Optional[float]

    # -- helpers ------------------------------------------------------------
    def _frame_time(self, fr):
        t = fr.get("t")
        try:
            t = float(t)
            if not math.isfinite(t):
                t = None
        except (TypeError, ValueError):
            t = None
        if t is None:
            t = float(fr.get("f", 0)) / self.fps
        if self.last_t is not None and t <= self.last_t:
            # non-monotonic timestamps: fall back to a nominal step
            t = self.last_t + 1.0 / self.fps
        return t

    def _window_kin(self, tr, t):
        """Velocity (px/s vector), speed and accel in own-box-heights for the ~1 s window."""
        pts = [o for o in tr.obs if o[0] >= t - self.win_s - 1e-9]
        if len(pts) < self.min_pts:
            return None
        a = np.asarray(pts, dtype=np.float64)
        ts = a[:, 0]
        dt = ts[-1] - ts[0]
        if dt <= _EPS:
            return None
        hmed = max(float(np.median(a[:, 4])), 1.0)
        v = (a[-1, 1:3] - a[0, 1:3]) / dt
        m = len(pts) // 2
        dt1 = ts[m] - ts[0]
        dt2 = ts[-1] - ts[m]
        acc = 0.0
        if dt1 > _EPS and dt2 > _EPS:
            v1 = (a[m, 1:3] - a[0, 1:3]) / dt1
            v2 = (a[-1, 1:3] - a[m, 1:3]) / dt2
            acc = float(np.hypot(*(v2 - v1))) / (dt / 2.0) / hmed
        spd = float(np.hypot(v[0], v[1])) / hmed
        return {"v": v, "spd": spd, "acc": acc, "hmed": hmed, "arr": a}

    def _rel_speed(self, ti, tj, ki, kj, t, hm):
        """Mean |d(c_i - c_j)/dt| over the window on common timestamps [pair body heights / s].
        Path-based, so oscillating (fighting-like) relative motion is not averaged out.
        Falls back to |v_i - v_j| (window velocities) with < 3 common timestamps."""
        lo = t - self.win_s - 1e-9
        a = {round(o[0], 6): (o[1], o[2]) for o in ti.obs if o[0] >= lo}
        b = {round(o[0], 6): (o[1], o[2]) for o in tj.obs if o[0] >= lo}
        common = sorted(set(a) & set(b))
        if len(common) >= 3:
            rel = np.asarray([(a[k][0] - b[k][0], a[k][1] - b[k][1]) for k in common])
            span = common[-1] - common[0]
            if span > _EPS:
                return float(np.sum(np.hypot(*np.diff(rel, axis=0).T))) / span / hm
        if ki is not None and kj is not None:
            return float(np.hypot(*(ki["v"] - kj["v"]))) / hm
        return 0.0

    # -- main ---------------------------------------------------------------
    def update(self, fr):
        # type: (Dict) -> np.ndarray
        x = np.zeros(D, dtype=np.float64)
        for k, v in DEFAULTS.items():
            x[_IDX[k]] = v
        t = self._frame_time(fr)
        self.last_t = t
        try:
            if fr.get("W") and fr.get("H"):
                self.W, self.H = float(fr["W"]), float(fr["H"])
        except (TypeError, ValueError):
            pass
        W = self.W or 1280.0
        H = self.H or 720.0

        present = []  # type: List[_Track]
        seen_ids = set()
        n_throw = 0
        for o in (fr.get("objs") or []):
            try:
                c = int(o.get("c", -1))
                p = float(o.get("p", 0.0))
                bx, by, bw, bh = float(o["x"]), float(o["y"]), float(o["w"]), float(o["h"])
            except (KeyError, TypeError, ValueError):
                continue
            if not (bw > 0 and bh > 0):
                continue
            # counts / confidences
            if c == C.COCO_PERSON:
                x[_IDX["n_person"]] += 1
            elif c == C.COCO_BICYCLE:
                x[_IDX["n_bicycle"]] += 1
                x[_IDX["conf_bicycle"]] = max(x[_IDX["conf_bicycle"]], p)
            elif c == C.COCO_CAR:
                x[_IDX["n_car"]] += 1
                x[_IDX["conf_car"]] = max(x[_IDX["conf_car"]], p)
            elif c == C.COCO_MOTORCYCLE:
                x[_IDX["n_motorcycle"]] += 1
                x[_IDX["conf_motorcycle"]] = max(x[_IDX["conf_motorcycle"]], p)
            elif c == C.COCO_SKATEBOARD:
                x[_IDX["n_skateboard"]] += 1
                x[_IDX["conf_skateboard"]] = max(x[_IDX["conf_skateboard"]], p)
            elif c in (C.COCO_TRUCK, C.COCO_BUS):
                x[_IDX["n_truckbus"]] += 1
            else:
                x[_IDX["n_other"]] += 1
            if c in C.COCO_THROWABLES:
                n_throw += 1
            if c == C.COCO_PERSON:
                x[_IDX["h_person_max"]] = max(x[_IDX["h_person_max"]], bh / H)
            # tracking
            oid = o.get("id")
            try:
                oid = int(oid)
            except (TypeError, ValueError):
                oid = None
            if oid is None or oid < 0 or oid >= C.UNTRACKED_ID or oid in seen_ids:
                continue
            seen_ids.add(oid)
            cx, cy = bx + bw / 2.0, by + bh / 2.0
            tr = self.tracks.get(oid)
            if tr is None:
                tr = _Track(oid, t, cx, cy, bw, bh, c)
                self.tracks[oid] = tr
            tr.add(t, cx, cy, bw, bh, c)
            present.append(tr)
        x[_IDX["n_throwable"]] = n_throw

        # prune history / dead tracks
        n_leave = 0
        for tid in list(self.tracks.keys()):
            tr = self.tracks[tid]
            while tr.obs and tr.obs[0][0] < t - self.hist_s - 1e-9:
                tr.obs.popleft()
            if tid in seen_ids:
                continue
            if tr.last_t is None or t - tr.last_t > self.hist_s:
                del self.tracks[tid]
            elif t - tr.last_t <= self.win_s:
                n_leave += 1
        x[_IDX["n_leave"]] = n_leave

        # per-track quantities
        speeds = []
        persons = []  # (track, kin or None)
        aspect_min = None
        for tr in present:
            if t - tr.first_t <= self.win_s:
                x[_IDX["n_enter"]] += 1
            kin = self._window_kin(tr, t)
            if kin is not None:
                speeds.append(kin["spd"])
                x[_IDX["acc_max"]] = max(x[_IDX["acc_max"]], kin["acc"])
                # small fast object (any class)
                lw, lh = tr.obs[-1][3], tr.obs[-1][4]
                if lw * lh < 0.005 * W * H:
                    spd_fh = float(np.hypot(kin["v"][0], kin["v"][1])) / H
                    if spd_fh >= 0.25:
                        x[_IDX["n_small_fast"]] += 1
            if tr.cls != C.COCO_PERSON:
                continue
            persons.append((tr, kin))
            lw, lh = tr.obs[-1][3], tr.obs[-1][4]
            asp = lh / max(lw, 1.0)
            aspect_min = asp if aspect_min is None else min(aspect_min, asp)
            if kin is not None:
                x[_IDX["spd_person_max"]] = max(x[_IDX["spd_person_max"]], kin["spd"])
            # shape over history
            if len(tr.obs) >= 3:
                a = np.asarray(tr.obs, dtype=np.float64)
                asps = _median3(a[:, 4] / np.maximum(a[:, 3], 1.0))
                pm = np.maximum.accumulate(asps)
                drop = float(np.max((pm - asps) / np.maximum(pm, _EPS)))
                x[_IDX["aspect_drop_max"]] = max(x[_IDX["aspect_drop_max"]], drop)
                wm = a[:, 0] >= t - self.win_s - 1e-9
                if wm.sum() >= 3:
                    aw, tw = asps[wm], a[wm, 0]
                    dtw = np.diff(tw)
                    ok = dtw > _EPS
                    if ok.any():
                        rate = np.abs(np.diff(aw))[ok] / dtw[ok] / max(float(np.mean(aw)), _EPS)
                        x[_IDX["aspect_rate_max"]] = max(x[_IDX["aspect_rate_max"]], float(rate.max()))
                if wm.sum() >= 5:
                    tw = a[wm, 0]
                    y = a[wm, 2] / max(float(np.median(a[wm, 4])), 1.0)
                    tc = tw - tw.mean()
                    den = float(np.sum(tc * tc))
                    slope = float(np.sum(tc * (y - y.mean()))) / den if den > _EPS else 0.0
                    res = y - y.mean() - slope * tc
                    x[_IDX["vosc_max"]] = max(x[_IDX["vosc_max"]], float(res.max() - res.min()))
            # dwell / loitering
            age = t - tr.first_t
            x[_IDX["age_person_max"]] = max(x[_IDX["age_person_max"]], age)
            net = math.hypot(tr.last_c[0] - tr.first_c[0], tr.last_c[1] - tr.first_c[1])
            ratio = net / tr.path if tr.path > _EPS else 1.0
            if age >= 3.0:
                x[_IDX["loiter_ratio_min"]] = min(x[_IDX["loiter_ratio_min"]], ratio)
                if ratio <= 0.35:
                    x[_IDX["loiter_dwell_s"]] = max(x[_IDX["loiter_dwell_s"]], age)

        if aspect_min is not None:
            x[_IDX["aspect_min"]] = aspect_min
        if speeds:
            x[_IDX["spd_max"]] = max(speeds)
            x[_IDX["spd_mean"]] = float(np.mean(speeds))
            x[_IDX["motion_energy"]] = float(np.sum(speeds))

        # person-person interactions
        if len(persons) >= 2:
            best = None
            ncl = 0
            for i in range(len(persons)):
                ti, ki = persons[i]
                oi = ti.obs[-1]
                for j in range(i + 1, len(persons)):
                    tj, kj = persons[j]
                    oj = tj.obs[-1]
                    hm = max((oi[4] + oj[4]) / 2.0, 1.0)
                    d = math.hypot(oi[1] - oj[1], oi[2] - oj[2]) / hm
                    if d <= 1.0:
                        ncl += 1
                    if best is None or d < best[0]:
                        best = (d, self._rel_speed(ti, tj, ki, kj, t, hm))
            x[_IDX["n_close_pairs"]] = ncl
            x[_IDX["pp_dist_min"]] = min(best[0], DEFAULTS["pp_dist_min"])
            x[_IDX["close_pair_relspd"]] = best[1]

        # nvdsanalytics
        an = fr.get("an") or {}
        try:
            oc = an.get("oc") or {}
            x[_IDX["an_overcrowd"]] = 1.0 if any(bool(v) for v in oc.values()) else 0.0
        except AttributeError:
            pass
        try:
            lc = an.get("lc") or {}
            tot = float(sum(float(v) for v in lc.values()))
        except (AttributeError, TypeError, ValueError):
            tot = None
        if tot is not None:
            self.lc_hist.append((t, tot))
        while self.lc_hist and self.lc_hist[0][0] < t - self.win_s - 1e-9:
            self.lc_hist.popleft()
        if len(self.lc_hist) >= 2:
            x[_IDX["an_lc_rate"]] = max(0.0, self.lc_hist[-1][1] - self.lc_hist[0][1])

        x[~np.isfinite(x)] = 0.0
        return x.astype(np.float32)


def compute_features(frames, fps=25.0, **kw):
    # type: (List[Dict], float, ...) -> np.ndarray
    """frames (ordered list of JSONL dicts) -> float32[T, D]. Deterministic and causal."""
    ex = FeatureExtractor(fps=fps, **kw)
    if not frames:
        return np.zeros((0, D), dtype=np.float32)
    return np.stack([ex.update(fr) for fr in frames], 0).astype(np.float32)


# ---------------------------------------------------------------------------
# Normaliser
# ---------------------------------------------------------------------------
class Normalizer(object):
    """Per-feature z-score; fit on the train split only; output clipped to +-clip."""

    def __init__(self, mean=None, std=None, names=None, clip=8.0):
        self.mean = None if mean is None else np.asarray(mean, dtype=np.float64)
        self.std = None if std is None else np.asarray(std, dtype=np.float64)
        self.names = list(names) if names is not None else list(FEATURE_NAMES)
        self.clip = float(clip)

    def fit(self, X):
        X = np.asarray(X, dtype=np.float64)
        self.mean = X.mean(0)
        s = X.std(0)
        s[s < 1e-6] = 1.0
        self.std = s
        return self

    def transform(self, X):
        if self.mean is None:
            raise RuntimeError("Normalizer not fitted")
        Z = (np.asarray(X, dtype=np.float64) - self.mean) / self.std
        return np.clip(Z, -self.clip, self.clip).astype(np.float32)

    def to_dict(self):
        return {"mean": [float(v) for v in self.mean], "std": [float(v) for v in self.std],
                "names": self.names, "clip": self.clip}

    @classmethod
    def from_dict(cls, d):
        return cls(d["mean"], d["std"], d.get("names"), d.get("clip", 8.0))

    def save(self, path):
        C.save_json(path, self.to_dict())

    @classmethod
    def load(cls, path):
        return cls.from_dict(C.load_json(path))


def _main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="Compute features for a JSONL dump and print a summary")
    ap.add_argument("jsonl")
    ap.add_argument("--fps", type=float, default=25.0)
    ap.add_argument("--out", help="optional .npy output")
    a = ap.parse_args(argv)
    X = compute_features(load_jsonl(a.jsonl), fps=a.fps)
    print("X shape", X.shape)
    for i, n in enumerate(FEATURE_NAMES):
        col = X[:, i] if len(X) else np.zeros(1)
        print("%-18s mean=%8.3f p50=%8.3f p95=%8.3f max=%8.3f" % (
            n, col.mean(), np.percentile(col, 50), np.percentile(col, 95), col.max()))
    if a.out:
        np.save(a.out, X)


if __name__ == "__main__":
    _main(sys.argv[1:])
