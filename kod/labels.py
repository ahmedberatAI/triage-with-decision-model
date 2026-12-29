# -*- coding: utf-8 -*-
"""Frame labels: frame-level anomaly mask + C-ShT / C-Ave per-category labels.

API:
    load_labels(dataset, vid) -> {"anom": int8[T], "cats": int8[T, K], "cat_names": [...]}
    list_videos(dataset) -> sorted video ids

Expected layout (under ~/proje/veri, override root with PROJE_ROOT):
  ShanghaiTech: shanghaitech/testing/frames/<vid>/<idx>.jpg
                shanghaitech/testing/test_frame_mask/<vid>.npy        (1 = anomalous frame)
  Avenue:       avenue/testing_videos/NN.avi   (also 'Avenue Dataset/...')
                avenue/ground_truth_demo/testing_label_mask/<N>_label.mat (volLabel)
  C-ShT:        etiketler/c-shtech_labels/shtech_<cat>_label.h5
  C-Ave:        etiketler/c-avenue_labels/avenue_<cat>_label.h5

The C-* .h5 layout is not documented; ``python3 labels.py --dataset shanghaitech --inspect``
prints the structure. The loader supports (and reports which one it used):
  A) one dataset per video, named like the video ('01_0014', '01', '1', 'video_01', ...);
     videos absent from the file are treated as all-zero for that category;
  B) one 1-D array = concatenation over ALL test videos in sorted order;
  B2) one 1-D concatenated array + a lengths vector (len == #videos);
  C) a 2-D array [n_videos, max_T] (padded) in sorted order;
  D) one 1-D concatenated array over the subset of videos listed for the category in
     etiketler/c-shtech.json / c-avenue.json (if such a mapping exists).
Lengths are always asserted against the frame-level anomaly masks.
"""
import glob
import os
import re
import sys
from typing import Dict, List, Optional

import numpy as np

try:
    from . import common as C
except ImportError:
    import common as C

_ANOM_CACHE = {}  # type: Dict[tuple, np.ndarray]
_CAT_CACHE = {}  # type: Dict[tuple, Dict[str, np.ndarray]]
_VERBOSE = True


def _log(msg):
    if _VERBOSE:
        sys.stderr.write("[labels] %s\n" % msg)


# ---------------------------------------------------------------------------
# Roots
# ---------------------------------------------------------------------------
def _first_dir(cands):
    for c in cands:
        if os.path.isdir(c):
            return c
    return None


def sht_root():
    r = _first_dir([os.path.join(C.VERI, "shanghaitech"), os.path.join(C.VERI, "ShanghaiTech")])
    if r is None:
        raise IOError("ShanghaiTech root not found under %s" % C.VERI)
    return r


def ave_root():
    r = _first_dir([os.path.join(C.VERI, d) for d in
                    ("avenue", "Avenue", "Avenue Dataset", "Avenue_Dataset", "avenue/Avenue Dataset")])
    if r is None:
        raise IOError("Avenue root not found under %s" % C.VERI)
    return r


def ave_gt_dir():
    root = ave_root()
    cands = [os.path.join(root, "ground_truth_demo", "testing_label_mask"),
             os.path.join(C.VERI, "ground_truth_demo", "testing_label_mask"),
             os.path.join(C.VERI, "avenue", "ground_truth_demo", "testing_label_mask"),
             os.path.join(os.path.dirname(root), "ground_truth_demo", "testing_label_mask")]
    r = _first_dir(cands)
    if r is None:
        raise IOError("Avenue testing_label_mask not found (tried %s)" % cands)
    return r


def cat_label_dir(dataset):
    cfg = C.get_dataset_cfg(dataset)
    return os.path.join(C.ETIKET, cfg["cat_dir"])


# ---------------------------------------------------------------------------
# Video lists + anomaly masks
# ---------------------------------------------------------------------------
def list_videos(dataset):
    # type: (str) -> List[str]
    if dataset == "shanghaitech":
        d = os.path.join(sht_root(), "testing", "test_frame_mask")
        v = sorted(os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(d, "*.npy")))
        if not v:
            raise IOError("no masks in %s" % d)
        return v
    if dataset == "avenue":
        d = ave_gt_dir()
        nums = []
        for p in glob.glob(os.path.join(d, "*_label.mat")):
            m = re.match(r"^(\d+)_label\.mat$", os.path.basename(p))
            if m:
                nums.append(int(m.group(1)))
        if not nums:
            raise IOError("no *_label.mat in %s" % d)
        return ["%02d" % n for n in sorted(nums)]
    raise ValueError(dataset)


