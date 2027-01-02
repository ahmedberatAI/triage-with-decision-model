# Triage with a decision model

**Camera alerts on a Jetson AGX Xavier, without the cloud. Rules calibrate themselves on event-free footage; a 9-billion-parameter decision model sleeps until somebody adds an alert type, in one sentence, that has no rule.**

![Left: ready-made rules report walking people as dancing. Middle: the calibrated rules stay silent at the same moment. Right: one sentence makes the decision model report a scooter and a van](docs/overview.png)

*(a) Ready-made rules take walking people for dancers and spend 54.6 minutes of every event-free hour in alert. (b) The same moment after label-free calibration: 3.6 minutes (this is one of the two sites used for calibration). (c) A type without a rule is added as one sentence; 80 of 99 events with wheeled objects are caught.*

**[Report (PDF, Turkish)](docs/report.pdf) · [Slides (PDF, Turkish)](docs/slides.pdf) · [Demo video](docs/demo.mp4) · [Türkçe tanıtım](README.tr.md)**

## What it is

Object detection on cameras works well. Deciding whether a detection deserves an alert is the hard part, and today that decision is made with numeric limits that somebody tunes for every site. Here two paths share the work, and their scores are never mixed:

- **Known alert types: calibrated rules.** Every rule score is converted into how rarely it is seen on event-free footage. One threshold is left. No labels, no training, no cloud.
- **A type without a rule: the decision model.** A 9B model on the board reads the operator's sentence and the measurements of the last second. It never generates text; the answer is the probability of each option after one forward pass. If every type has a rule, it sleeps and leaves the GPU to the detector.

```mermaid
flowchart LR
  V[Video] --> D[Detector + tracker]
  D --> X[33 measurements]
  X --> R[Calibrated rules<br/>every frame, 34 ms]
  X --> M[Decision model, 9B<br/>asleep until needed]
  F[Event-free footage] -->|once, no labels| R
  N[New sentence] -->|while running| M
  R --> A[Alert]
  M --> A
```

"Without the cloud" means installation and operation. The code and the ready-made rules were written with the help of Claude.

## Results

Tested once on IITB-Corridor (150 videos, 153 events), a camera the project had never used. Methods and thresholds were written down before the download; the labels were opened after all decisions were ready.

![Caught events and event F1 against false alerts per hour. The calibrated rules lead between 5 and 10 minutes per hour](docs/false_alert_curve.png)

*Caught events (left) and event F1 (right) against false alerts per event-free hour. Dark blue: calibrated rules; orange: ready-made rules; teal: rules written by a cloud model; dashed: rules + model; dotted: small network. This comparison was added after the labels were opened.*

| At the same false alerts | Caught, 10 min/h | F1 | Caught, 5 min/h | F1 |
|---|---|---|---|---|
| Ready-made rules | 142 | 0.821 | 94 | 0.671 |
| **Calibrated rules (this work)** | **149** | **0.840** | **119** | **0.760** |
| Rules + model (our first design) | 135 | 0.799 | 100 | 0.683 |
| Rules written by a cloud model | 147 | 0.832 | 91 | 0.660 |
| Small network trained in simulation | 138 | 0.801 | 93 | 0.657 |
| *An alarm that never stops (60 min/h)* | *153* | *0.762* | *153* | *0.762* |

| On the board | Result |
|---|---|
| One decision of the 9B model | **6.64 s → 0.90 s** (prefix kept in memory, one question instead of eleven, FP16 weights) |
| Camera frame to rule decision, model asleep | 34 ms median, GPU 36% |
| Camera frame to model decision, detector on the same GPU | 938 ms median, 998 ms 95th percentile |
| Continuous run | 62 minutes at camera speed, 2,177 model decisions, no lost frame, none over 2 s |
| New sentence until the model is ready, while running | 1.7 s median over 8 live changes |
| One sentence that names no object, 99 real events | **80** caught (Turkish sentence: **79**) |

## What did not work

These are part of the result, so they are listed here as well.

