#!/usr/bin/env python3
"""Undervisited Radar: rank the Roblox games under 25,000 visits most likely to
pass 100,000 visits within the next 30 days.

Method (see BUILD.md): a logistic-regression forecaster fitted on the 12 public
practice snapshots (2,325 eligible games, 68 breakouts). Features per game are
robust growth statistics of its 14 daily-visit counts (median daily log-diff,
post-release OLS slope shrunk by window length, quadratic slope terms,
acceleration, spike ratio), its level (post-release median daily visits, most
recent day), the gap between its current level and the daily rate it needs to
reach 100k, favorites share, session length, age, and the platform-wide median
growth slope of the whole snapshot (which reveals the week kind: quiet /
normal / viral / no-breakout). Picks are the highest-probability games above
0.15, at most 10; when the platform slope says the week is a no-breakout week
and no game looks strong, the answer is the empty list.

I/O (the competition runs each case from a file): if /input holds exactly one
<id>.in file, read it and write {"ranked": [...]} to /output/<id>.out. With two
arguments, read the first path and write the second. Otherwise read one JSON
snapshot from stdin and write the answer to stdout. Deterministic: ties break
by game id, no randomness, no network, no clock.
"""

import json
import math
import os
import statistics
import sys

WEIGHTS = [0.5416904944146747, 0.45110639829209154, 0.28304792771060605, -0.17745352415312693, 0.41309150598421124, 0.260084622577946, -0.16097773009292318, 0.22416887788891282, -0.3837056500374528, 0.39112891031420316, 0.2444545808336457, 0.009718464143623607, -0.5079899232059236, 0.14729845465648195, -0.030854062887539377, 0.6657462638182867, 0.1350506264074703, -0.09024994709997039, 0.34432819326123615]
KEYS = ['log_level', 'log_last', 'slope_med', 'slope', 'slope_w', 'slope_med_w', 'slope_med_sq', 'slope_w_sq', 'accel', 'fav', 'sess', 'log_days', 'gap', 'cons_w', 'log_spike', 'plat', 'rel_med', 'new', 'day1']
BIAS = -5.111737642245105
MU = {'log_level': 1.987412973069842, 'log_last': 2.0531341411553092, 'slope_med': -0.0020012116921892947, 'slope': 0.12352616154429844, 'slope_w': 0.013552574585185535, 'slope_med_w': -0.004174071648519934, 'slope_med_sq': 0.006733755941810126, 'slope_w_sq': 0.005131097289761909, 'accel': 0.010278717402100594, 'fav': 0.05246721000601697, 'sess': 13.898709677419355, 'log_days': 1.5516363086419542, 'gap': 1.520616646788211, 'cons_w': 0.5022293286164254, 'log_spike': 0.6994949579814598, 'plat': 0.007484379909871699, 'rel_med': -0.009485591602060995, 'new': 0.09548387096774194, 'day1': 0.022365591397849462}
SD = {'log_level': 0.6380192623723574, 'log_last': 0.6822803567168763, 'slope_med': 0.08203506014853143, 'slope': 0.20431918363770776, 'slope_w': 0.07033793437310264, 'slope_med_w': 0.08140469787130541, 'slope_med_sq': 0.012908464620796945, 'slope_w_sq': 0.009039269075204777, 'accel': 0.1358489176693289, 'fav': 0.029846974926636682, 'sess': 7.74813570720197, 'log_days': 0.6869423068513257, 'gap': 0.6699255080132286, 'cons_w': 0.20034663946146156, 'log_spike': 0.910186955947902, 'plat': 0.01881786968665892, 'rel_med': 0.07916977227106566, 'new': 0.29388212152622956, 'day1': 0.14786944146534775}
TAU = 0.15
NONE_FLOOR = 0.30
MAX_PICKS = 10
ELIGIBLE_MAX_VISITS = 25000
TARGET_VISITS = 100000
FORECAST_DAYS = 30


def _median(xs):
    return statistics.median(xs)


def _ols_log_slope(vals):
    """OLS slope of log(v+1) against day index; 0 for a window under 2 days."""
    k = len(vals)
    if k < 2:
        return 0.0
    ys = [math.log(v + 1) for v in vals]
    mx = (k - 1) / 2.0
    my = sum(ys) / k
    den = sum((x - mx) ** 2 for x in range(k))
    if den == 0:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in enumerate(ys)) / den


