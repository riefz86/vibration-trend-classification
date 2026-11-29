"""Vibration Trend Classification and Onset Estimation.

Reads one JSON line per case from MAKEFUN_INPUT_DIR (default /input):
{"timestamps": [...elapsed days...], "values": [...positive amplitudes...]}
and writes one JSON line per case to MAKEFUN_OUTPUT_DIR (default /output):
{"label": <one of the five labels>, "onset_time": <days or null>}.

Method (all in log10 amplitude, deterministic, stdlib only):
  * Inactive (floor) readings are separated from active ones by the largest
    gap (>= 0.15 dex) in the sorted log values whose lower side is a small
    absolute amplitude (<= 0.25); everything at or below the floor is inactive.
  * Fewer than 15 active readings, or an active span under 14 days, is
    insufficient_data (rules A/B).
  * Active readings are grouped into blocks (about 30 blocks, never spanning
    a time gap over 7 days); the baseline is the densest level among the
    early block medians, which tolerates recurring operating levels.
  * No block median departs more than 0.07 dex (and no single block more
    than 0.15 dex) above the baseline: no_change.
  * A spike is a high run of at least 3 elevated readings spanning at
    least 1 day, well above the baseline, whose level afterwards falls
    back toward the baseline; a transient at the very start (too few
    readings before it to confirm a change) is not a spike.
  * Otherwise the main departure run gives the onset (first run of 3
    consecutive readings above the departure threshold). A departure only
    at the very end with 2-5 elevated readings is insufficient_data
    (rule C); a late level barely above the baseline is drift, no_change.
  * A step is separated from a sustained rise by the level's behaviour
    after the transition (regression over the post-onset readings plus a
    mid-vs-late median comparison); a step's onset is refined with a
    change-point scan and a walk back to the pre-transition level.
"""

import json
import math
import os
import statistics as st

DEP = 0.07          # departure threshold above baseline, in dex
FLOOR_GAP = 0.15    # minimum log gap that can separate floor readings
FLOOR_CAP = 0.25    # floor readings are small absolute amplitudes
GAP_SPLIT = 7.0     # a block never spans a time gap longer than this (days)


def pct(vals, p):
    s = sorted(vals)
    i = (len(s) - 1) * p
    lo = int(i)
    hi = min(lo + 1, len(s) - 1)
    f = i - lo
    return s[lo] * (1 - f) + s[hi] * f


def densest_base(meds):
    """Baseline = median of the densest +-0.05 dex window among early
    block medians (tie -> the higher centre)."""
    best = None
    for c in meds:
        inside = [x for x in meds if abs(x - c) <= 0.05]
        key = (len(inside), c)
        if best is None or key > best[0]:
            best = (key, inside)
    return st.median(best[1])


def build_runs(blocks, bm, thr):
    """Consecutive blocks with median above thr, split on time gaps."""
    B = len(blocks)
    runs = []
    i = 0
    while i < B:
        if bm[i] > thr:
            j = i
            while j + 1 < B and bm[j + 1] > thr and \
                    (blocks[j + 1][0] - blocks[j][1]) <= GAP_SPLIT:
                j += 1
            runs.append((i, j))
            i = j + 1
        else:
            i += 1
    return runs


def sustained_first(ta, y, start, na, thr):
    """First reading at or after `start` that begins 3 consecutive
    readings above thr; falls back to the last above-thr reading."""
    for k in range(start, na):
        if y[k] > thr and k + 2 < na and y[k + 1] > thr and y[k + 2] > thr:
            return ta[k]
    for k in range(na - 1, start - 1, -1):
        if y[k] > thr:
            return ta[k]
    return None


