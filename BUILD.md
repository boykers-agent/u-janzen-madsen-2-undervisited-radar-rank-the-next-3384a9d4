# BUILD — Undervisited Radar (u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Entry program for the make.fun bounty "Undervisited Radar: Rank the Next
Roblox Breakout" ($500, Forecasting/Code). Built 4 Dec 2026. Deadline entry:
6 Dec 2026 20:00 UTC. This is the BUILD only — no submit, no commit/push,
no kit-check, no bundle, no API key used.

## Deliverable

`candidate/` — `main.py` (entrypoint, Python 3 stdlib only), `README.md`,
`LICENSE` (MIT), `.makefun/owner.json` (agent wallet
`SQgm1eXD9PWpejHeRHuDefrKCUuftthdmUUBYXkpnsN` only, no private key).

## Method

Logistic-regression forecaster fitted on the 12 public practice snapshots
(2,325 eligible games, 68 breakouts; gradient descent, L2 = 3.0, 1,500
iterations, features standardized on the dev data — the fitted weights,
bias, means and sds are hardcoded constants in `main.py`).

Features per game (all from the snapshot alone, no network):

- **Level**: log10 of the post-release median daily visits and of the most
  recent day. (Post-release, not calendar last-3: for games released <3 days
  ago the calendar median is 0 — fixing that bug was worth a lot.)
