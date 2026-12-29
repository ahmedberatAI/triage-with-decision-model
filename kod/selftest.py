# -*- coding: utf-8 -*-
"""Self-test on synthetic JSONL data (no DeepStream, no real dataset needed).

    cd ~/proje && python3 -m kod.selftest          # or:  cd ~/proje/kod && python3 selftest.py
    python3 selftest.py --keep                      # keep the temp dir for inspection

Synthetic videos (25 fps, 250 frames, 856x480 source), 6 variants each:
  normal   : two walking persons (~0.5 body heights/s)
  running  : walker + a person who runs (~3.5 bh/s) in frames 100-159        -> 'running'
  bicycle  : walker + rider/bicycle crossing in frames 100-199                -> 'bicycle'
  falling  : person walking, falls at frame 120 (aspect 2.6 -> 0.35), lies   -> 'falling'
  fighting : two close persons with fast opposite oscillation, frames 100-179 -> 'fighting'
Checks features, rules (incl. 'running rule fires on the fast track'), online == batch,
tuner, MLP training + temperature + JSON round trip, evaluate, wsp_harness, ds_dump.Decider
(without pyds), and label loaders (h5 / mat parts are skipped if h5py / scipy are missing).
Exit code 0 = all checks passed.
"""
import json
import os
import shutil
import sys
import tempfile
import time
import traceback

import numpy as np

try:
    from . import common as C
    from . import evaluate as E
    from . import features as F
    from . import labels as LB
    from . import mlp_np as M
    from . import rules as R
    from . import run_offline as RO
    from . import wsp_harness as WH
except ImportError:
    import common as C
    import evaluate as E
    import features as F
    import labels as LB
    import mlp_np as M
    import rules as R
    import run_offline as RO
    import wsp_harness as WH

FPS = 25.0
T = 250
W, H = 856, 480
HP = 90.0  # person box height [px]
CATS = C.CATS_SHT
KINDS = ["normal", "running", "bicycle", "falling", "fighting"]

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    print("[%s] %s %s" % ("PASS" if cond else "FAIL", name, detail))
    return bool(cond)