def load_anom(dataset, vid):
    # type: (str, str) -> np.ndarray
    key = (dataset, vid)
    if key in _ANOM_CACHE:
        return _ANOM_CACHE[key]
    if dataset == "shanghaitech":
        p = os.path.join(sht_root(), "testing", "test_frame_mask", vid + ".npy")
        a = (np.load(p).ravel() > 0).astype(np.int8)
    elif dataset == "avenue":
        a = _load_avenue_mat(vid)
    else:
        raise ValueError(dataset)
    _ANOM_CACHE[key] = a
    return a


def _load_avenue_mat(vid):
    from scipy.io import loadmat  # lazy
    d = ave_gt_dir()
    n = int(vid)
    for name in ("%s_label.mat" % vid, "%d_label.mat" % n, "%02d_label.mat" % n):
        p = os.path.join(d, name)
        if os.path.isfile(p):
            break
    else:
        raise IOError("Avenue label for %s not found in %s" % (vid, d))
    m = loadmat(p)
    if "volLabel" not in m:
        raise KeyError("volLabel not in %s (keys: %s)" % (p, [k for k in m if not k.startswith("__")]))
    vl = m["volLabel"]
    # MATLAB cell 1xT -> object array (1, T); each cell an HxW mask
    cells = vl.ravel() if vl.dtype == object else [vl[..., i] for i in range(vl.shape[-1])]
    return np.array([1 if np.asarray(c).sum() > 0 else 0 for c in cells], dtype=np.int8)


def sht_frame_count(vid):
    d = os.path.join(sht_root(), "testing", "frames", vid)
    return len([f for f in os.listdir(d) if f.lower().endswith((".jpg", ".jpeg", ".png"))])


# ---------------------------------------------------------------------------
# h5 inspection + robust category loader
# ---------------------------------------------------------------------------
def _h5_datasets(f):
    import h5py
    out = {}

    def visit(name, obj):
        if isinstance(obj, h5py.Dataset):
            out[name] = obj

    f.visititems(visit)
    return out


def inspect_h5(path, max_items=40):
    import h5py
    print("== %s" % path)
    with h5py.File(path, "r") as f:
        print("  root attrs:", dict(f.attrs))
        ds = _h5_datasets(f)
        print("  %d datasets" % len(ds))
        for i, (k, v) in enumerate(sorted(ds.items())):
            if i >= max_items:
                print("  ... (%d more)" % (len(ds) - max_items))
                break
            info = "  %-30s shape=%s dtype=%s" % (k, v.shape, v.dtype)
            try:
                arr = np.asarray(v[()])
                if arr.dtype.kind in "biuf" and arr.size:
                    info += " sum=%s min=%s max=%s uniq<=5=%s" % (
                        arr.sum(), arr.min(), arr.max(), np.unique(arr)[:5].tolist())
                elif arr.size:
                    info += " first=%r" % (arr.ravel()[:3].tolist(),)
            except Exception as e:  # noqa
                info += " (read error %s)" % e
            print(info)


def _norm_name(s):
    b = os.path.basename(str(s))
    b = os.path.splitext(b)[0]
    b = re.sub(r"^(video|vid|test|testing)[_\-]?", "", b, flags=re.I)
    return b.lower()


def _vid_keys(vid):
    keys = {vid.lower()}
    if re.match(r"^\d+$", vid):
        keys.add(str(int(vid)))
        keys.add("%02d" % int(vid))
    return keys


def _to_frame_vec(arr, T=None):
    a = np.asarray(arr)
    if a.dtype.kind not in "biuf":
        raise ValueError("non-numeric label array dtype %s" % a.dtype)
    a = np.squeeze(a)
    if a.ndim > 1:
        # frame-major masks [T, ...] or [..., T]: decide by T if known
        if T is not None and a.shape[-1] == T and a.shape[0] != T:
            a = np.moveaxis(a, -1, 0)
        a = a.reshape(a.shape[0], -1).max(1)
    return (a > 0).astype(np.int8)


