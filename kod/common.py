# -*- coding: utf-8 -*-
"""Shared constants and small helpers (paths, dataset configs, JSON IO, run detection).

Python 3.8 compatible. Only numpy is required.
"""
import json
import os
from typing import Dict, List, Tuple

import numpy as np

# ---------------------------------------------------------------------------
# Paths (override the project root with env PROJE_ROOT if needed)
# ---------------------------------------------------------------------------
PROJ = os.environ.get("PROJE_ROOT", os.path.expanduser("~/proje"))
VERI = os.path.join(PROJ, "veri")
SONUC = os.path.join(PROJ, "sonuclar")
KOD = os.path.dirname(os.path.abspath(__file__))
ETIKET = os.path.join(VERI, "etiketler")

# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------
# ShanghaiTech / C-ShT order fixed by the spec (K=11)
CATS_SHT = ["bicycle", "car", "motorcycle", "skateboarding", "hand_truck",
            "running", "loitering", "falling", "fighting", "throwing", "jumping"]
# C-Avenue categories (file names avenue_<cat>_label.h5 as downloaded) (K=5)
CATS_AVE = ["bicycle", "dancing", "running", "throwing", "too_close"]

DATASETS = {
    # fps: ShanghaiTech is distributed as frames; 24 fps is the commonly used rate
    # (verify; it only affects time-based features via ds_dump --fps).
    "shanghaitech": {"cats": CATS_SHT, "fps": 24.0, "cat_prefix": "shtech",
                     "cat_dir": "c-shtech_labels"},
    "avenue": {"cats": CATS_AVE, "fps": 25.0, "cat_prefix": "avenue",
               "cat_dir": "c-avenue_labels"},
    # temiz test: yalnizca kare duzeyinde dogruluk var, tur etiketi yok
    "ucsd": {"cats": ["bicycle", "skateboarding", "car"], "fps": 10.0, "cat_prefix": None, "cat_dir": None},
    "behave": {"cats": ["running", "fighting"], "fps": 25.0, "cat_prefix": None, "cat_dir": None},
    "caviar": {"cats": ["fighting", "falling", "running", "left_bag"], "fps": 25.0, "cat_prefix": None, "cat_dir": None},
    # kamera basina izinli turler: sozlesme/nwpu_izin.json (izin.py)
    "nwpu": {"cats": ["bicycle", "car", "dog", "running", "loitering", "fighting", "falling", "left_bag"], "fps": 25.0, "cat_prefix": None, "cat_dir": None},
    # used only by selftest.py
    "synthetic": {"cats": CATS_SHT, "fps": 25.0, "cat_prefix": None, "cat_dir": None},
}


def get_dataset_cfg(name):
    # type: (str) -> Dict
    if name not in DATASETS:
        raise ValueError("unknown dataset %r (known: %s)" % (name, ", ".join(sorted(DATASETS))))
    return DATASETS[name]


# ---------------------------------------------------------------------------
# COCO class ids (YOLO11 COCO-80 order, as in DeepStream-Yolo labels.txt)
# ---------------------------------------------------------------------------
COCO_PERSON = 0
COCO_BICYCLE = 1
COCO_CAR = 2
COCO_MOTORCYCLE = 3
COCO_BUS = 5
COCO_TRUCK = 7
COCO_FRISBEE = 29
COCO_SPORTS_BALL = 32
COCO_SKATEBOARD = 36
COCO_THROWABLES = (COCO_FRISBEE, COCO_SPORTS_BALL)

# DeepStream UNTRACKED_OBJECT_ID = 0xFFFFFFFFFFFFFFFF
UNTRACKED_ID = 0xFFFFFFFFFFFFFFFF


# ---------------------------------------------------------------------------
# JSON helpers
# ---------------------------------------------------------------------------
def _json_default(o):
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.floating):
        return float(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError("not JSON serializable: %r" % type(o))


def save_json(path, obj, indent=1):
    # type: (str, object, int) -> None
    d = os.path.dirname(os.path.abspath(path))
    if d and not os.path.isdir(d):
        os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=indent, default=_json_default, ensure_ascii=False)
    os.replace(tmp, path)


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def ensure_dir(path):
    # type: (str) -> str
    if path and not os.path.isdir(path):
        os.makedirs(path, exist_ok=True)
    return path


# ---------------------------------------------------------------------------
# Runs / segments
# ---------------------------------------------------------------------------
def runs(mask):
    # type: (np.ndarray) -> List[Tuple[int, int]]
    """Maximal runs of True in a 1-D boolean array, as inclusive (start, end) pairs."""
    m = np.asarray(mask).astype(bool).ravel()
    if m.size == 0:
        return []
    d = np.diff(np.concatenate([[0], m.astype(np.int8), [0]]))
    starts = np.nonzero(d == 1)[0]
    ends = np.nonzero(d == -1)[0] - 1
    return list(zip(starts.tolist(), ends.tolist()))


def segment_starts(vids):
    # type: (np.ndarray) -> np.ndarray
    """Indices where a new video starts in a concatenated per-frame array."""
    v = np.asarray(vids)
    if v.size == 0:
        return np.zeros(0, dtype=np.int64)
    chg = np.ones(v.size, dtype=bool)
    chg[1:] = v[1:] != v[:-1]
    return np.nonzero(chg)[0]


def video_slices(vids):
    # type: (np.ndarray) -> List[Tuple[str, int, int]]
    """[(vid, start, stop)] for contiguous video blocks (stop exclusive)."""
    st = segment_starts(vids).tolist()
    n = len(vids)
    out = []
    for i, s in enumerate(st):
        e = st[i + 1] if i + 1 < len(st) else n
        out.append((str(vids[s]), s, e))
    return out


def ema_per_video(x, vids, alpha):
    # type: (np.ndarray, np.ndarray, float) -> np.ndarray
    """Causal exponential moving average along axis 0 (works for [T] and [T, K]),
    reset at each video start. alpha in (0,1]; None or 1 = no smoothing."""
    x = np.asarray(x, dtype=np.float64)
    if alpha is None or alpha >= 1.0:
        return x.copy()
    out = np.empty_like(x)
    for _, s, e in video_slices(vids):
        acc = x[s].copy()
        for i in range(s, e):
            acc = alpha * x[i] + (1.0 - alpha) * acc
            out[i] = acc
    return out