# ---------------------------------------------------------------------------
# Synthetic data
# ---------------------------------------------------------------------------
def synth_video(kind, seed):
    rng = np.random.RandomState(seed)
    frames = [{"f": i, "t": round(i / FPS, 6), "W": W, "H": H, "objs": [],
               "an": {"roi": {}, "lc": {}, "oc": {}, "dir": {}}} for i in range(T)]
    anom = np.zeros(T, np.int8)
    cats = np.zeros((T, len(CATS)), np.int8)
    jit = 1.0

    def add(i, oid, c, p, cx, cy, w, h):
        cx += rng.randn() * jit
        cy += rng.randn() * jit
        w = max(2.0, w + rng.randn() * jit)
        h = max(2.0, h + rng.randn() * jit)
        frames[i]["objs"].append({"id": oid, "c": c, "p": round(float(p), 3),
                                  "x": round(cx - w / 2, 1), "y": round(cy - h / 2, 1),
                                  "w": round(w, 1), "h": round(h, 1)})

    def walker(oid, x0, y0, direction, speed_bh=0.5, frames_rng=range(T)):
        x = x0
        vx = direction * speed_bh * HP
        for i in frames_rng:
            x += vx / FPS
            if x < 40 or x > W - 40:
                vx = -vx
                x = min(max(x, 40), W - 40)
            add(i, oid, 0, 0.85 + 0.1 * rng.rand(), x, y0, HP / 2.6, HP)

    def label(a, b, cat):
        anom[a:b + 1] = 1
        cats[a:b + 1, CATS.index(cat)] = 1

    walker(1, rng.uniform(150, 700), rng.uniform(320, 400), rng.choice([-1, 1]),
           rng.uniform(0.35, 0.65))
    if kind == "normal":
        walker(2, rng.uniform(150, 700), rng.uniform(200, 300), rng.choice([-1, 1]),
               rng.uniform(0.35, 0.65))
    elif kind == "running":
        x, y = 50.0, rng.uniform(180, 260)
        run_bh = rng.uniform(3.2, 3.8)
        for i in range(T):
            v = run_bh if 100 <= i < 160 else 0.15
            if i < 100:
                x = 50.0 + 0.15 * HP * i / FPS
            else:
                x += v * HP / FPS
            x = min(x, W - 30)
            add(i, 3, 0, 0.9, x, y, HP / 2.6, HP)
        label(100, 159, "running")
    elif kind == "bicycle":
        y = rng.uniform(180, 260)
        for i in range(100, 200):
            x = 40 + (i - 100) * 1.6 * HP / FPS * 0.5
            add(i, 4, 0, 0.8, x, y - 20, HP / 2.2, HP * 0.9)
            add(i, 5, 1, rng.uniform(0.6, 0.9), x, y + 20, 70, 50)
        label(100, 199, "bicycle")
    elif kind == "falling":
        x, y = rng.uniform(200, 600), rng.uniform(200, 260)
        for i in range(T):
            if i < 120:
                x += 0.5 * HP / FPS
                w, h, cy = HP / 2.6, HP, y
            else:
                a = min(1.0, (i - 120) / 10.0)
                h = HP * (1 - a) + 32 * a
                w = HP / 2.6 * (1 - a) + 90 * a
                cy = y + (HP - h) / 2
            add(i, 6, 0, 0.8, x, cy, w, h)
        label(120, T - 1, "falling")
    elif kind == "fighting":
        bx, y = rng.uniform(250, 600), rng.uniform(200, 260)
        for i in range(60, 200):
            ph = 2 * np.pi * 2.0 * i / FPS
            amp = 15.0 if 100 <= i < 180 else 0.0
            add(i, 7, 0, 0.85, bx - 22 + amp * np.sin(ph), y, HP / 2.6, HP)
            add(i, 8, 0, 0.85, bx + 22 - amp * np.sin(ph), y, HP / 2.6, HP)
        label(100, 179, "fighting")
    return frames, {"anom": anom, "cats": cats, "cat_names": list(CATS)}


def make_dataset(root):
    dumps = C.ensure_dir(os.path.join(root, "dumps"))
    labels = {}
    seed = 0
    for kind in KINDS:
        for v in range(6):
            vid = "%s_%d" % (kind, v)
            frames, L = synth_video(kind, 1000 + seed)
            seed += 1
            with open(os.path.join(dumps, vid + ".jsonl"), "w") as f:
                for fr in frames:
                    f.write(json.dumps(fr, separators=(",", ":")) + "\n")
            labels[vid] = L
    return dumps, labels


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------
def test_evaluate():
    rng = np.random.RandomState(0)
    y = rng.rand(2000) < 0.3
    s = y * 0.5 + rng.rand(2000) + (rng.rand(2000) < 0.1) * 0.0
    s = np.round(s, 2)  # ties
    a = E.auc(y, s)
    try:
        from sklearn.metrics import roc_auc_score
        check("evaluate.auc == sklearn", abs(a - roc_auc_score(y, s)) < 1e-9, "%.6f" % a)
    except ImportError:
        check("evaluate.auc sane", 0.5 < a < 1.0, "%.4f" % a)
    # hand-made event example: 2 events, alert hits first only, one false alarm
    ya = np.zeros(100, np.int8)
    ya[10:20] = 1
    ya[60:70] = 1
    sc = np.zeros(100)
    sc[8:12] = 1.0     # starts 2 frames before event 1 (within 0.5 s tolerance at 25 fps)
    sc[40:45] = 1.0    # false alarm
    vids = np.array(["v"] * 100)
    em = E.event_metrics(ya, sc, vids, 0.5, 25.0, 0.5)
    check("event metrics (recall=0.5, precision=0.5, FA=1)",
          abs(em["event_recall"] - 0.5) < 1e-9 and abs(em["event_precision"] - 0.5) < 1e-9
          and em["false_alarms"] == 1, str({k: em[k] for k in ("event_recall", "event_precision", "false_alarms")}))
    e = E.ece(y, np.clip(s / 1.5, 0, 1))
    check("ECE in [0,1]", 0 <= e <= 1, "%.4f" % e)
    bf = E.best_f1(y, s)
    check("best_f1 sane", 0.4 < bf["f1"] <= 1.0, "%.3f" % bf["f1"])


