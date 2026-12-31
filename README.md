# Triage with a decision model

**Tell a camera what matters in one sentence. A 9-billion-parameter decision model on a Jetson AGX Xavier starts watching for it in about two seconds, offline.**

![Live run on the Jetson AGX Xavier: a Turkish sentence is added while the system is running; skateboard, scooter and van are then reported](docs/demo.gif)

*Live recording from the board, sped up. At second 11 one Turkish sentence is added: "there is something on wheels on the walkway …". No rule is written, nothing is trained, the system keeps running. The sentence names no object, yet the skateboard, the scooter and the van are reported. [Full video](docs/demo.mp4) · [Report (PDF, Turkish)](docs/report.pdf) · [Slides (PDF, Turkish)](docs/slides.pdf) · [Türkçe tanıtım](README.tr.md)*

## What it is

Object detection on cameras works well. Deciding whether a detection deserves an alert is the hard part, and today that decision is made with numeric limits that somebody tunes for every site. Here the site is described in plain sentences instead. There are no site labels and no training.

A language model's knowledge can reach an edge device in two ways:

- **Compile.** A strong cloud model reads the site description once, at installation, and writes rules. Only the rules run on the device.
- **Interpret.** A 9B *decision model* lives on the device and reads the sentences itself. It never generates text; the answer is the probability of each option after one forward pass.

The final design is a division of labour. Alert types known at installation go to the compiled rules. A type added later, as one sentence, goes to the decision model, which sleeps until it is needed.

```mermaid
flowchart LR
  S[Site description] -->|once| C[Cloud model]
  C --> R[Written rules]
  V[Video] --> D[Detector + tracker]
  D --> R
  D --> M[Decision model, 9B]
  N[New sentence] -->|while running| M
  R --> A[Alert]
  M --> A
```

## Results

| Measurement | Result |
|---|---|
| One decision of the 9B model on the Xavier | **6.64 s → 0.90 s** (prefix kept in memory, one question instead of eleven, FP16 weights) |
| Camera frame to model decision, with the detector on the same GPU | 1.00 s median, 1.24 s worst of 121 |
| New sentence until the model is ready, while running | 1.8 s median over 21 live changes, no frame lost |
| One sentence that names no object, 99 real events with wheeled objects | **80** caught (Turkish sentence: **79**; five separate sentences: 78) |
| Live on the board, 12 videos | all 27 events; 11 of 11 wheeled ones by the one English sentence alone |
| Written rules vs. ready-made rules, live false alerts | 8.6 vs. 19.5 min/h (ShanghaiTech), 14.1 vs. 56.0 min/h (Avenue) |

## What did not work

These are part of the result, so they are listed here as well.

- **The first design failed its own test.** Averaging both paths at every decision did not beat the tuned rules on three untouched datasets (event F1 +0.049, 95% CI −0.042 to +0.145). The criterion was registered before the labels were opened.
- **For known alert types the 9B model is not needed.** Rules written once by a cloud model caught 76 of 81 events there; the decision model caught 58.
- **If the new type is just an object, a 22-million-parameter embedding model is the better choice** (72 of 99 events, but fewer false alerts and a higher event F1: 0.830 vs. 0.796). The decision model earns its place with types that are not objects, such as running or falling, and there it caught 36 of 84 events, against 58 for rules written in advance.
- **The model does not understand every sentence.** Of six everyday situations it recognised three in every window and three almost never (crowd, lingering, blocked view). With Turkish category sentences it missed "food" and mostly "furniture".
- **"Live" means recorded video played at camera speed.** No physical camera was connected. Runs were short: the board became unreachable several times while detector and model ran together, cause unknown. Energy was not measured.

## Repository

| Path | Content |
|---|---|
| `kod/` | All code (Turkish names). Guide: [`kod/README.md`](kod/README.md) |
| `kod/sozlesme/`, `kod/kurallar/` | Site descriptions, rules written by the cloud model, label-free thresholds |
| `kod/motor/` | C++ decision engine on top of llama.cpp and two small patches |
| `kod/ON_KAYIT.md` | Time-stamped log: definitions, thresholds and reading rules, marked as written before or after the scores |
| `sonuclar/` | Result files behind every number in the report |
| `rapor/` | LaTeX source, the script that generates every table and figure, and a checker that compares the numbers in the text with the result files. Both scripts also read the raw data (step 3 below) |

## Reproduce

PC: Linux or WSL, Python 3.12, PyTorch 2.11, a 24 GB GPU. Board: Jetson AGX Xavier 32 GB, L4T R35.6.5, DeepStream 6.3.

1. Get the videos from their owners: [ShanghaiTech Campus](https://svip-lab.github.io/dataset/campus_dataset.html), [CUHK Avenue](https://www.cse.cuhk.edu.hk/leojia/projects/detectabnormal/dataset.html), [UCSD Pedestrian](http://www.svcl.ucsd.edu/projects/anomaly/dataset.htm), [BEHAVE](https://homepages.inf.ed.ac.uk/rbf/BEHAVEDATA/INTERACTIONS/), [CAVIAR](https://homepages.inf.ed.ac.uk/rbf/CAVIARDATA1/). They are not redistributed here.
2. Get the decision model: [OpenChoice v2 Compact 9B, Q4_K_M GGUF](https://huggingface.co/Lutr0/OpenChoice-v2-Compact-9B-GGUF) (6.4 GB).
3. The aggregated results are in `sonuclar/`. Raw tracks, more than 100,000 model decisions and the live logs are on Hugging Face as a [dataset](https://huggingface.co/datasets/ahmedberatt/triage-with-decision-model-data); unpack the archives into `sonuclar/`. From a fresh clone, `python rapor/tablo_uret.py` then writes every table byte for byte as in the report. The trained rivals are in a [model repository](https://huggingface.co/ahmedberatt/triage-with-decision-model).
4. Follow [`kod/README.md`](kod/README.md). It lists which script produces which table.

## Licence and credits

Code and text: [MIT](LICENSE). The videos, the decision model, YOLO11 (AGPL-3.0), DeepStream and llama.cpp keep their own licences. The frames in the report and the demo come from ShanghaiTech Campus and CUHK Avenue; heads are blurred.

Term project by Ahmed Berat Özer, Ankara University. Claude (Anthropic) was used in preparing the code, the experiments and the text; responsibility for the content lies with the author.