def _subset_from_json(dataset, cat, vids):
    """Optional mapping category -> list of videos from c-shtech.json / c-avenue.json."""
    name = {"shanghaitech": "c-shtech.json", "avenue": "c-avenue.json"}.get(dataset)
    if not name:
        return None
    p = os.path.join(C.ETIKET, name)
    if not os.path.isfile(p):
        return None
    try:
        j = C.load_json(p)
    except Exception:  # noqa
        return None
    vset = {}
    for v in vids:
        for k in _vid_keys(v):
            vset[k] = v

    def find(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if str(k).lower() == cat.lower() and isinstance(v, (list, dict)):
                    items = list(v.keys()) if isinstance(v, dict) else v
                    hit = [vset.get(_norm_name(x)) for x in items if isinstance(x, str)]
                    if hit and all(h is not None for h in hit):
                        return hit
                r = find(v)
                if r:
                    return r
        return None

    return find(j)


def load_cat_file(path, vids, lengths, dataset=None, cat=None):
    # type: (str, List[str], Dict[str, int], Optional[str], Optional[str]) -> Dict[str, np.ndarray]
    import h5py
    total = sum(lengths[v] for v in vids)
    with h5py.File(path, "r") as f:
        ds = _h5_datasets(f)
        arrays = {k: np.asarray(v[()]) for k, v in ds.items()}
    # --- Layout A: dataset per video
    key2vid = {}
    for v in vids:
        for k in _vid_keys(v):
            key2vid[k] = v
    matched = {}
    for name, arr in arrays.items():
        v = key2vid.get(_norm_name(name))
        if v is not None:
            matched[v] = arr
    if matched and len(matched) >= max(1, len(arrays) // 2):
        out = {}
        for v in vids:
            if v in matched:
                vec = _to_frame_vec(matched[v], lengths[v])
                if vec.size != lengths[v]:
                    raise AssertionError("%s: %s has %d frames, mask has %d" % (path, v, vec.size, lengths[v]))
                out[v] = vec
            else:
                out[v] = np.zeros(lengths[v], np.int8)
        _log("%s: layout A (per-video datasets, %d/%d videos present)" % (
            os.path.basename(path), len(matched), len(vids)))
        return out
    num = {k: a for k, a in arrays.items() if a.dtype.kind in "biuf"}
    flat = {k: np.squeeze(a) for k, a in num.items()}
    # --- Layout B: one concatenated vector over all videos
    for k, a in flat.items():
        if a.ndim == 1 and a.size == total:
            out, s = {}, 0
            for v in vids:
                out[v] = (a[s:s + lengths[v]] > 0).astype(np.int8)
                s += lengths[v]
            _log("%s: layout B (concatenated '%s', %d frames)" % (os.path.basename(path), k, total))
            return out
    # --- Layout B2: concatenated + lengths vector
    len_vecs = [a for a in flat.values() if a.ndim == 1 and a.size == len(vids) and a.dtype.kind in "iu"]
    for lv in len_vecs:
        if int(lv.sum()) in [a.size for a in flat.values() if a.ndim == 1]:
            data = [a for a in flat.values() if a.ndim == 1 and a.size == int(lv.sum())][0]
            out, s = {}, 0
            for v, n in zip(vids, lv.tolist()):
                if n != lengths[v]:
                    raise AssertionError("%s: lengths vector %d != mask %d for %s" % (path, n, lengths[v], v))
                out[v] = (data[s:s + n] > 0).astype(np.int8)
                s += n
            _log("%s: layout B2 (concatenated + lengths)" % os.path.basename(path))
            return out
    # --- Layout C: 2-D [n_videos, max_T]
    for k, a in flat.items():
        if a.ndim == 2 and a.shape[0] == len(vids) and a.shape[1] >= max(lengths.values()):
            out = {v: (a[i, :lengths[v]] > 0).astype(np.int8) for i, v in enumerate(vids)}
            _log("%s: layout C (2-D padded '%s')" % (os.path.basename(path), k))
            return out
    # --- Layout D: concatenated over the category's video subset (from json mapping)
    if dataset and cat:
        sub = _subset_from_json(dataset, cat, vids)
        if sub:
            tot_sub = sum(lengths[v] for v in sub)
            for k, a in flat.items():
                if a.ndim == 1 and a.size == tot_sub:
                    out = {v: np.zeros(lengths[v], np.int8) for v in vids}
                    s = 0
                    for v in sub:
                        out[v] = (a[s:s + lengths[v]] > 0).astype(np.int8)
                        s += lengths[v]
                    _log("%s: layout D (subset of %d videos from json)" % (os.path.basename(path), len(sub)))
                    return out
    desc = ", ".join("%s%s" % (k, tuple(a.shape)) for k, a in arrays.items())
    raise ValueError("unrecognised h5 layout in %s: %s (total frames expected %d). "
                     "Run labels.py --inspect and extend load_cat_file()." % (path, desc, total))


def load_all_cats(dataset, strict=True):
    # type: (str, bool) -> Dict[str, Dict[str, np.ndarray]]
    """{cat: {vid: int8[T]}} for every category (cached)."""
    key = (dataset,)
    if key in _CAT_CACHE:
        return _CAT_CACHE[key]
    cfg = C.get_dataset_cfg(dataset)
    vids = list_videos(dataset)
    lengths = {v: int(load_anom(dataset, v).size) for v in vids}
    out = {}
    for cat in cfg["cats"]:
        p = os.path.join(cat_label_dir(dataset), "%s_%s_label.h5" % (cfg["cat_prefix"], cat))
        if not os.path.isfile(p):
            msg = "category file missing: %s" % p
            if strict:
                raise IOError(msg)
            _log(msg + " -> zeros")
            out[cat] = {v: np.zeros(lengths[v], np.int8) for v in vids}
            continue
        out[cat] = load_cat_file(p, vids, lengths, dataset, cat)
    _CAT_CACHE[key] = out
    return out


def load_labels(dataset, vid, strict_cats=True):
    # type: (str, str, bool) -> Dict
    cfg = C.get_dataset_cfg(dataset)
    anom = load_anom(dataset, vid)
    allc = load_all_cats(dataset, strict=strict_cats)
    K = len(cfg["cats"])
    cats = np.zeros((anom.size, K), np.int8)
    for k, c in enumerate(cfg["cats"]):
        v = allc[c].get(vid)
        if v is not None:
            if v.size != anom.size:
                raise AssertionError("%s/%s/%s: %d != %d" % (dataset, vid, c, v.size, anom.size))
            cats[:, k] = v
    n_out = int(np.sum((cats.sum(1) > 0) & (anom == 0)))
    if n_out:
        _log("%s %s: %d category-positive frames are normal in the frame mask" % (dataset, vid, n_out))
    return {"anom": anom, "cats": cats, "cat_names": list(cfg["cats"])}


def summary(dataset):
    cfg = C.get_dataset_cfg(dataset)
    vids = list_videos(dataset)
    tot = np.zeros(len(cfg["cats"]), np.int64)
    T_all = A_all = U_all = 0
    print("%-10s %6s %6s %6s  categories" % ("vid", "T", "anom", "uncat"))
    for v in vids:
        L = load_labels(dataset, v, strict_cats=False)
        T = L["anom"].size
        if dataset == "shanghaitech":
            try:
                nf = sht_frame_count(v)
                if nf != T:
                    print("  WARNING %s: %d frames on disk vs %d mask entries" % (v, nf, T))
            except OSError:
                pass
        cs = L["cats"].sum(0)
        tot += cs
        unc = int(np.sum((L["anom"] > 0) & (L["cats"].sum(1) == 0)))
        T_all += T
        A_all += int(L["anom"].sum())
        U_all += unc
        cl = ",".join("%s:%d" % (c, n) for c, n in zip(cfg["cats"], cs) if n)
        print("%-10s %6d %6d %6d  %s" % (v, T, int(L["anom"].sum()), unc, cl))
    print("TOTAL frames=%d anomalous=%d uncategorised_anomalous=%d" % (T_all, A_all, U_all))
    for c, n in zip(cfg["cats"], tot):
        print("  %-14s %7d frames" % (c, n))


def _main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="label loaders")
    ap.add_argument("--dataset", default="shanghaitech", choices=["shanghaitech", "avenue"])
    ap.add_argument("--inspect", action="store_true", help="print the structure of the C-* h5 files")
    ap.add_argument("--summary", action="store_true", help="per-video label summary")
    ap.add_argument("--vid", help="print labels of one video")
    a = ap.parse_args(argv)
    if a.inspect:
        files = sorted(glob.glob(os.path.join(cat_label_dir(a.dataset), "*.h5")))
        if not files:
            print("no h5 files in", cat_label_dir(a.dataset))
        for p in files:
            inspect_h5(p)
    if a.summary:
        summary(a.dataset)
    if a.vid:
        L = load_labels(a.dataset, a.vid, strict_cats=False)
        print("T=%d anom=%d" % (L["anom"].size, L["anom"].sum()))
        for k, c in enumerate(L["cat_names"]):
            print("  %-14s %d" % (c, L["cats"][:, k].sum()))
    if not (a.inspect or a.summary or a.vid):
        ap.print_help()


if __name__ == "__main__":
    _main(sys.argv[1:])