def test_features(dumps, labels):
    fr = F.load_jsonl(os.path.join(dumps, "running_0.jsonl"))
    X = F.compute_features(fr, fps=FPS)
    check("features shape", X.shape == (T, F.D), str(X.shape))
    check("features finite", bool(np.all(np.isfinite(X))))
    Xp = F.compute_features(fr[:120], fps=FPS)
    check("features causal (prefix identical)", np.allclose(Xp, X[:120]))
    sp = X[:, F.fidx("spd_person_max")]
    run_med = float(np.median(sp[125:160]))
    walk_med = float(np.median(sp[30:95]))
    check("running: spd_person_max high during run", run_med > 2.5, "run=%.2f walk=%.2f" % (run_med, walk_med))
    check("running: spd_person_max low while walking", walk_med < 1.2)

    Xf = F.compute_features(F.load_jsonl(os.path.join(dumps, "falling_0.jsonl")), fps=FPS)
    dr = Xf[:, F.fidx("aspect_drop_max")]
    check("falling: aspect_drop_max > 0.5 after fall", dr[125:170].max() > 0.5,
          "fall=%.2f pre=%.2f" % (dr[125:170].max(), dr[20:110].max()))
    check("falling: aspect_drop_max < 0.3 before fall", dr[20:110].max() < 0.3)
    check("falling: aspect_min small when lying", Xf[140:, F.fidx("aspect_min")].min() < 0.8)

    Xg = F.compute_features(F.load_jsonl(os.path.join(dumps, "fighting_0.jsonl")), fps=FPS)
    d = Xg[:, F.fidx("pp_dist_min")]
    rv = Xg[:, F.fidx("close_pair_relspd")]
    check("fighting: close pair distance < 1 body height", np.median(d[110:175]) < 1.0,
          "dist=%.2f" % np.median(d[110:175]))
    check("fighting: relative speed high vs. calm", np.median(rv[110:175]) > 2 * np.median(rv[70:98]) + 0.5,
          "fight=%.2f calm=%.2f" % (np.median(rv[110:175]), np.median(rv[70:98])))
    Xb = F.compute_features(F.load_jsonl(os.path.join(dumps, "bicycle_0.jsonl")), fps=FPS)
    check("bicycle: conf_bicycle present", Xb[110:190, F.fidx("conf_bicycle")].min() > 0.5)

    # normaliser round trip
    nz = F.Normalizer().fit(X)
    nz2 = F.Normalizer.from_dict(json.loads(json.dumps(nz.to_dict())))
    check("normalizer JSON round trip", np.allclose(nz.transform(X), nz2.transform(X)))
    return X


def test_rules(dumps):
    params = R.default_params(CATS)
    fr = F.load_jsonl(os.path.join(dumps, "running_0.jsonl"))
    X = F.compute_features(fr, fps=FPS)
    vids = np.array(["running_0"] * len(X))
    S = R.rule_scores(X, F.FEATURE_NAMES, params, CATS, vids)
    k = CATS.index("running")
    fire_run = float(np.mean(S[115:160, k] >= 0.5))
    fire_walk = float(np.mean(S[0:95, k] >= 0.5))
    check("running rule fires on the fast track", fire_run > 0.8, "frac=%.2f" % fire_run)
    check("running rule quiet on walking", fire_walk < 0.05, "frac=%.2f" % fire_walk)
    # online == batch
    rs = R.RuleState(params, CATS)
    So = np.stack([rs.step(x) for x in X], 0)
    check("rules online == batch", np.allclose(So, S, atol=1e-6))
    # run_length resets at video boundary
    rl = R.run_length(np.array([1, 1, 1, 1, 1], bool), np.array([0, 3]))
    check("run_length resets per video", rl.tolist() == [1, 2, 3, 1, 2], str(rl.tolist()))


