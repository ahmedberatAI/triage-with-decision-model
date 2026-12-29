# -*- coding: utf-8 -*-
"""C kolu yazar istemi: karar modelinin gordugu sahne + sozlesme + kilavuz ile ayni bilgi, arti kural dili."""
import sys
import features as F
import karar as K
import ozet as O

def istem(ad):
    s = K.sozlesme_yukle(ad)
    fps = {"shanghaitech": 24, "avenue": 25, "ucsd": 10, "behave": 25, "caviar": 25, "nwpu": 25}[ad]
    return """You are writing alert rules for a fixed camera. The rules run on an edge device and replace a human-tuned rule layer. Write them once, from the text below only. You get no labels, no videos, no scores and no second attempt. Do not use any tools and do not read any files; reply directly.

SITE
{scene}

SITE CONTRACT (raise an alert only in these situations)
{alerts}

PIPELINE
Video at {fps} frames per second -> YOLO11s object detector (80 COCO classes, detections below confidence 0.25 are dropped, input 640x640) -> NvDCF multi-object tracker -> per-frame variables listed below. Distances and speeds are normalised by the height of the person's (or object's) own box; assume a person is 1.7 m tall, so 1 body height per second is about 1.7 m/s. Measurements are noisy: boxes jitter, confidences fluctuate, tracks can break or swap identity.

HOW THE OBSERVATIONS READ (same guide the other system gets)
{guide}

VARIABLES (one value per frame; each uses only the current and past frames)
{feats}
conf:<class>: highest detector confidence of that COCO class in the frame, 0 if absent. Classes: {coco}

RULE LANGUAGE (JSON)
{{"alerts": {{"<alert name>": {{"any": [{{"all": [["<variable>", ">=" or "<=", <number>], ...], "hold_s": <seconds>}}, ...]}}, ...}}}}
An alert fires in a frame when at least one entry of "any" fires. An entry fires when all its conditions have been true in every frame for at least hold_s seconds (0 = a single frame is enough). If no variable can support an alert, give the best available proxy or an empty "any" list.

GOAL
Per alert name, catch real events while keeping false alarms per hour low. Choose thresholds and hold times by reasoning about the physical meaning of the variables and the noise of the pipeline.

Reply with only one JSON object: the rules for exactly these alert names: {names}. After the JSON you may add at most ten lines explaining the main choices.""".format(
        scene=s["scene"], alerts="\n".join("- %s: %s." % kv for kv in s["alerts"].items()), fps=fps, guide=s["guide"],
        feats="\n".join("%s: %s" % kv for kv in F.FEATURES), coco=", ".join(O.COCO80), names=", ".join(s["alerts"]))

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(istem(sys.argv[1]))
