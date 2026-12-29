#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DeepStream 6.3 dump app: YOLO11s (nvinfer) -> NvDCF (nvtracker) -> nvdsanalytics.

Per input (video file or directory of frames), one pipeline:
  video : uridecodebin(file://) -> nvvideoconvert -> caps(NVMM,NV12) -> nvstreammux -> ...
  frames: multifilesrc(symlinked %06d.<ext>) -> jpegparse -> jpegdec -> videoconvert ->
          nvvideoconvert -> caps(NVMM,NV12) -> nvstreammux -> ...
  ... -> nvinfer(pgie) -> nvtracker -> nvdsanalytics -> fakesink(sync=0)
The probe on the nvdsanalytics src pad writes one JSON line per frame to <out>/<stem>.jsonl:
  {"f","t","wt","W","H","objs":[{"id","c","p","x","y","w","h"}],
   "an":{"roi":{},"lc":{},"oc":{},"dir":{}}, ["dec":{"score","cat","lat_ms"}]}
Coordinates are in SOURCE pixel space (streammux output is scaled back; streammux keeps
enable-padding=0, i.e. plain per-axis stretch, so the inverse is a per-axis scale).
'id' is -1 for untracked objects. 'wt' = time.perf_counter() at the probe, relative to
pipeline start (for FPS). A <stem>.meta.json is written per input.

Only this module needs pyds / gi; they are imported lazily in main().

PYDS ASSUMPTIONS (verify on device, all guarded by try/except):
  * pyds.gst_buffer_get_nvds_batch_meta(hash(buf)); NvDsFrameMeta.cast / NvDsObjectMeta.cast /
    NvDsUserMeta.cast; list iteration via .data / .next (StopIteration at the end)
  * NvDsFrameMeta: frame_num, buf_pts (ns), source_frame_width/height, obj_meta_list,
    frame_user_meta_list
  * NvDsObjectMeta: object_id, class_id, confidence, rect_params.{left,top,width,height},
    obj_user_meta_list
  * pyds.nvds_get_user_meta_type("NVIDIA.DSANALYTICSFRAME.USER_META" / "NVIDIA.DSANALYTICSOBJ.USER_META")
  * NvDsAnalyticsFrameMeta: objInROIcnt, objLCCumCnt, ocStatus (dict-like)
  * NvDsAnalyticsObjInfo: dirStatus (str)
"""
import argparse
import glob
import json
import os
import re
import shutil
import sys
import tempfile
import time
from typing import Dict, List, Optional, Tuple

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import numpy as np  # noqa: E402

import common as C  # noqa: E402
import features as F  # noqa: E402

DS_ROOT = os.environ.get("DS", "/opt/nvidia/deepstream/deepstream-6.3")  # ds_ortam.sh: ev dizinindeki kurulum
_PIN = os.path.join(_HERE, "configs", "tracker_nvdcf.yml")  # DS 6.3 ornek ayarinin degistirilmemis kopyasi
SYS_TRACKER_YML = _PIN if os.path.isfile(_PIN) else DS_ROOT + "/samples/configs/deepstream-app/config_tracker_NvDCF_perf.yml"
TRACKER_LIB = DS_ROOT + "/lib/libnvds_nvmultiobjecttracker.so"
VIDEO_EXT = (".avi", ".mp4", ".mkv", ".mov", ".m4v", ".mpg", ".mpeg", ".ts", ".webm", ".h264")
IMG_EXT = (".jpg", ".jpeg", ".png")
UNTRACKED = 0xFFFFFFFFFFFFFFFF
CLOCK_NONE = 0xFFFFFFFFFFFFFFFF


# ---------------------------------------------------------------------------
# Source collection
# ---------------------------------------------------------------------------
def _is_frame_dir(d):
    try:
        return any(f.lower().endswith(IMG_EXT) for f in os.listdir(d))
    except OSError:
        return False


def collect_sources(specs):
    # type: (List[str]) -> List[Tuple[str, str, str]]
    """-> [(stem, kind('video'|'frames'), abs_path)]. A spec may be a .txt list, a glob,
    a video file, a frame directory, or a directory containing videos / frame dirs."""
    out = []
    for spec in specs:
        spec = os.path.expanduser(spec)
        if os.path.isfile(spec) and spec.lower().endswith(".txt"):
            with open(spec) as f:
                lines = [l.strip() for l in f if l.strip() and not l.startswith("#")]
            out += collect_sources(lines)
            continue
        if any(ch in spec for ch in "*?["):
            out += collect_sources(sorted(glob.glob(spec)))
            continue
        if os.path.isfile(spec) and spec.lower().endswith(VIDEO_EXT):
            out.append((os.path.splitext(os.path.basename(spec))[0], "video", os.path.abspath(spec)))
        elif os.path.isdir(spec):
            if _is_frame_dir(spec):
                out.append((os.path.basename(os.path.normpath(spec)), "frames", os.path.abspath(spec)))
            else:
                for e in sorted(os.listdir(spec)):
                    p = os.path.join(spec, e)
                    if (os.path.isfile(p) and e.lower().endswith(VIDEO_EXT)) or (
                            os.path.isdir(p) and _is_frame_dir(p)):
                        out += collect_sources([p])
        else:
            sys.stderr.write("[ds_dump] skip unknown source %s\n" % spec)
    seen, uniq = set(), []
    for s in out:
        if s[0] in seen:
            sys.stderr.write("[ds_dump] WARNING duplicate stem %s (%s) skipped\n" % (s[0], s[2]))
            continue
        seen.add(s[0])
        uniq.append(s)
    return uniq


def _num_key(name):
    m = re.findall(r"\d+", name)
    return (int(m[-1]) if m else -1, name)


def make_frame_links(d, max_frames=None):
    # type: (str, Optional[int]) -> Tuple[str, str, int, str]
    """Symlink the (numerically sorted) frames of d into a temp dir as %06d.<ext>, so that
    multifilesrc sees a contiguous sequence; frame index == position in the sorted list
    (== label index). Returns (tmpdir, location pattern, n, ext)."""
    files = sorted([f for f in os.listdir(d) if f.lower().endswith(IMG_EXT)], key=_num_key)
    exts = set(os.path.splitext(f)[1].lower() for f in files)
    if len(exts) != 1:
        raise ValueError("mixed image extensions in %s: %s" % (d, exts))
    ext = exts.pop()
    if max_frames:
        files = files[:max_frames]
    tmp = tempfile.mkdtemp(prefix="dsdump_")
    for i, f in enumerate(files):
        os.symlink(os.path.join(d, f), os.path.join(tmp, "%06d%s" % (i, ext)))
    return tmp, os.path.join(tmp, "%06d" + ext), len(files), ext


# ---------------------------------------------------------------------------
# Online decision layer (optional)
# ---------------------------------------------------------------------------
class Decider(object):
    def __init__(self, mode, fps, dataset, params_path=None, weights_path=None, ema=None):
        self.mode = mode
        self.fx = F.FeatureExtractor(fps=fps)
        self.cats = C.get_dataset_cfg(dataset)["cats"]
        self.ema = ema
        self.acc = None
        if mode == "rules":
            import rules as R
            params = C.load_json(params_path) if params_path else R.default_params(self.cats)
            self.rs = R.RuleState(params, self.cats)
        elif mode == "mlp":
            import mlp_np as M
            if not weights_path:
                raise ValueError("--weights required for --decision mlp")
            self.model = M.MLP.load(weights_path)
            if self.model.normalizer is None:
                raise ValueError("weights JSON must contain a 'normalizer'")
        else:
            raise ValueError(mode)

    def step(self, rec):
        t0 = time.perf_counter()
        x = self.fx.update(rec)
        if self.mode == "rules":
            s = self.rs.step(x)
            score = float(s.max()) if s.size else 0.0
            cat = int(s.argmax()) + 1 if score >= 0.5 else 0
        else:
            p = self.model.forward(x[None, :])[0]
            if self.ema:
                self.acc = p if self.acc is None else self.ema * p + (1 - self.ema) * self.acc
                p = self.acc
            score = float(1.0 - p[0])
            cat = int(np.argmax(p))
        return {"score": round(score, 5), "cat": cat,
                "lat_ms": round((time.perf_counter() - t0) * 1000.0, 3)}


# ---------------------------------------------------------------------------
# Probe context
# ---------------------------------------------------------------------------
class DumpCtx(object):
    def __init__(self, pyds, stem, kind, out_path, mux_w, mux_h, fps, decider=None,
                 src_wh=(None, None), max_frames=None):
        self.pyds = pyds
        self.stem = stem
        self.kind = kind
        self.fh = open(out_path, "w")
        self.mux_w, self.mux_h = float(mux_w), float(mux_h)
        self.fps = float(fps)
        self.decider = decider
        self.src_w, self.src_h = src_wh
        self.n = 0
        self.t_start = None
        self.t_first = None
        self.t_last = None
        self.errors = {}
        self.max_frames = max_frames
        self.eos_sent = False
        self.on_limit = None
        self.baz = None  # canli kip: kameranin sifir ani (en erken "giris - PTS"); gecikme buradan olculur
        try:
            self.mt_frame = pyds.nvds_get_user_meta_type("NVIDIA.DSANALYTICSFRAME.USER_META")
            self.mt_obj = pyds.nvds_get_user_meta_type("NVIDIA.DSANALYTICSOBJ.USER_META")
        except Exception as e:  # noqa
            self._err("meta_type", e)
            self.mt_frame = self.mt_obj = None

    def _err(self, key, e):
        if key not in self.errors:
            sys.stderr.write("[ds_dump] WARNING %s: %r (reported once)\n" % (key, e))
            self.errors[key] = repr(e)

    def close(self):
        try:
            self.fh.close()
        except Exception:  # noqa
            pass

    # ---- meta walkers --------------------------------------------------------
    def _iter(self, lst, caster):
        while lst is not None:
            try:
                item = caster(lst.data)
            except StopIteration:
                break
            except Exception as e:  # noqa
                self._err("cast", e)
                break
            yield item
            try:
                lst = lst.next
            except StopIteration:
                break

    def frame_record(self, fm, t_wall):
        pyds = self.pyds
        rec = {}
        try:
            f = int(fm.frame_num)
        except Exception as e:  # noqa
            self._err("frame_num", e)
            f = self.n
        rec["f"] = f
        t = None
        if self.kind == "video":
            try:
                pts = int(fm.buf_pts)
                if 0 <= pts < CLOCK_NONE:
                    t = pts / 1e9
            except Exception as e:  # noqa
                self._err("buf_pts", e)
        if t is None:
            t = f / self.fps
        rec["t"] = round(t, 6)
        rec["wt"] = round(t_wall - (self.t_start or t_wall), 6)
        W = H = None
        try:
            W, H = int(fm.source_frame_width), int(fm.source_frame_height)
            if W <= 0 or H <= 0:
                W = H = None
        except Exception as e:  # noqa
            self._err("source_frame_wh", e)
        W = W or self.src_w or int(self.mux_w)
        H = H or self.src_h or int(self.mux_h)
        rec["W"], rec["H"] = W, H
        sx, sy = W / self.mux_w, H / self.mux_h
        objs = []
        dirs = {}
        for om in self._iter(fm.obj_meta_list, pyds.NvDsObjectMeta.cast):
            try:
                r = om.rect_params
                oid = int(om.object_id)
                o = {"id": -1 if oid >= UNTRACKED or oid < 0 else oid, "c": int(om.class_id),
                     "p": round(float(om.confidence), 4),
                     "x": round(r.left * sx, 1), "y": round(r.top * sy, 1),
                     "w": round(r.width * sx, 1), "h": round(r.height * sy, 1)}
                objs.append(o)
            except Exception as e:  # noqa
                self._err("obj_meta", e)
                continue
            if self.mt_obj is None:
                continue
            try:
                for um in self._iter(om.obj_user_meta_list, pyds.NvDsUserMeta.cast):
                    if um.base_meta.meta_type == self.mt_obj:
                        info = pyds.NvDsAnalyticsObjInfo.cast(um.user_meta_data)
                        ds_ = str(info.dirStatus) if info.dirStatus else ""
                        if ds_:
                            dirs[str(o["id"])] = ds_
            except Exception as e:  # noqa
                self._err("obj_analytics", e)
        rec["objs"] = objs
        an = {"roi": {}, "lc": {}, "oc": {}, "dir": dirs}
        if self.mt_frame is not None:
            try:
                for um in self._iter(fm.frame_user_meta_list, pyds.NvDsUserMeta.cast):
                    if um.base_meta.meta_type == self.mt_frame:
                        am = pyds.NvDsAnalyticsFrameMeta.cast(um.user_meta_data)
                        for key, attr, conv in (("roi", "objInROIcnt", int), ("lc", "objLCCumCnt", int),
                                                ("oc", "ocStatus", bool)):
                            try:
                                an[key] = {str(k): conv(v) for k, v in dict(getattr(am, attr)).items()}
                            except Exception as e:  # noqa
                                self._err("frame_analytics_" + attr, e)
            except Exception as e:  # noqa
                self._err("frame_analytics", e)
        rec["an"] = an
        return rec

    def on_buffer(self, buf, t_wall):
        pyds = self.pyds
        try:
            batch_meta = pyds.gst_buffer_get_nvds_batch_meta(hash(buf))
        except Exception as e:  # noqa
            self._err("batch_meta", e)
            return
        if batch_meta is None:
            return
        for fm in self._iter(batch_meta.frame_meta_list, pyds.NvDsFrameMeta.cast):
            rec = self.frame_record(fm, t_wall)
            if self.baz is not None:  # karenin kamerada olusma anindan iz cikisina; hat geride kalirsa bu sure buyur
                rec["pl_ms"] = round((t_wall - self.baz - int(fm.buf_pts) / 1e9) * 1000.0, 2)
            if self.decider is not None:
                try:
                    rec["dec"] = self.decider.step(rec)
                except Exception as e:  # noqa
                    self._err("decision", e)
            self.fh.write(json.dumps(rec, separators=(",", ":")) + "\n")
            self.n += 1
            if self.t_first is None:
                self.t_first = t_wall
            self.t_last = t_wall
            if self.max_frames and self.n >= self.max_frames and not self.eos_sent and self.on_limit:
                self.eos_sent = True
                self.on_limit()


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------
def _make(Gst, factory, name, props=None):
    el = Gst.ElementFactory.make(factory, name)
    if el is None:
        raise RuntimeError("could not create element %s (%s)" % (factory, name))
    for k, v in (props or {}).items():
        try:
            el.set_property(k, v)
        except Exception as e:  # noqa
            sys.stderr.write("[ds_dump] WARNING %s.%s=%r failed: %s\n" % (factory, k, v, e))
    return el


def _resolve_tracker_cfg(path):
    p = os.path.expanduser(path) if path else SYS_TRACKER_YML
    try:
        with open(p) as f:
            head = f.read(4096)
        if "PLACEHOLDER" in head:
            sys.stderr.write("[ds_dump] %s is the placeholder -> using %s\n" % (p, SYS_TRACKER_YML))
            p = SYS_TRACKER_YML
    except OSError:
        sys.stderr.write("[ds_dump] tracker config %s not readable -> using %s\n" % (p, SYS_TRACKER_YML))
        p = SYS_TRACKER_YML
    return p


def build_pipeline(Gst, kind, path, args, tmp_info=None):
    pipe = Gst.Pipeline.new("dump")
    conv_in = _make(Gst, "nvvideoconvert", "conv_in")
    caps_in = _make(Gst, "capsfilter", "caps_in",
                    {"caps": Gst.Caps.from_string("video/x-raw(memory:NVMM), format=NV12")})
    mux = _make(Gst, "nvstreammux", "mux", {"width": args.width, "height": args.height,
                                            "batch-size": 1, "live-source": False,
                                            "batched-push-timeout": 40000, "enable-padding": False})
    pgie = _make(Gst, "nvinfer", "pgie", {"config-file-path": os.path.expanduser(args.pgie)})
    trk = _make(Gst, "nvtracker", "tracker", {
        "ll-lib-file": args.tracker_lib, "ll-config-file": _resolve_tracker_cfg(args.tracker),
        "tracker-width": args.tracker_width, "tracker-height": args.tracker_height, "gpu-id": 0})
    ana = _make(Gst, "nvdsanalytics", "analytics", {"config-file": os.path.expanduser(args.analytics)})
    sink = _make(Gst, "fakesink", "sink", {"sync": False, "async": False})
    head = []
    if kind == "video":
        src = _make(Gst, "uridecodebin", "src", {"uri": "file://" + path})
        saat = _make(Gst, "identity", "saat", {"sync": True}) if args.canli else None  # kamera gibi: kareler zamaninda gelir

        def on_pad(_src, pad):
            try:
                caps = pad.get_current_caps() or pad.query_caps(None)
                name = caps.get_structure(0).get_name()
            except Exception:  # noqa
                name = ""
            if not name.startswith("video"):
                return
            sinkpad = (saat or conv_in).get_static_pad("sink")
            if not sinkpad.is_linked():
                if pad.link(sinkpad) != Gst.PadLinkReturn.OK:
                    sys.stderr.write("[ds_dump] ERROR linking decoder pad\n")

        src.connect("pad-added", on_pad)
        head = [src] + ([saat] if saat else [])
    else:
        tmpdir, loc, n, ext = tmp_info
        fr = int(round(args.fps))
        if ext == ".png":
            caps = "image/png,framerate=%d/1" % fr
            src = _make(Gst, "multifilesrc", "src", {"location": loc, "start-index": 0,
                                                    "stop-index": n - 1, "caps": Gst.Caps.from_string(caps)})
            dec = _make(Gst, "pngdec", "dec")
            head = [src, dec]
        else:
            caps = "image/jpeg,framerate=%d/1" % fr
            src = _make(Gst, "multifilesrc", "src", {"location": loc, "start-index": 0,
                                                    "stop-index": n - 1, "caps": Gst.Caps.from_string(caps)})
            parse = _make(Gst, "jpegparse", "parse")
            if args.jpeg_decoder == "nvv4l2decoder":
                dec = _make(Gst, "nvv4l2decoder", "dec", {"mjpeg": True})
            else:
                dec = _make(Gst, args.jpeg_decoder, "dec")
            head = [src, parse, dec]
        if not (len(head) and head[-1].get_factory().get_name() == "nvv4l2decoder"):
            vc = _make(Gst, "videoconvert", "vc")
            vcaps = _make(Gst, "capsfilter", "vcaps", {"caps": Gst.Caps.from_string("video/x-raw,format=I420")})
            head += [vc, vcaps]
    for el in head + [conv_in, caps_in, mux, pgie, trk, ana, sink]:
        pipe.add(el)
    if kind == "video" and args.canli and not head[-1].link(conv_in):
        raise RuntimeError("link saat -> conv_in failed")
    if kind != "video":
        for a, b in zip(head[:-1], head[1:]):
            if not a.link(b):
                raise RuntimeError("link failed %s -> %s" % (a.get_name(), b.get_name()))
        if not head[-1].link(conv_in):
            raise RuntimeError("link failed -> conv_in")
    if not conv_in.link(caps_in):
        raise RuntimeError("link conv_in -> caps_in failed")
    mux_sink = None
    try:  # GStreamer 1.16 (Ubuntu 20.04 / DS 6.3)
        mux_sink = mux.get_request_pad("sink_0")
    except Exception:  # noqa
        pass
    if mux_sink is None:  # newer GStreamer name
        mux_sink = mux.request_pad_simple("sink_0")
    if caps_in.get_static_pad("src").link(mux_sink) != Gst.PadLinkReturn.OK:
        raise RuntimeError("link caps_in -> mux.sink_0 failed")
    for a, b in ((mux, pgie), (pgie, trk), (trk, ana), (ana, sink)):
        if not a.link(b):
            raise RuntimeError("link failed %s -> %s" % (a.get_name(), b.get_name()))
    return pipe, ana


def run_one(Gst, GLib, pyds, stem, kind, path, args):
    out_jsonl = os.path.join(args.out, stem + ".jsonl")
    part = out_jsonl + ".part"
    tmp_info = None
    src_wh = (None, None)
    fps = args.fps
    if kind == "frames":
        tmp_info = make_frame_links(path, args.max_frames)
        try:
            import cv2  # optional, only to read the source resolution
            im = cv2.imread(tmp_info[1] % 0)
            if im is not None:
                src_wh = (int(im.shape[1]), int(im.shape[0]))
        except Exception:  # noqa
            pass
    decider = None
    if args.decision == "s0":
        import canli
        decider = canli.S0Karar(args.motor, fps, tepe=args.tepe)
    elif args.decision in ("s1", "sh", "sc"):
        import canli2
        decider = canli2.Karar2(args.motor, fps, args.decision)
    elif args.decision != "none":
        decider = Decider(args.decision, fps, args.dataset, args.params, args.weights, args.ema)
    ctx = DumpCtx(pyds, stem, kind, part, args.width, args.height, fps, decider, src_wh,
                  args.max_frames if kind == "video" else None)
    state = {"error": None, "eos": False}
    pipe, ana = build_pipeline(Gst, kind, path, args, tmp_info)
    loop = GLib.MainLoop()

    def on_limit():
        GLib.idle_add(lambda: (pipe.send_event(Gst.Event.new_eos()), False)[1])

    ctx.on_limit = on_limit

    def probe(pad, info, u):
        buf = info.get_buffer()
        if buf is not None:
            ctx.on_buffer(buf, time.perf_counter())
        return Gst.PadProbeReturn.OK

    ana.get_static_pad("src").add_probe(Gst.PadProbeType.BUFFER, probe, None)
    if args.canli and kind == "video":
        def giris_probe(pad, info, u):
            b = info.get_buffer()
            if b is not None:
                z = time.perf_counter() - int(b.pts) / 1e9
                ctx.baz = z if ctx.baz is None else min(ctx.baz, z)
            return Gst.PadProbeReturn.OK

        pipe.get_by_name("saat").get_static_pad("src").add_probe(Gst.PadProbeType.BUFFER, giris_probe, None)

    def on_msg(bus, msg, lp):
        t = msg.type
        if t == Gst.MessageType.EOS:
            state["eos"] = True
            lp.quit()
        elif t == Gst.MessageType.ERROR:
            err, dbg = msg.parse_error()
            state["error"] = "%s | %s" % (err, dbg)
            sys.stderr.write("[ds_dump] ERROR %s: %s\n" % (stem, state["error"]))
            lp.quit()
        elif t == Gst.MessageType.WARNING:
            w, dbg = msg.parse_warning()
            sys.stderr.write("[ds_dump] gst warning %s: %s\n" % (stem, w))
        return True

    bus = pipe.get_bus()
    bus.add_signal_watch()
    bus.connect("message", on_msg, loop)
    t0 = time.perf_counter()
    ctx.t_start = t0
    interrupted = False
    pipe.set_state(Gst.State.PLAYING)
    try:
        loop.run()
    except KeyboardInterrupt:
        interrupted = True
    pipe.set_state(Gst.State.NULL)
    bus.remove_signal_watch()
    wall = time.perf_counter() - t0
    ctx.close()
    if args.decision in ("s0", "s1", "sh", "sc"):
        C.save_json(os.path.join(args.out, stem + ".karar.json"), decider.bitir())
    if tmp_info:
        shutil.rmtree(tmp_info[0], ignore_errors=True)
    ok = state["error"] is None and not interrupted and ctx.n > 0
    if ok:
        os.replace(part, out_jsonl)
    proc_span = (ctx.t_last - ctx.t_first) if (ctx.t_first is not None and ctx.n > 1) else None
    meta = {"stem": stem, "source": path, "kind": kind, "frames": ctx.n,
            "wall_s": round(wall, 3),
            "fps_wall": round(ctx.n / wall, 3) if wall > 0 else None,
            "fps_proc": round((ctx.n - 1) / proc_span, 3) if proc_span else None,
            "source_fps_assumed": fps if kind == "frames" else None,
            "src_w": src_wh[0], "src_h": src_wh[1], "mux_w": args.width, "mux_h": args.height,
            "pgie": args.pgie, "tracker": _resolve_tracker_cfg(args.tracker), "analytics": args.analytics,
            "decision": args.decision, "ok": ok, "error": state["error"], "interrupted": interrupted,
            "pyds_warnings": ctx.errors}
    try:  # source resolution from the first written frame
        with open(out_jsonl if ok else part) as f:
            first = json.loads(f.readline())
            meta["src_w"], meta["src_h"] = first.get("W"), first.get("H")
    except Exception:  # noqa
        pass
    C.save_json(os.path.join(args.out, stem + ".meta.json"), meta)
    print("[ds_dump] %s: %d frames, wall %.1fs, fps_proc %s, ok=%s" % (
        stem, ctx.n, wall, meta["fps_proc"], ok))
    return ok, interrupted


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--videos", nargs="+", required=True,
                    help="video files / frame dirs / dirs / globs / .txt lists")
    ap.add_argument("--out", required=True)
    ap.add_argument("--pgie", default=os.path.join(_HERE, "configs", "pgie_yolo11s.txt"))
    ap.add_argument("--tracker", default=SYS_TRACKER_YML, help="NvDCF yml (default: DS sample perf config)")
    ap.add_argument("--tracker-lib", default=TRACKER_LIB)
    ap.add_argument("--tracker-width", type=int, default=960)
    ap.add_argument("--tracker-height", type=int, default=544)
    ap.add_argument("--analytics", default=os.path.join(_HERE, "configs", "analytics_shanghaitech.txt"))
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--fps", type=float, default=None,
                    help="frame rate for frame-directory inputs and timestamps fallback "
                         "(default: dataset fps)")
    ap.add_argument("--jpeg-decoder", default="jpegdec", choices=["jpegdec", "nvjpegdec", "nvv4l2decoder"])
    ap.add_argument("--dataset", default="shanghaitech", help="category set for --decision")
    ap.add_argument("--decision", default="none", choices=["none", "rules", "mlp", "s0", "s1", "sh", "sc"])
    ap.add_argument("--params", help="rules params JSON for --decision rules (default: built-in defaults)")
    ap.add_argument("--weights", help="MLP weights JSON for --decision mlp")
    ap.add_argument("--ema", type=float, default=None, help="EMA alpha for the online MLP score")
    ap.add_argument("--canli", action="store_true", help="kareleri gercek zamanli (kamera hizinda) akit; hat gecikmesini olc")
    ap.add_argument("--model", help="--decision s0, s1, sh icin GGUF")
    ap.add_argument("--ek", help="--decision s1, sh: egitilmis ek agirlik (ek_gguf.py ciktisi)")
    ap.add_argument("--ag", help="--decision sh: hizli agin agirliklari (<kume>_Ms.json)")
    ap.add_argument("--katsayi", help="--decision sh: birlesim katsayilari (karma_SH.json)")
    ap.add_argument("--kural", help="--decision sc: C kurallari (kurallar/c_<kume>.json)")
    ap.add_argument("--esik", help="--decision s1, sc: etiketsiz esikler, JSON {model, sc}")
    ap.add_argument("--sozlesme", help="--decision s1, sc: kumeninkinden farkli bir sozlesme (sozlesme/<ad>.json)")
    ap.add_argument("--duzen", default="secim", choices=["secim", "soru11"], help="--decision s0 soru duzeni")
    ap.add_argument("--tepe", action="store_true", help="--decision s0: pencerenin butun karelerini kapsayan ozet (S0-P)")
    ap.add_argument("--ayri-surec", action="store_true", help="karar modelini ayri surecte calistir (karsilastirma icin)")
    ap.add_argument("--max-frames", type=int, default=None, help="debug: stop each input after N frames")
    ap.add_argument("--skip-existing", action="store_true")
    ap.add_argument("--list-only", action="store_true", help="print the resolved inputs and exit")
    args = ap.parse_args(argv)
    if args.fps is None:
        args.fps = C.get_dataset_cfg(args.dataset)["fps"]
    srcs = collect_sources(args.videos)
    if args.list_only or not srcs:
        for s in srcs:
            print("%-12s %-6s %s" % s)
        if not srcs:
            print("no inputs found")
        return 0 if srcs else 1
    C.ensure_dir(args.out)

    # ---- lazy DeepStream imports
    import gi
    gi.require_version("Gst", "1.0")
    from gi.repository import GLib, Gst
    try:
        import pyds
    except ImportError:
        sys.path.append(DS_ROOT + "/lib")
        import pyds
    Gst.init(None)

    if args.decision == "s0":
        import canli
        args.motor = (canli.SurecMotor if args.ayri_surec else canli.Motor)(args.model, args.dataset + ("_p" if args.tepe else ""), args.duzen)
    elif args.decision in ("s1", "sh", "sc"):
        import canli2
        args.motor = canli2.Motor2(args.model, args.dataset, args.ek, *((args.ag, args.katsayi) if args.decision == "sh" else ()), sozlesme=args.sozlesme, kural=args.kural if args.decision == "sc" else None, esik=args.esik)
    if args.decision in ("s0", "s1", "sh", "sc"):
        print("[ds_dump] karar modeli hazir: onek %d belirtec, %.0f ms" % (args.motor.onek_tok, args.motor.onek_ms), flush=True)

    n_ok = 0
    for stem, kind, path in srcs:
        if args.skip_existing and os.path.isfile(os.path.join(args.out, stem + ".jsonl")):
            print("[ds_dump] skip existing", stem)
            continue
        try:
            ok, interrupted = run_one(Gst, GLib, pyds, stem, kind, path, args)
        except Exception as e:  # noqa
            sys.stderr.write("[ds_dump] FAILED %s: %r\n" % (stem, e))
            ok, interrupted = False, False
        n_ok += int(ok)
        if interrupted:
            print("[ds_dump] interrupted")
            break
    if args.decision in ("s0", "s1", "sh", "sc"):
        args.motor.kapat()
    print("[ds_dump] done: %d/%d ok" % (n_ok, len(srcs)))
    return 0 if n_ok == len(srcs) else 2


if __name__ == "__main__":
    sys.exit(main())