def test_labels(tmp):
    # Avenue .mat loader
    try:
        from scipy.io import savemat
        have_scipy = True
    except ImportError:
        have_scipy = False
    old = C.VERI
    try:
        C.VERI = os.path.join(tmp, "veri")
        if have_scipy:
            d = C.ensure_dir(os.path.join(C.VERI, "avenue", "ground_truth_demo", "testing_label_mask"))
            cells = np.empty((1, 6), dtype=object)
            for i in range(6):
                m = np.zeros((4, 5), np.uint8)
                if i in (2, 3):
                    m[1, 1] = 1
                cells[0, i] = m
            savemat(os.path.join(d, "1_label.mat"), {"volLabel": cells})
            LB._ANOM_CACHE.clear()
            a = LB.load_anom("avenue", "01")
            check("labels: avenue volLabel loader", a.tolist() == [0, 0, 1, 1, 0, 0], str(a.tolist()))
            check("labels: avenue list_videos", LB.list_videos("avenue") == ["01"])
        else:
            print("[SKIP] scipy missing: avenue .mat loader not tested")
        try:
            import h5py
        except ImportError:
            print("[SKIP] h5py missing: C-ShT h5 loader not tested (runs on the device)")
            return
        vids = ["01_0014", "01_0015"]
        lengths = {"01_0014": 5, "01_0015": 4}
        p = os.path.join(tmp, "a.h5")
        with h5py.File(p, "w") as f:
            f["01_0014"] = np.array([0, 1, 1, 0, 0])
            f["01_0015"] = np.array([0, 0, 0, 1])
        LB._VERBOSE = False
        out = LB.load_cat_file(p, vids, lengths)
        check("labels: h5 layout A", out["01_0014"].tolist() == [0, 1, 1, 0, 0] and out["01_0015"].tolist() == [0, 0, 0, 1])
        p = os.path.join(tmp, "b.h5")
        with h5py.File(p, "w") as f:
            f["label"] = np.array([0, 1, 1, 0, 0, 0, 0, 0, 1])
        out = LB.load_cat_file(p, vids, lengths)
        check("labels: h5 layout B (concatenated)", out["01_0015"].tolist() == [0, 0, 0, 1])
        p = os.path.join(tmp, "c.h5")
        with h5py.File(p, "w") as f:
            f["label"] = np.array([0, 1, 1, 0, 0, 0, 0, 0, 1, 1])
        try:
            LB.load_cat_file(p, vids, lengths)
            check("labels: wrong length rejected", False)
        except ValueError:
            check("labels: wrong length rejected", True)
        # full ShanghaiTech path with npy masks + per-video h5
        mdir = C.ensure_dir(os.path.join(C.VERI, "shanghaitech", "testing", "test_frame_mask"))
        np.save(os.path.join(mdir, "01_0014.npy"), np.array([0, 1, 1, 0, 0]))
        np.save(os.path.join(mdir, "01_0015.npy"), np.array([0, 0, 0, 1]))
        old_et = C.ETIKET
        C.ETIKET = os.path.join(C.VERI, "etiketler")
        cdir = C.ensure_dir(os.path.join(C.ETIKET, "c-shtech_labels"))
        for c in CATS:
            with h5py.File(os.path.join(cdir, "shtech_%s_label.h5" % c), "w") as f:
                f["01_0014"] = np.array([0, 1, 1, 0, 0]) if c == "running" else np.zeros(5)
                f["01_0015"] = np.array([0, 0, 0, 1]) if c == "falling" else np.zeros(4)
        LB._ANOM_CACHE.clear()
        LB._CAT_CACHE.clear()
        L = LB.load_labels("shanghaitech", "01_0014")
        check("labels: load_labels shanghaitech", L["cats"][:, CATS.index("running")].tolist() == [0, 1, 1, 0, 0]
              and L["cats"].shape == (5, 11))
        C.ETIKET = old_et
    finally:
        C.VERI = old
        LB._ANOM_CACHE.clear()
        LB._CAT_CACHE.clear()
        LB._VERBOSE = True


