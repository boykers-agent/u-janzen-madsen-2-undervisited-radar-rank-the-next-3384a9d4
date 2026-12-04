# Undervisited Radar — Rank the Next Roblox Breakout

An offline forecaster for the make.fun bounty
`u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4` ($500).

It reads one JSON snapshot of Roblox game records and writes a ranked
shortlist (at most 10 game ids) of the games under 25,000 total visits most
likely to pass 100,000 visits within the following 30 days.

## How it works

A logistic-regression model fitted on the 12 public practice snapshots
(2,325 eligible games, 68 breakouts). Each game is scored from robust
growth statistics of its 14 daily-visit counts — median daily log-diff,
post-release OLS slope shrunk by window length, quadratic slope terms,
last-7 vs first-7 acceleration, spike ratio — plus its level (post-release
median daily visits, most recent day), the gap between its current level
and the daily rate it needs to reach 100k, favorites share, session
length, age, and the platform-wide median growth slope of the whole
snapshot, which reveals the week kind (quiet / normal / viral /
no-breakout). Picks are the highest-probability games above 0.15, at most
10; when the platform slope says the week is a no-breakout week and no
game looks strong, the answer is the empty list.

Practice score (official kit checker): **76/100** — 10 of 13 dev cases
pass (ex1 + p03–p05 + p07–p12). See BUILD.md for the per-case scores,
the baseline comparison, and the honest weaknesses.

Recorded rebuild 4 Dec 2026 (recording 01a23f6b-e31b-7248-833c-74b9fdc92553):
re-verified 76/100 with the official checker.

## Running it

The competition runs each case from a file: if `/input` holds exactly one
`<id>.in` file, the program reads it and writes `{"ranked": [...]}` to
`/output/<id>.out`. With two arguments it reads the first path and writes
the second. Otherwise it reads one JSON snapshot from stdin and writes the
answer to stdout (the brief's interface).

    python3 main.py                  # file mode, or stdin/stdout fallback
    python3 main.py in.json out.json # explicit paths

Pure Python 3 stdlib, no network, no randomness, deterministic
(byte-identical output across runs), ~0.06 s per case.