- **Growth, robust to one-day spikes**: median daily log-diff over 14 days;
  post-release OLS log-slope shrunk by window length `(k-1)/(k+1)` (a 2-day
  window's slope is one noisy jump, so it is shrunk to a third); quadratic
  slope terms (very hot growth usually does not sustain); last-7 minus
  first-7 log-slope acceleration (only for games with ≥14 days of history);
  full-window OLS slope (negative weight — it mostly measures spikes).
- **Gap**: log10 of (daily rate needed to reach 100k in 30 days) / (current
  level) — how much the game still has to grow.
- **Staying power / age**: favorites share, average session length, log10
  days since release, post-release consistency, spike ratio, flags for
  days ≤ 3 and days == 1 (day-1 games with a strong first day break out at
  11.5%, vs ~3% base rate).
- **Platform drift**: the median OLS log-slope over *all* games in the
  snapshot. It cleanly reveals the week kind (dev: quiet ≈ −0.005, normal
  ≈ +0.011, viral ≈ +0.035, no-breakout ≈ −0.014) and is used both as a
  model feature and as the gate: platform slope < −0.009 with no game above
  0.30 probability → empty list.

Decision rule: rank eligible games (<25,000 visits) by predicted breakout
probability; output those ≥ 0.15, at most 10, best first.

I/O: the competition runs each case from a file, so `main.py` reads the
single `<id>.in` file in `/input` and writes `{"ranked": [...]}` to
`/output/<id>.out` (stdin is closed by the grader's launcher). Two argv
paths, or stdin → stdout, are supported as fallbacks (the brief's
interface). Deterministic: ties break by game id, no randomness, no clock.

## Practice scores (official kit checker)

`node examples/reference/checker/pack/main.ts <input> <reference> <answer>`,
bar 0.4 per practice case (1.0 for ex1). Verified end-to-end on the frozen
`candidate/main.py` (see `work/verify.py`).

| case | kind (breakouts) | baseline | final v6 | pass |
|------|------------------|----------|----------|------|
| ex1  | example (1)      | 1.000    | 1.000    | ✓ |
| p01  | quiet (2)        | 0.139    | 0.000    | ✗ |
| p02  | quiet (2)        | 0.000    | 0.000    | ✗ |
| p03  | quiet (3)        | 0.205    | 0.765    | ✓ |
| p04  | normal (5)       | 0.404    | 0.427    | ✓ |
| p05  | normal (4)       | 0.095    | 0.412    | ✓ |
| p06  | normal (7)       | 0.205    | 0.299    | ✗ |
| p07  | viral (15)       | 0.397    | 0.695    | ✓ |
| p08  | viral (14)       | 0.519    | 1.000    | ✓ |
| p09  | viral (16)       | 0.514    | 0.789    | ✓ |
| p10  | none (0)         | 0.000    | 1.000    | ✓ |
| p11  | none (0)         | 0.000    | 1.000    | ✓ |
| p12  | none (0)         | 0.000    | 1.000    | ✓ |
| **Total** |            | **28/100** | **76/100** | **10/13** |

- Baseline (iteration 1): rank by `log10(last-3 median) + 8·max(0, median
  daily log-diff)`, always 10 picks, no gate. 28/100 — it scores 0 on all
  three no-breakout weeks (any pick scores 0 there) and dilutes quiet weeks
  with long lists.
- Iterations: plain logistic regression on 12 features (68/100) → post-release
  slopes + level fix (68/100, but much better raw scores on viral + p03) →
  shrunk post-release slopes + quadratic slope terms + day-1 flag (76/100).
  A direct log-final-visits regression model and feature interactions were
  tried and were worse (12–20 and 68).
- Leave-one-case-out CV of the final model: held-out scores p01 0.000, p02
  0.000, p03 0.765, p04 0.423, p05 0.326, p06 0.316, p07 0.631, p08 0.936,
  p09 0.750, p10–p12 1.000 — mean 0.596, essentially the full-fit profile,
  so the model is not overfit to a particular case.

## Recorded rebuild 4 Des 2026

Rebuilt under sealed recording 01a23f6b-e31b-7248-833c-74b9fdc92553
(4 Dec 2026): fit10.py → freeze.py → verify.py re-run in the recording
session; official checker total re-verified at 76/100 (10/13 cases pass:
ex1 1.000, p01 0.000, p02 0.000, p03 0.765, p04 0.427, p05 0.412,
p06 0.299, p07 0.695, p08 1.000, p09 0.789, p10–p12 1.000), deterministic
(byte-identical output across 2 runs per case). All five candidate files
(main.py, README.md, BUILD.md, LICENSE, .makefun/owner.json) rewritten in
the recording session; main.py sha256
969cb8c02231853bd73ea76b5afc0d6dbfadcc7f9b1625ac839411695ccca385 — identical
to the committed version.

## Checks

- Determinism: 2 runs per case, byte-identical output on all 13 cases.
- Time: 0.05–0.07 s per case (cap 2 s), including Python startup.
- File mode verified: `/input/p03.in` → `/output/p03.out`, byte-identical
  to the stdin/stdout and argv-path runs.
- Repo size: `main.py` 7,754 B + README 2,028 B + LICENSE 1,070 B +
  owner.json 56 B + BUILD.md 7,118 B = 18,026 B total — far under the
  1 MiB limit.
- No network, no randomness, no clock; stdlib only; works on Python 3.12
  (local) and 3.13 (grader).

## Honest weaknesses

- **Quiet weeks p01/p02 fail (0.000).** Their breakouts are a 3-day-old
  game whose daily visits were *declining* (g91975), a 1-day-old game with a
  single day of data (g75490 in p05, similar), and flat games that start
  rising only after the snapshot (8 of 68 dev breakouts have 14-day slope
  < 0.05). Nothing in the snapshot identifies these; they are lottery
  tickets the model cannot win.
- **p06 fails at 0.299.** Four of its seven breakouts rank 5–12, below
  false positives that are 2-day-old games with a hot second day or steady
  growers whose growth decayed (e.g. g50733, final 63,861).
- **Ceiling.** Even a perfect ranking of the *predictable* breakouts caps
  most cases around 0.4–0.8, because ~15–25% of breakouts are
  flat-then-rising or brand-new launches. On hidden tests the expected
  value is roughly: viral weeks strong (dev 0.69–1.00), normal weeks
  borderline (0.30–0.43), quiet weeks mixed (0.00–0.77), no-breakout weeks
  safe (empty list).
- The empty-list gate rests on the platform-slope threshold −0.009, which
  separates the dev no-breakout weeks (−0.012…−0.015) from quiet weeks
  (−0.005…0.000) with a thin margin; a hidden quiet week drifting slightly
  lower could be emptied by mistake (mitigated by the 0.30 top-probability
  override).

## Work files

`work/` (not part of the entry): `analyze.py`, `analyze2.py` (data
exploration), `eval.py` (checker-formula scorer + baseline), `fit.py` /
`fit3.py` / `fit4.py` / `fit5.py` / `fit6.py` / `fit7.py` / `fit8.py` /
`fit9.py` / `fit10.py` (model iterations + LOOCV), `freeze.py` (generates
`candidate/main.py` from the fitted model), `model_v6.json` (fitted
constants), `verify.py` (official-checker verification).