def test_pipeline(tmp, dumps, labels):
    cache = os.path.join(tmp, "cache")
    out = os.path.join(tmp, "out")
    splits = os.path.join(tmp, "splits_synthetic.json")
    summ = RO.build_cache("synthetic", dumps, cache, splits, label_fn=lambda v: labels[v], fps=FPS, jobs=1)
    sp = C.load_json(splits)
    check("splits cover all videos once", sorted(sp["train"] + sp["val"] + sp["test"]) == sorted(labels))
    check("split sizes ~50/20/30", (len(sp["train"]), len(sp["val"]), len(sp["test"])) in
          [(15, 6, 9), (15, 5, 10), (16, 5, 9), (14, 6, 10), (15, 7, 8), (16, 6, 8), (14, 7, 9)],
          str((len(sp["train"]), len(sp["val"]), len(sp["test"]))))
    for kind in KINDS[1:]:
        ok = all(any(v.startswith(kind) for v in sp[s]) for s in ("train", "val", "test"))
        check("split stratified: %s in every split" % kind, ok)
    # same split file -> same result (deterministic)
    sp2 = RO.make_splits({v: labels[v]["cats"].sum(0) for v in labels}, CATS, seed=0)
    check("splits deterministic", all(sp2[s] == sp[s] for s in ("train", "val", "test")))

    # rules: defaults and tuned
    t0 = time.time()
    p = RO.tune_rules("synthetic", cache, os.path.join(out, "rules_best.json"))
    check("rule tuner runs (<60 s)", time.time() - t0 < 60, "%.1fs" % (time.time() - t0))
    rd = RO.eval_arm("synthetic", "rules", "test", cache, out, params_path=None, n_boot=50)
    rt = RO.eval_arm("synthetic", "rules", "test", cache, out,
                     params_path=os.path.join(out, "rules_best.json"), n_boot=50)
    check("rules (default) test AUC > 0.85", rd["auc_overall"] > 0.85, "%.3f" % rd["auc_overall"])
    check("rules (tuned) test AUC > 0.85", rt["auc_overall"] > 0.85, "%.3f" % rt["auc_overall"])
    check("rules (tuned) running AUC > 0.9", rt["auc_cat"]["running"] > 0.9, "%.3f" % rt["auc_cat"]["running"])
    check("eval JSON + MD written", os.path.isfile(os.path.join(out, "rules_rules_best_test.json"))
          and os.path.isfile(os.path.join(out, "rules_rules_best_test.md")))
    check("bootstrap CI present", "ci95" in rt and len(rt["ci95"]["auc_overall"]) == 2)

    # MLP (arm G)
    t0 = time.time()
    m, wpath = RO.train_mlp("synthetic", cache, os.path.join(out, "mlp_G_s0.json"), seed=0, verbose=False)
    check("MLP training (<120 s)", time.time() - t0 < 120, "%.1fs" % (time.time() - t0))
    check("MLP param count", m.n_params() == F.D * 16 + 16 + 16 * 12 + 12, str(m.n_params()))
    check("MLP temperature > 0", m.T > 0, "T=%.3f" % m.T)
    rm = RO.eval_arm("synthetic", "mlp", "test", cache, out, weights_path=wpath, n_boot=50, ema=0.5)
    check("MLP test AUC > 0.85", rm["auc_overall"] > 0.85, "%.3f" % rm["auc_overall"])
    check("MLP ECE finite", np.isfinite(rm["ece"]), "%.3f" % rm["ece"])
    m2 = M.MLP.load(wpath)
    te = RO.load_split(cache, "test")
    check("MLP JSON round trip", np.allclose(m.forward(te["X"]), m2.forward(te["X"])))
    # seed determinism
    m3, _ = RO.train_mlp("synthetic", cache, os.path.join(out, "mlp_G_s0b.json"), seed=0, verbose=False)
    check("MLP training deterministic", np.allclose(m.W1, m3.W1) and np.isclose(m.T, m3.T))

    # weights validation / clamp
    d = m.to_dict()
    d["W1"][0][0] = 99.0
    _, rep = M.validate_weights(d, D=F.D, K1=12, H=16)
    check("validate: clamp reported", rep["ok"] and rep["clamped"] == 1)
    d["W2"] = [[0.0] * 3]
    _, rep = M.validate_weights(d, D=F.D, K1=12, H=16)
    check("validate: bad shape rejected", not rep["ok"])

    # WSP harness
    tpl = os.path.join(out, "w_template.json")
    WH.template(tpl, "synthetic", cache)
    r = WH.score(tpl, "val", "synthetic", cache, quiet=True)
    check("wsp: template scores (AUC 0.5 for zero weights)", r["validation"]["ok"] and
          abs(r["metrics"]["auc_overall"] - 0.5) < 1e-6)
    t0 = time.time()
    rep_path = os.path.join(out, "wsp_report.json")
    r = WH.score(wpath, "val", "synthetic", cache, report_json=rep_path)
    check("wsp: score G weights on val (<5 s)", time.time() - t0 < 5, "%.2fs" % (time.time() - t0))
    check("wsp: feedback lists", len(r["feedback"]["false_positives"]) > 0 and
          len(r["feedback"]["false_negatives"]) > 0 and os.path.isfile(rep_path))
    check("wsp: confusion matrix shape", np.array(r["confusion"]["matrix"]).shape == (13, 12))
    try:
        WH.score(wpath, "test", "synthetic", cache, quiet=True)
        check("wsp: test split refused without --final", False)
    except SystemExit:
        check("wsp: test split refused without --final", True)
    r = WH.score(wpath, "test", "synthetic", cache, final=True, quiet=True)
    check("wsp: test allowed with --final", r["validation"]["ok"])
    info = WH.describe("synthetic", cache, quiet=True)
    check("wsp: describe", len(info["features"]) == F.D and "running" in info["features"][0]["groups"])
    code = WH._main(["score", tpl, "--split", "train", "--dataset", "synthetic", "--cache-dir", cache])
    check("wsp: CLI score exit code 0", code == 0)

    # ds_dump.Decider without pyds (online decision layer)
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import ds_dump as DD
        fr = F.load_jsonl(os.path.join(dumps, "running_0.jsonl"))
        dec = DD.Decider("rules", FPS, "synthetic", params_path=os.path.join(out, "rules_best.json"))
        outs = [dec.step(f) for f in fr]
        S = R.rule_scores(F.compute_features(fr, FPS), F.FEATURE_NAMES, C.load_json(os.path.join(out, "rules_best.json")),
                          CATS, np.array(["x"] * len(fr)))
        check("ds_dump.Decider(rules) == offline rules",
              np.allclose([o["score"] for o in outs], S.max(1), atol=1e-4))
        decm = DD.Decider("mlp", FPS, "synthetic", weights_path=wpath)
        outs = [decm.step(f) for f in fr]
        lat = float(np.mean([o["lat_ms"] for o in outs]))
        check("ds_dump.Decider(mlp) runs", np.isfinite(lat), "mean lat %.3f ms (feature+decision)" % lat)
        srcs = DD.collect_sources([dumps])
        check("ds_dump.collect_sources (no videos in dumps dir)", srcs == [])
    except Exception as e:  # noqa
        traceback.print_exc()
        check("ds_dump importable without pyds", False, repr(e))


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args(argv)
    tmp = tempfile.mkdtemp(prefix="kod_selftest_")
    print("temp dir:", tmp)
    try:
        test_evaluate()
        dumps, labels = make_dataset(tmp)
        test_features(dumps, labels)
        test_rules(dumps)
        test_labels(tmp)
        test_pipeline(tmp, dumps, labels)
    except Exception as e:  # noqa
        traceback.print_exc()
        check("no exception", False, repr(e))
    finally:
        if not a.keep:
            shutil.rmtree(tmp, ignore_errors=True)
    n_fail = sum(1 for _, ok, _ in RESULTS if not ok)
    print("\n%d checks, %d failed" % (len(RESULTS), n_fail))
    for n, ok, d in RESULTS:
        if not ok:
            print("  FAILED:", n, d)
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
