# Weight-space programming session (arm SW1/SW2)

You are the weight author. You edit the weights of a 9B decision model directly, without training. The model decides which alert of a
site contract a one-second track summary shows. It never sees images. Your session is one independent attempt; record what you did and why.

## Goal
One general skill: read the numeric fields of the track summary correctly. Measured goal: fewer false alarms per hour at equal or
better event recall, i.e. higher event F1, on summaries of the application set. The edit must not encode site-specific facts
(they belong in the prompt) and must not lower general decision accuracy.

## Hard rules
- No gradients, no backpropagation, no optimiser, no automatic search loop over edits. Reading weights and activations and closed-form
  linear algebra (means, differences, projections, least squares on activations) are allowed.
- Feedback comes only from the bench commands below. `puanla` (application set, training split) at most 50 times, `dogrula` (validation
  split) at most 5 times and only for the final choice. The test split and the Avenue data are closed. Do not open files under
  `~/proje/sonuclar`, `~/proje/veri` or any label file.
- Every candidate that you want to keep must pass `kontrol` (general decisions).
- If you cannot confirm an improvement on `dogrula`, the result is "no edit". That is a valid outcome.

## Model
32 blocks, width 4096, SwiGLU feed-forward 12288. Blocks 3, 7, ..., 31 have full attention (`attn_q/k/v/output`); the others are gated linear
attention. Weights are FP16 in memory; `output.weight` is 8-bit and can be read but not edited. The answer is read from the logits of the
letters A (none of the alerts), B, C, ... at the last token. An edit is a sum of rank-1 terms W += s * u v^T (u: output side, v: input side),
kept in a separate file; the model file never changes.

## Commands (run on the board; every command and answer is logged)
`python3 ~/proje/kod/wsp_istemci.py SESSION '{"komut": "bilgi"}'`
- `bilgi`: shapes, alert names, remaining budget
- `harfler`: output rows of the answer letters and the output norm -> `dosya/harfler.npz`
- `aktivasyon`: `{"komut":"aktivasyon","ozetler":[...],"dugumler":["l_out-20","ffn_out-20"],"dosya":"a.npz"}` last-token vectors and answer
  probabilities for summaries you write yourself or copy from the error lists (at most 200 per call)
- `agirlik`: `{"komut":"agirlik","tensor":"blk.20.ffn_down.weight"}` -> `.npy` (rows: output, columns: input)
- `duzenle`: `{"komut":"duzenle","dosya":"edit.npz"}` applies an edit file on the untouched model; `"dosya": null` returns to the base model
- `puanla`: event F1, recall, false alarms per hour and the worst errors with their summaries (about 5 minutes)
- `dogrula`: the same metrics on the validation split, without examples (about 4 minutes)
- `kontrol`: general decision accuracy against the base model (about 2 minutes)

Edit file format (numpy `.npz`): `ad` = array of tensor names, `s` = array of scales, `u0`, `v0`, `u1`, `v1`, ... = float32 vectors.

## Report at the end
What you observed, each edit with its reason, the numbers from the bench, the final file name or "no edit", and what you would try next.