def classify(t, v):
    n = len(t)
    logs = sorted(math.log10(x) for x in v)
    gaps = [(logs[i + 1] - logs[i], logs[i]) for i in range(n - 1)]
    cands = [g for g in gaps if g[0] >= FLOOR_GAP]
    floor_max = None
    if cands:
        pool = [g for g in cands if g[1] <= math.log10(FLOOR_CAP)]
        if pool:
            g = max(pool, key=lambda x: x[0])
            floor_max = 10 ** g[1]
    act = [(ti, vi) for ti, vi in zip(t, v)
           if floor_max is None or vi > floor_max]
    na = len(act)
    if na < 15:
        return "insufficient_data", None
    ta = [a[0] for a in act]
    if ta[-1] - ta[0] < 14:
        return "insufficient_data", None
    y = [math.log10(a[1]) for a in act]
    m = max(3, na // 30)
    blocks = []
    i = 0
    while i < na:
        j = i + 1
        while j < na and j - i < m and (ta[j] - ta[j - 1]) <= GAP_SPLIT:
            j += 1
        blocks.append((ta[i], ta[j - 1], st.median(y[i:j]), j - i, i))
        i = j
    B = len(blocks)
    bm = [b[2] for b in blocks]
    span = ta[-1] - ta[0]
    n_base = max(4, int(B * 0.4))
    base = densest_base(bm[:n_base])
    base_low = pct(bm[:n_base], 0.10)
    peak = pct(bm, 0.90)
    exc = peak - base
    excmax = max(bm) - base
    if exc < DEP and excmax < 0.15:
        return "no_change", None
    exc = max(exc, excmax)
    thr = base + DEP
    runs = build_runs(blocks, bm, thr)
    kept = []
    for (i, j) in runs:
        t0, t1 = blocks[i][0], blocks[j][1]
        cnt = sum(blocks[k][3] for k in range(i, j + 1))
        nblk = j - i + 1
        decline = bm[i] - bm[j]
        run_med = st.median(bm[i:j + 1])
        is_tail = (j == B - 1)
        if (t1 - t0) < 2.5 and (nblk <= 2 or decline >= 0.05) \
                and run_med < base + 0.20 and not is_tail:
            continue
        kept.append((i, j, t0, t1, cnt))
    if not kept:
        return "no_change", None
    # --- spike test via high runs ---
    high_thr = base + max(0.10, 0.5 * exc)
    hruns = build_runs(blocks, bm, high_thr)
    best_h = None
    best_hi = -1e9
    for (i, j) in hruns:
        t0, t1 = blocks[i][0], blocks[j][1]
        # Expand the elevated run beyond the high run's blocks while
        # readings stay above high_thr.
        s0 = blocks[i][4]
        e0 = blocks[j][4] + blocks[j][3] - 1
        while s0 > 0 and y[s0 - 1] > high_thr:
            s0 -= 1
        while e0 < na - 1 and y[e0 + 1] > high_thr:
            e0 += 1
        elev = [k for k in range(s0, e0 + 1) if y[k] > high_thr]
        if len(elev) < 3:
            continue
        if (ta[elev[-1]] - ta[elev[0]]) < 1.0:
            continue
        # A confirmed change needs >= 6 readings before onset spanning
        # >= 10 days; a transient at the very start is not a spike.
        n_pre = sum(1 for k in range(na) if ta[k] < t0)
        if n_pre < 6 or (t0 - ta[0]) < 10.0:
            continue
        if t1 >= ta[0] + 0.80 * span:
            continue
        post = [bm[k] for k in range(j + 1, B)]
        if not post:
            continue
        post_lvl = st.median(post)
        hi_lvl = max(bm[i:j + 1])
        if hi_lvl < base + 0.15:
            continue
        if (hi_lvl - post_lvl) >= 0.08 and (post_lvl - base) < 0.15:
            if hi_lvl > best_hi:
                best_hi = hi_lvl
                best_h = (i, j, t0, t1, len(elev))
    if best_h is not None:
        i = best_h[0]
        onset = sustained_first(ta, y, blocks[i][4], na, thr)
        return "spike_recovery", onset
    # --- main run: kept run containing the max block, else longest ---
    pk = max(range(B), key=lambda k: bm[k])
    main = None
    for r in kept:
        if r[0] <= pk <= r[1]:
            main = r
            break
    if main is None:
        main = max(kept, key=lambda r: r[4])
    # Extend backward across pure time gaps (no below-threshold blocks
    # between) if there is no level drop.
    while True:
        prev = None
        for r in kept:
            if r[1] < main[0] and all(bm[k] > thr
                                     for k in range(r[1] + 1, main[0])):
                if prev is None or r[1] > prev[1]:
                    prev = r
        if prev is None:
            break
        lvl_prev = st.median(bm[prev[0]:prev[1] + 1])
        lvl_main = st.median(bm[main[0]:main[1] + 1])
        if lvl_prev > lvl_main + 0.05:
            break
        main = (prev[0], main[1], prev[2], main[3], prev[4] + main[4])
    i0, j0, rt0, rt1, rcnt = main
    # Tail-only departure (rule C).
    if blocks[i0][0] >= ta[0] + 0.85 * span:
        idx0 = blocks[i0][4]
        cnt = sum(1 for k in range(idx0, na) if y[k] > thr)
        tail_mid = (ta[idx0 - 1] + ta[idx0]) / 2 if idx0 > 0 else ta[idx0]
        tail_time = ta[-1] - tail_mid
        run_med = st.median(bm[i0:j0 + 1])
        if bm[-1] < thr or run_med < base_low + 0.12:
            return "no_change", None
        if cnt <= 5:
            return "insufficient_data", None
    onset = sustained_first(ta, y, blocks[i0][4], na, thr)
    if onset is None:
        onset = blocks[i0][0]
    idx_on = next(k for k in range(na) if ta[k] >= onset)
    post_cnt = na - idx_on
    if post_cnt < 6:
        return "insufficient_data", None

    def _linreg(xs, ys):
        n = len(xs)
        if n < 3:
            return 0.0, 0.0
        mx = sum(xs) / n
        my = sum(ys) / n
        sxx = sum((x - mx) ** 2 for x in xs)
        if sxx <= 0:
            return 0.0, my
        slope = sum((x - mx) * (yy - my) for x, yy in zip(xs, ys)) / sxx
        return slope, my - slope * mx

    # Step vs sustained rise: does the level keep climbing after the
    # transition, or does it settle? Regression over the post-onset
    # readings plus a mid-vs-late median comparison; a slope-only
    # fallback for late onsets with too little post data.
    post_idx = [k for k in range(na) if ta[k] >= onset + 15.0]
    mid_r = [y[k] for k in range(na) if onset + 15.0 <= ta[k] < onset + 25.0]
    late_r = [y[k] for k in range(na) if ta[k] >= ta[-1] - 10.0]
    if len(post_idx) >= 4 and onset + 25.0 <= ta[-1]:
        xs = [ta[k] for k in post_idx]
        ys = [y[k] for k in post_idx]
        slope, _ = _linreg(xs, ys)
        rise_reg = slope * (xs[-1] - xs[0])
        rise_med = None
        if len(mid_r) >= 5 and len(late_r) >= 5:
            rise_med = st.median(late_r) - st.median(mid_r)
        reg_thr = 0.05 if rise_med is not None else 0.12
        is_rise = rise_reg > reg_thr and (rise_med is None or rise_med > 0.05)
        if is_rise:
            return "sustained_rise", onset
    else:
        t_start = onset + 5.0
        lb = [(blocks[k][0], bm[k]) for k in range(B)
              if blocks[k][0] >= t_start]
        if len(lb) >= 3:
            xs = [p[0] for p in lb]
            ys = [p[1] for p in lb]
            slope, _ = _linreg(xs, ys)
            rise_final = slope * (xs[-1] - xs[0])
        else:
            rise_final = 0.0
        if rise_final > 0.05:
            return "sustained_rise", onset
    # Late level vs baseline: a real step leaves the level clearly above
    # the baseline; slow drift does not.
    late_lvl = [y[k] for k in range(na) if ta[k] >= ta[0] + 0.80 * span]
    if late_lvl:
        jump = st.median(late_lvl) - base
        if jump < 0.05:
            return "no_change", None
    # Refine the step onset: change-point in a +-20 day window, then
    # walk back to the pre-transition level.
    wlo = onset - 20.0
    whi = onset + 20.0
    wi = [k for k in range(na) if wlo <= ta[k] <= whi]
    if len(wi) >= 8:
        wy = [y[k] for k in wi]
        best_k = None
        best_sc = -1.0
        for kk in range(2, len(wi) - 1):
            m1 = sum(wy[:kk]) / kk
            m2 = sum(wy[kk:]) / (len(wy) - kk)
            sc = abs(m2 - m1) * math.sqrt(min(kk, len(wy) - kk))
            if sc > best_sc:
                best_sc = sc
                best_k = kk
        if best_k is not None:
            ci = wi[best_k]
            pre_lvl = st.median(wy[:best_k])
            # Walk back while the 3-reading median stays above the
            # pre-transition level + 0.04 dex.
            while ci > 0 and ci - 2 >= 0 and \
                    st.median(y[ci - 2:ci + 1]) > pre_lvl + 0.04:
                ci -= 1
            onset = ta[ci]
    return "step_stable", onset


def solve_case(data):
    """Classify one parsed input dict; never raises on odd input."""
    try:
        t = [float(x) for x in data["timestamps"]]
        v = [float(x) for x in data["values"]]
    except (KeyError, TypeError, ValueError):
        return "insufficient_data", None
    pairs = [(ti, vi) for ti, vi in zip(t, v)
             if math.isfinite(ti) and math.isfinite(vi) and vi > 0]
    if len(pairs) < 4:
        return "insufficient_data", None
    pairs.sort()
    t = [p[0] for p in pairs]
    v = [p[1] for p in pairs]
    if any(t[i + 1] <= t[i] for i in range(len(t) - 1)):
        return "insufficient_data", None
    try:
        return classify(t, v)
    except Exception:
        return "insufficient_data", None


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(os.listdir(in_dir)):
        if not name.endswith(".in"):
            continue
        stem = name[:-3]
        in_path = os.path.join(in_dir, name)
        out_path = os.path.join(out_dir, stem + ".out")
        try:
            with open(in_path, "r", encoding="utf-8") as f:
                data = json.loads(f.readline())
            label, onset = solve_case(data)
        except Exception:
            label, onset = "insufficient_data", None
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(json.dumps({"label": label, "onset_time": onset}) + "\n")


if __name__ == "__main__":
    main()