def _features(g, plat):
    d = g["daily_visits"]
    n = len(d)
    days = g["days_since_release"]
    m = min(max(days, 1), n)
    w = d[-m:]
    k = len(w)
    ys = [math.log(v + 1) for v in d]
    mx = (n - 1) / 2.0
    my = sum(ys) / n
    den = sum((x - mx) ** 2 for x in range(n))
    slope_ols = sum((x - mx) * (y - my) for x, y in enumerate(ys)) / den if den else 0.0
    diffs = [ys[i + 1] - ys[i] for i in range(n - 1)]
    slope_med = _median(diffs) if diffs else 0.0
    slope_w_raw = _ols_log_slope(w)
    yw = [math.log(v + 1) for v in w]
    diffs_w = [yw[i + 1] - yw[i] for i in range(k - 1)]
    slope_med_w_raw = _median(diffs_w) if diffs_w else 0.0
    shrink = (k - 1) / (k + 1) if k >= 2 else 0.0
    slope_w = slope_w_raw * shrink
    slope_med_w = slope_med_w_raw * shrink
    accel = (_ols_log_slope(d[-7:]) - _ols_log_slope(d[:7])) if days >= 14 else 0.0
    level_post = _median(w)
    last = d[-1]
    need = (TARGET_VISITS - g["visits"]) / float(FORECAST_DAYS)
    med_all = _median(d)
    return {
        "log_level": math.log10(level_post + 1),
        "log_last": math.log10(last + 1),
        "slope_med": slope_med,
        "slope": slope_ols,
        "slope_w": slope_w,
        "slope_med_w": slope_med_w,
        "slope_med_sq": slope_med * slope_med,
        "slope_w_sq": slope_w * slope_w,
        "accel": accel,
        "fav": g["favorites"] / max(1, g["visits"]),
        "sess": g["avg_session_min"],
        "log_days": math.log10(days),
        "gap": math.log10(need / max(level_post, 1.0)),
        "cons_w": (sum(1 for i in range(1, k) if w[i] >= w[i - 1]) / max(1, k - 1)),
        "log_spike": math.log10((max(d) + 1) / (med_all + 1)),
        "plat": plat,
        "rel_med": slope_med - plat,
        "new": 1.0 if days <= 3 else 0.0,
        "day1": 1.0 if days == 1 else 0.0,
    }


def _platform_slope(games):
    """Median OLS log-slope of daily visits across every game in the snapshot:
    the platform's drift, which reveals the week kind."""
    slopes = [_ols_log_slope(g["daily_visits"]) for g in games]
    return _median(slopes) if slopes else 0.0


def _probability(f):
    z = BIAS
    for wi, key in zip(WEIGHTS, KEYS):
        z += wi * (f[key] - MU[key]) / SD[key]
    z = max(-30.0, min(30.0, z))
    return 1.0 / (1.0 + math.exp(-z))


def rank_snapshot(snapshot):
    games = snapshot.get("games", [])
    plat = _platform_slope(games)
    scored = []
    for g in games:
        if g["visits"] >= ELIGIBLE_MAX_VISITS:
            continue
        scored.append((_probability(_features(g, plat)), g["id"]))
    scored.sort(key=lambda t: (-t[0], t[1]))
    if plat < -0.009 and (not scored or scored[0][0] < NONE_FLOOR):
        return []
    return [gid for p, gid in scored[:MAX_PICKS] if p >= TAU]


def main(argv):
    if len(argv) == 3:
        with open(argv[1], "r", encoding="utf-8") as fh:
            snapshot = json.load(fh)
        answer = {"ranked": rank_snapshot(snapshot)}
        with open(argv[2], "w", encoding="utf-8") as fh:
            fh.write(json.dumps(answer) + "\n")
        return 0
    in_dir = "/input"
    out_dir = "/output"
    try:
        names = [n for n in os.listdir(in_dir) if n.endswith(".in")]
    except OSError:
        names = []
    if len(names) == 1:
        case_id = names[0][:-3]
        with open(os.path.join(in_dir, names[0]), "r", encoding="utf-8") as fh:
            snapshot = json.load(fh)
        answer = {"ranked": rank_snapshot(snapshot)}
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, case_id + ".out"), "w", encoding="utf-8") as fh:
            fh.write(json.dumps(answer) + "\n")
        return 0
    data = sys.stdin.read()
    snapshot = json.loads(data) if data.strip() else {"games": []}
    sys.stdout.write(json.dumps({"ranked": rank_snapshot(snapshot)}) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
