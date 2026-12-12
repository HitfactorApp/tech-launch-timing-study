#!/usr/bin/env python3
"""Self-test for analysis_lib on synthetic data with a known answer. Reads no real data.

RUN: labs/.venv/bin/python labs/studies/007-early-topic-coverage/selftest_analysis.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analysis_lib as al  # noqa: E402

FAILS: list[str] = []
ORDER = al.sequence()
NB = 80  # bootstrap resamples in the self-test (the study uses 2,000)


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}")
    if not ok:
        FAILS.append(name)


def synth(effects: dict[str, float], n_topics: int = 200, n_channels: int = 600, seed: int = 1,
          fast_channel_bias: float = 0.0, slope_sd: float = 0.0) -> pd.DataFrame:
    """Topic videos with a known log effect per bin. With fast_channel_bias, 'fast' channels (a third)
    get +bias on every topic video and post mostly in the 0-6 bin: a topic-only model then shows a false
    early advantage; the channel fixed effects remove it. With slope_sd, each channel and each topic gets
    its own random 0-6 effect (mean 0), which correlates errors within channels and within topics."""
    rng = np.random.default_rng(seed)
    topic_fx = rng.normal(0, 0.5, n_topics)
    ch_slope = rng.normal(0, slope_sd, n_channels)
    tp_slope = rng.normal(0, slope_sd, n_topics)
    fast = rng.random(n_channels) < 1 / 3
    rows = []
    for c in range(n_channels):
        for _ in range(rng.integers(6, 14)):
            t = rng.integers(0, n_topics)
            if fast[c] and rng.random() < 0.7:
                b = ORDER[0]
            else:
                b = al.labels(al.CONF_BINS)[rng.integers(0, len(al.CONF_BINS))]
            y = topic_fx[t] + effects.get(b, 0.0) + (fast_channel_bias if fast[c] else 0.0) + rng.normal(0, 0.8)
            if b == ORDER[0]:
                y += ch_slope[c] + tp_slope[t]
            rows.append({"topic_id": f"t{t}", "channel_id": f"c{c}", "bin": b, "log_mult": y})
    df = pd.DataFrame(rows)
    df["multiple"] = np.exp(df["log_mult"])
    return df


def test_bins() -> None:
    check("bin 0", al.bin_label(0) == "0-6")
    check("bin 29", al.bin_label(29) == "7-29")
    check("bin 364", al.bin_label(364) == "180-364")
    check("bin 365 out", al.bin_label(365) is None)
    check("descriptive bin 13", al.bin_label(13, al.DESC_BINS) == "7-13")
    check("merged bin 20", al.bin_label(20, al.MERGED_BINS) == "0-29")


def test_holdout_share() -> None:
    share = np.mean([al.is_holdout(f"channel_UC{i:022d}") for i in range(20000)])
    check("holdout about 30%", 0.29 < share < 0.31, f"{share:.3f}")


def test_baseline_sql() -> None:
    con = duckdb.connect()
    # One channel, 40 uploads one day apart, views = 100 * (i + 1). Videos 10 and 20 are topic videos.
    con.execute(
        """CREATE TABLE seq AS SELECT 'c1' AS channel_id, 'v' || i AS video_id,
           TIMESTAMP '2024-01-01' + to_days(i::INT) AS published_at, 100 * (i + 1) AS views,
           i NOT IN (10, 20) AS in_pool FROM range(40) r(i)"""
    )
    al.build_baseline(con)
    base, k = con.execute("SELECT base, k FROM baseline WHERE video_id = 'v20'").fetchone()
    nb = sorted([100 * (i + 1) for i in list(range(4, 10)) + list(range(11, 20)) + list(range(21, 36))])
    check("baseline skips topic videos, k = 15", k == 15 and base == (nb[14] + nb[15]) / 2, f"base {base} k {k}")
    base36, k36 = con.execute("SELECT base, k FROM baseline WHERE video_id = 'v36'").fetchone()
    check("baseline needs 5 after", base36 is None and k36 == 3, f"{base36} {k36}")
    base33, k33 = con.execute("SELECT base, k FROM baseline WHERE video_id = 'v33'").fetchone()
    vals = sorted([100 * (i + 1) for i in list(range(27, 33)) + list(range(34, 40))])
    check("baseline symmetric k", k33 == 6 and base33 == (vals[5] + vals[6]) / 2, f"{base33} {k33}")
    bp, npr = con.execute("SELECT base_prior, n_prior FROM baseline WHERE video_id = 'v20'").fetchone()
    check("one-sided baseline uses the pool uploads before", npr == 19 and bp == float(np.median(
        [100 * (i + 1) for i in range(20) if i != 10])), f"{bp} {npr}")
    # Same-time uploads: the order is (published_at, video_id).
    con.execute(
        """CREATE TABLE seq2 AS SELECT 'c1' AS channel_id, 'v' || lpad(i::VARCHAR, 2, '0') AS video_id,
           TIMESTAMP '2024-01-01' AS published_at, 100 * (i + 1) AS views, i <> 20 AS in_pool FROM range(41) r(i)"""
    )
    al.build_baseline(con, seq="seq2", out="b2")
    b2 = con.execute("SELECT base FROM b2 WHERE video_id = 'v20'").fetchone()[0]
    check("tie rule: video id orders same-time uploads", b2 == float(np.median(
        [100 * (i + 1) for i in list(range(5, 20)) + list(range(21, 36))])), str(b2))


def test_classify() -> None:
    lg = math.log
    check("better", al.classify((0.01, 0.3)) == "better")
    check("better comes before no better", al.classify((0.02, 0.1)) == "better")
    check("no better inside the margins", al.classify((lg(0.9), lg(1.15))) == "no better")
    check("worse", al.classify((-0.3, -0.01)) == "worse")
    check("wide is unclear", al.classify((-0.3, 0.3)) == "unclear")
    check("missing interval is unclear", al.classify((float("nan"), 0.3)) == "unclear")
    check("over 5% missing resamples is unclear", al.classify((0.1, 0.3), nan_share=0.06) == "unclear")


def test_mh_risk_ratio() -> None:
    """Topic A: 50% hits, mostly bin-1 rows. Topic B: 10% hits, mostly reference rows. True RR = 1 in
    each topic, so the raw ratio is biased and the topic-stratified ratio is 1."""
    rows = [("A", 1, 1)] * 50 + [("A", 1, 0)] * 50 + [("A", 0, 1)] * 5 + [("A", 0, 0)] * 5 \
        + [("B", 1, 1)] * 1 + [("B", 1, 0)] * 9 + [("B", 0, 1)] * 10 + [("B", 0, 0)] * 90
    topic = np.array([0 if r[0] == "A" else 1 for r in rows])
    in1 = np.array([float(r[1]) for r in rows])
    hit = np.array([float(r[2]) for r in rows])
    raw = hit[in1 > 0].mean() / hit[in1 == 0].mean()
    mh = al.mh_risk_ratio(hit, in1, 1 - in1, topic, np.ones(len(rows)))
    check("risk ratio is compared within topics", bool(raw > 2) and abs(mh - 1) < 1e-9, f"raw {raw:.2f} mh {mh:.3f}")


def test_window_found() -> None:
    eff = {"0-6": math.log(1.6), "7-29": math.log(1.4), "30-89": math.log(1.03)}
    df = synth(eff, fast_channel_bias=0.4)
    res = al.analyse(df, n_boot=NB)
    for b, v in eff.items():
        check(f"two-way FE recovers {b}", abs(res.beta[b] - v) < 0.1, f"est {res.beta[b]:.3f} true {v:.3f}")
    check("fixed sequence stops after 7-29", res.n_better == 2, f"{res.classes}")
    check("verdict window found", res.verdict == "window found", res.verdict)
    topic_only = al.analyse(df, n_boot=10, channel_fe=False)
    check("topic-only model is biased by fast channels", topic_only.beta["0-6"] - eff["0-6"] > 0.15,
          f"topic-only {topic_only.beta['0-6']:.3f}")


def test_late_peak() -> None:
    """Reviewer case: 0-6 at +10%, 7-29 at +40%. The window must not be called meaningful."""
    df = synth({"0-6": math.log(1.10), "7-29": math.log(1.40)}, seed=6, n_channels=1500)
    res = al.analyse(df, n_boot=NB)
    check("late peak is not 'window found'", res.verdict != "window found",
          f"{res.verdict} {res.classes} beta0 {res.beta['0-6']:.3f}")


def test_null_with_fast_channels() -> None:
    df = synth({}, seed=3, fast_channel_bias=0.4, n_channels=1500)
    res = al.analyse(df, n_boot=NB)
    check("null with fast channels: no meaningful advantage", res.verdict == "no meaningful advantage",
          f"{res.verdict} {res.classes}")


def test_small_advantage() -> None:
    df = synth({"0-6": math.log(1.10)}, seed=4, n_channels=1500)
    res = al.analyse(df, n_boot=NB)
    check("+10% gives small advantage", res.verdict == "small advantage",
          f"{res.verdict} beta {res.beta['0-6']:.3f} {res.classes}")


def _res(classes: list[str], beta0: float, verdict: str) -> al.Result:
    cls = dict(zip(ORDER, classes + ["unclear"] * (len(ORDER) - len(classes))))
    e = 0
    for b in ORDER:
        if cls[b] != "better":
            break
        e += 1
    return al.Result(ORDER, {ORDER[0]: beta0}, {}, {}, {}, cls, e, verdict, "")


def test_fork_rule() -> None:
    head = _res(["better", "better", "no better"], 0.3, "window found")
    check("fork that only lost precision holds",
          al.fork_holds(head, _res(["better", "unclear", "unclear"], 0.25, "window found")))
    check("fork that ends the window earlier fails",
          not al.fork_holds(head, _res(["better", "no better"], 0.25, "window found")))
    check("fork better where the headline closed fails",
          not al.fork_holds(head, _res(["better", "better", "better"], 0.3, "window found")))
    check("fork first-bin estimate below half fails (+40% to +1%)",
          not al.fork_holds(_res(["better"], math.log(1.4), "window found"), _res(["unclear"], 0.01, "inconclusive")))
    check("fork with no first-bin estimate fails a window",
          not al.fork_holds(head, _res(["unclear"], float("nan"), "inconclusive")))
    check("fork small advantage above half of a window found holds (rule (c) checks size)",
          al.fork_holds(head, _res(["better", "better", "no better"], 0.17, "small advantage")))
    check("fork small advantage below half of a window found fails",
          not al.fork_holds(head, _res(["better", "better", "no better"], 0.12, "small advantage")))
    nma = _res(["no better"], 0.02, "no meaningful advantage")
    check("no-advantage headline vs fork 'worse' fails", not al.fork_holds(nma, _res(["worse"], -0.1, "early videos did worse")))
    check("no-advantage headline vs fork better at +25% fails",
          not al.fork_holds(nma, _res(["better"], 0.25, "window found")))
    check("no-advantage headline vs inconclusive fork holds", al.fork_holds(nma, _res(["unclear"], 0.05, "inconclusive")))


def test_power() -> None:
    r = al.Result(ORDER, {}, {ORDER[0]: (0.0, 0.2)}, {}, {}, {}, 0, "", "")
    check("projected half-width", abs(al.projected_halfwidth(r, 700, 300) - 0.1 * math.sqrt(700 / 300)) < 1e-12)


def test_false_positive_rate() -> None:
    """No true effect, but each channel and each topic has its own random 0-6 effect. The two-way
    interval must keep false 'better' or 'worse' calls near 5%: at most 2 of 20 data sets."""
    wrong = 0
    for s in range(20):
        df = synth({}, seed=100 + s, n_topics=120, n_channels=300, slope_sd=0.25)
        res = al.analyse(df, n_boot=60)
        wrong += res.classes[ORDER[0]] in ("better", "worse")
    check("two-way interval false-positive rate", wrong <= 2, f"{wrong} of 20")


def test_unidentified() -> None:
    """With no reference rows the bin dummies sum to one, which the topic effects absorb: no bin is
    identified, so every estimate is missing, not an arbitrary least-squares value."""
    df = synth({ORDER[0]: 0.3}, n_topics=60, n_channels=150)
    est = al.fit_bins(df, al.bin_dummies(df, ORDER))
    check("all bins identified with reference rows", all(not math.isnan(v) for v in est.values()))
    no_ref = pd.DataFrame(df[df["bin"] != al.REFERENCE_BIN]).reset_index(drop=True)
    est = al.fit_bins(no_ref, al.bin_dummies(no_ref, ORDER))
    check("no reference rows: every bin missing", all(math.isnan(v) for v in est.values()), str(est))


def test_same_channel_topic() -> None:
    """No true bin effect, but a channel covers early the topics where it does well (a channel-topic
    level that raises the chance of an early video). Channel plus topic effects show a false early
    advantage; one effect per channel-topic pair removes it."""
    rng = np.random.default_rng(5)
    rows = []
    for c in range(400):
        for t in rng.choice(80, 3, replace=False):
            u = rng.normal(0, 0.6)
            p_early = 1 / (1 + math.exp(-2 * u))
            for _ in range(4):
                b = ORDER[0] if rng.random() < p_early * 0.6 else al.labels(al.CONF_BINS)[rng.integers(1, 5)]
                rows.append({"topic_id": f"t{t}", "channel_id": f"c{c}", "bin": b,
                             "log_mult": u + rng.normal(0, 0.5)})
    df = pd.DataFrame(rows)
    two_way = al.fit_bins(df, al.bin_dummies(df, ORDER))[ORDER[0]]
    cell = al.analyse(df, n_boot=40, cell_fe=True)
    check("same channel and topic removes the pair level", two_way > 0.1 and abs(cell.beta[ORDER[0]]) < 0.06,
          f"two-way {two_way:.3f} cell {cell.beta[ORDER[0]]:.3f}")


def test_locked_hash() -> None:
    """The one commit allowed after the tag sets PREREG_DOI; it must not change the locked hash of
    freeze.py. Any other edit must."""
    import shutil
    import tempfile
    import freeze as fz
    here = fz.HERE
    with tempfile.TemporaryDirectory() as d:
        fz.HERE = Path(d)
        try:
            shutil.copy(here / "freeze.py", Path(d) / "freeze.py")
            base = fz.locked_hash("freeze.py")
            p = Path(d) / "freeze.py"
            p.write_text(p.read_text().replace('\nPREREG_DOI = ""\n', '\nPREREG_DOI = "10.5281/zenodo.1"\n', 1))
            doi_set = 'PREREG_DOI = "10.5281/zenodo.1"' in p.read_text()
            same = fz.locked_hash("freeze.py")
            p.write_text(p.read_text().replace("EXPECTED_TOPICS = 715", "EXPECTED_TOPICS = 716"))
            other = fz.locked_hash("freeze.py")
        finally:
            fz.HERE = here
    check("DOI commit keeps the locked hash", doi_set and base == same)
    check("any other edit changes the locked hash", base != other)


def test_gate_fail_wording() -> None:
    import run_analysis as ra
    order = al.sequence(al.MERGED_BINS)
    res = al.Result(order, {order[0]: 0.3}, {order[0]: (0.1, 0.5)}, {}, {}, {b: "better" for b in order},
                    len(order), "window found", "")
    text = ra.wording(res)
    check("failed gate: day 0 is the first spread, not a launch", "first spread on YouTube" in text
          and "of a launch" not in text)
    check("all bins better: claim ends at day 179", "through day 179" in text)
    check("H2 failing the correction is stated", "not significant" in ra.wording(res, bh_pass=False))
    worse = al.Result(order, {order[0]: -0.3}, {order[0]: (-0.5, -0.1)}, {}, {}, {b: "worse" for b in order},
                      0, "early videos did worse", "")
    check("verdict 4 also states a failed correction", "not significant" in ra.wording(worse, bh_pass=False))
    closed = al.Result(order, {order[0]: 0.3}, {order[0]: (0.1, 0.5)}, {}, {},
                       {order[0]: "better", order[1]: "no better", order[2]: "better"}, 1, "window found", "no better")
    check("closed window says later bins are not tested", "not part of this test" in ra.wording(closed))


def test_gate_rule() -> None:
    """The onset gate result is computed from the table: stop at 60 verified, median error and 7-day share."""
    import datetime as dt
    import freeze as fz
    d0 = dt.date(2025, 3, 1)
    from collections.abc import Sequence
    def table(errs: Sequence[int | None]) -> list:
        return [(i + 1, f"t{i}", d0, None if e is None else d0 - dt.timedelta(days=e)) for i, e in enumerate(errs)]
    def outcome(errs: Sequence[int | None]) -> str:
        try:
            return fz.gate_result(table(errs))[0]
        except SystemExit:
            return "refused"
    good = [0] * 30 + [None] * 5 + [1] * 24 + [9] * 6
    check("gate passes: 60 verified, median 0 to 1, 90% within 7", outcome(good) == "pass")
    check("gate no-launch share", abs(fz.gate_result(table(good))[1]["no_launch_share"] - 5 / 65) < 1e-9)
    check("gate fails: only 89% within 7 days", outcome([0] * 53 + [9] * 7) == "fail")
    check("gate fails: median error 3 days", outcome([3] * 60) == "fail")
    check("gate refuses rows after the 60th verified", outcome([0] * 60 + [None]) == "refused")
    check("gate refuses fewer than 60 verified before draw 120", outcome([0] * 50) == "refused")
    check("gate fails: fewer than 60 verified in 120 draws", outcome([0] * 50 + [None] * 70) == "fail")
    gap = table([0] * 60)
    gap[5] = (99,) + gap[5][1:]
    try:
        fz.gate_result(gap)
        check("gate refuses a gap in the draw numbers", False)
    except SystemExit:
        check("gate refuses a gap in the draw numbers", True)


def test_bh() -> None:
    check("BH", al.benjamini_hochberg([0.001, 0.02, 0.04, 0.5]) == [True, True, False, False])


if __name__ == "__main__":
    test_bins()
    test_holdout_share()
    test_baseline_sql()
    test_classify()
    test_mh_risk_ratio()
    test_bh()
    test_unidentified()
    test_locked_hash()
    test_gate_rule()
    test_gate_fail_wording()
    test_fork_rule()
    test_power()
    test_window_found()
    test_late_peak()
    test_null_with_fast_channels()
    test_small_advantage()
    test_same_channel_topic()
    test_false_positive_rate()
    print(f"{'ALL PASS' if not FAILS else 'FAILED: ' + ', '.join(FAILS)}")
    sys.exit(1 if FAILS else 0)