- **For known types the 9B model is not needed.** Our first design added the model's score to the rules. It passed its registered test (+0.057 F1 over the tuned rules, 95% CI +0.030 to +0.088), but without the model the result was the same, and at equal false alerts the model made it worse. The final design was chosen after seeing this; as a whole it has not been tested on a separate dataset.
- **At 5 minutes per hour the F1 does not beat an alarm that never stops.** Most frames of this dataset contain an event, so the baseline is high. At 10 minutes per hour the calibrated rules are above it (+0.077, 95% CI +0.047 to +0.111). Below 4.5 minutes per hour their lead disappears.
- **It is not the best everywhere.** On three smaller sites (UCSD, BEHAVE, CAVIAR) the small network (0.777) and the cloud-written rules (0.730) were ahead of the calibrated rules (0.673).
- **If the new type is just an object, a 22-million-parameter embedding model is the better choice** (F1 0.830 vs. 0.796). The 9B model can also read types that are not objects, such as running or falling, but there it caught 36 of 84 events, against 58 for rules written in advance.
- **The model does not understand every sentence.** Of six everyday situations it recognised three and missed three (crowd, lingering, blocked view).
- **No physical camera was connected**; recorded video was played at camera speed. Days of operation and energy were not measured. In earlier weeks the board became unreachable several times under a similar load, cause unknown; it did not happen in the long run above.

## Earlier version

![Live run on the Jetson AGX Xavier: a Turkish sentence is added while the system is running; skateboard, scooter and van are then reported](docs/demo.gif)

*Live recording from the board, sped up, made with the earlier design. The path for a type without a rule is the same in the final design.*

Until January 2027 the known types were handled by rules that a cloud model wrote once at installation. That version, with its comparison to one-class and frame-prediction methods, is kept: [report](docs/previous/report.pdf), [slides](docs/previous/slides.pdf), sources in `rapor/sonuc_raporu.tex`.

## Repository

| Path | Content |
|---|---|
| `kod/` | Detector, tracker, measurements, rules, decision model (Turkish names). Guide: [`kod/README.md`](kod/README.md) |
| `kod/motor/` | C++ decision engine on top of llama.cpp and two small patches |
| `kod/ON_KAYIT.md` | Time-stamped log of the earlier version |
| `deney_kural_bilen/` | The final design: calibration, the test on IITB-Corridor, board runs. Guide: [`deney_kural_bilen/README.md`](deney_kural_bilen/README.md) |
| `sonuclar/` | Result files behind the numbers of the earlier report |
| `rapor/` | LaTeX sources, the scripts that generate tables and figures, and checkers that compare the numbers in the text with the result files |

## Reproduce

PC: Linux or WSL, Python 3.12, PyTorch 2.11, a 24 GB GPU. Board: Jetson AGX Xavier 32 GB, L4T R35.6.5, DeepStream 6.3.

1. Get the videos from their owners: [ShanghaiTech Campus](https://svip-lab.github.io/dataset/campus_dataset.html), [CUHK Avenue](https://www.cse.cuhk.edu.hk/leojia/projects/detectabnormal/dataset.html), [UCSD Pedestrian](http://www.svcl.ucsd.edu/projects/anomaly/dataset.htm), [BEHAVE](https://homepages.inf.ed.ac.uk/rbf/BEHAVEDATA/INTERACTIONS/), [CAVIAR](https://homepages.inf.ed.ac.uk/rbf/CAVIARDATA1/), and IITB-Corridor (Rodrigues et al., WACV 2020). Videos and labels are not redistributed here.
2. Get the decision model: [OpenChoice v2 Compact 9B, Q4_K_M GGUF](https://huggingface.co/Lutr0/OpenChoice-v2-Compact-9B-GGUF) (6.4 GB).
3. For the final report, `python rapor/t1_denetim.py` checks the numbers in the text against the result files of this repository; no download is needed. One check needs a 38 MB raw log that is not published, and is skipped.
4. For the earlier report, the aggregated results are in `sonuclar/`. Raw tracks, more than 100,000 model decisions and the live logs are on Hugging Face as a [dataset](https://huggingface.co/datasets/ahmedberatt/triage-with-decision-model-data); unpack the archives into `sonuclar/`. From a fresh clone, `python rapor/tablo_uret.py` then writes every table byte for byte as in the report. The raw decisions on IITB-Corridor are not published there. The trained rivals are in a [model repository](https://huggingface.co/ahmedberatt/triage-with-decision-model).
5. Follow [`kod/README.md`](kod/README.md) and [`deney_kural_bilen/README.md`](deney_kural_bilen/README.md). They list which script produces which table.

## Licence and credits

Code and text: [MIT](LICENSE). The videos, the decision model, YOLO11 (AGPL-3.0), DeepStream and llama.cpp keep their own licences. The frames in the report and the demo come from ShanghaiTech Campus, CUHK Avenue and IITB-Corridor; heads are blurred.

Term project by Ahmed Berat Özer, Ankara University. Claude (Anthropic) was used in preparing the code, the experiments and the text; responsibility for the content lies with the author.
