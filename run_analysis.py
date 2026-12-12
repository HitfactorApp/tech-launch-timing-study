#!/usr/bin/env python3
"""Study 007 analysis runner. Implements preregistration.md; where they differ, the pre-registration governs.

RUN (after freeze.py)
    # 1. Power go/no-go, exploration channels only (the holdout is not read; prints the width only):
    labs/.venv/bin/python labs/studies/007-early-topic-coverage/run_analysis.py power
    # 2. The holdout, once:
    labs/.venv/bin/python labs/studies/007-early-topic-coverage/run_analysis.py holdout

The onset gate result is read from freeze/onset-gate.md, fixed before the tag. On fail, bins 0-6 and 7-29
merge into 0-29 everywhere and only rows that pass the complete-bin rule for 0-29 stay. Both stages refuse
to run unless every locked file matches the tagged pre-registration.

OUTPUT: aggregates/<stage>.json and freeze/holdout-read.md (both committed and pushed to the public
repository right after the holdout read).
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import json
import math
import sys
from pathlib import Path
from typing import cast

import duckdb
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analysis_lib as al  # noqa: E402
import freeze as fz  # noqa: E402

STORE = HERE / "study_007.duckdb"
AGG = HERE / "aggregates"
HOLDOUT_MARK_REL = "freeze/holdout-read.md"  # same path in the study folder and the public repository
HOLDOUT_MARK = HERE / HOLDOUT_MARK_REL
COLS = ("video_id, channel_id, topic_id, topic_label, onset, onset_year, ch_30d, n_phrases, bin, bin_desc, "
        "bin_merged, complete_merged, log_mult, multiple, multiple_one_sided, onset_defining, vendor_channel, "
        "traffic_type, channel_format, versioned, first_video, holdout")
MIN_GROUP_ROWS = 300  # exploratory subgroups below this size are skipped


def load(con: duckdb.DuckDBPyConnection, table: str, holdout: bool, gate: str) -> tuple[pd.DataFrame, list]:
    # Fixed row order (video id, then topic id): the bootstrap numbers channels and topics in the order
    # they first appear, so the same seed gives the same intervals for every reproducer.
    df = con.execute(f"SELECT {COLS} FROM {table} WHERE holdout = ? ORDER BY video_id, topic_id", [holdout]).df()
    bins = al.CONF_BINS
    if gate == "fail":
        df = df[df["complete_merged"]].copy()
        df["bin"] = df["bin_merged"]
        bins = al.MERGED_BINS
    return df.reset_index(drop=True), bins


def as_dict(res: al.Result) -> dict:
    d = dataclasses.asdict(res)
    d["percent"] = {b: math.expm1(v) if not math.isnan(v) else None for b, v in res.beta.items()}
    return d


FIRST_BIN_NAME = {"0-6": "launch week", "0-29": "the first month"}  # 0-29 only after a failed onset gate


def _pct(x: float) -> str:
    return "n/a" if math.isnan(x) else f"{round(100 * math.expm1(x))}%"


def wording(res: al.Result, bh_pass: bool = True) -> str:
    """The fixed sentence for the verdict (preregistration.md, "Fixed wordings"). F is the first bin's
    name and range, P its estimate with its interval, N the last day of the window, M the range of the
    closing bin. After a failed onset gate (first bin 0-29) the day 0 is the day a topic first spread on
    YouTube, and the wording says so."""
    first = res.order[0]
    name = f"{FIRST_BIN_NAME[first]} (days {first})"
    lo, hi = res.ci[first]
    pct = f"{_pct(res.beta[first])} (95% interval {_pct(lo)} to {_pct(hi)})"
    gate_failed = first == "0-29"
    day0 = "the day a new topic first spread on YouTube" if gate_failed else "a launch"
    late = "6 to 12 months after that day" if gate_failed else "6 to 12 months after launch"
    if res.n_better >= 1:
        last = res.order[res.n_better - 1]
        days = al.bin_end(last)
        lead = (f"Videos published within {days} days of {day0} did better than videos made {late}, "
                f"each against its own channel's typical video. In {name} the gain was {pct}.")
        if res.verdict == "small advantage":
            lead += " That is below the 20% we set as meaningful."
        if not bh_pass:
            lead += NOT_SIGNIFICANT
        if res.n_better == len(res.order):
            return lead + f" The advantage lasted through day {days}, the last day we tested."
        nxt = res.order[res.n_better]
        tail = {"no better": f" In days {nxt}, the difference was too small to matter (between -16.7% and +20%).",
                "worse": f" By days {nxt}, videos did worse than the 6-to-12-month videos.",
                "unclear": f" From days {nxt} on, the data cannot tell."}[res.closing]
        return lead + tail + LATER_BINS
    if res.verdict == "early videos did worse":
        return f"Videos published in {name} did worse ({pct})." + ("" if bh_pass else NOT_SIGNIFICANT)
    return {"no meaningful advantage": "We can rule out an early advantage of 20% or more, and an early "
                                       "penalty of 16.7% or more.",
            "inconclusive": "The data cannot tell whether early videos do better."}[res.verdict]


NOT_SIGNIFICANT = " After the correction for the number of tests, this result is not significant."
LATER_BINS = " Later bins are shown in the chart but are not part of this test."


def stage_power(con: duckdb.DuckDBPyConnection, gate: str) -> dict:
    """Only the projected half-width and the MDE are written; the exploration estimates, classes and
    verdict are not, so nothing about the direction of the result is seen before the holdout read."""
    df, bins = load(con, "analysis_rows", holdout=False, gate=gate)
    res = al.analyse(df, bins=bins)
    n_expl = int(df["channel_id"].nunique())
    # Same row set as the exploration count: after a failed gate, only rows that pass the merged rule.
    merged = " AND complete_merged" if gate == "fail" else ""
    n_hold = int(con.execute(
        f"SELECT count(DISTINCT channel_id) FROM analysis_rows WHERE holdout{merged}").fetchone()[0])
    hw = al.projected_halfwidth(res, n_expl, n_hold)
    return {"onset_gate": gate, "channels_exploration": n_expl, "channels_holdout": n_hold, "projected_halfwidth_log": hw,
            "projected_halfwidth_log_by_bin": al.projected_halfwidths(res, n_expl, n_hold),
            "limit_log": al.UP,
            "go": hw <= al.UP,
            # Smallest launch-week effect found with 80% power at a two-sided 5% level.
            "mde_percent": math.expm1(hw * (1.959964 + 0.841621) / 1.959964),
            "note": "If go is false, the report states before the holdout read that the study cannot separate "
                    "'no meaningful advantage' from 'inconclusive'."}


def rows(df: pd.DataFrame, mask) -> pd.DataFrame:
    """The rows of df where mask is true, with a fresh index."""
    return cast(pd.DataFrame, df.loc[mask]).reset_index(drop=True)


def ref_topics_only(df: pd.DataFrame) -> pd.DataFrame:
    keep = df.loc[df["bin"] == al.REFERENCE_BIN, "topic_id"].unique().tolist()
    return rows(df, df["topic_id"].isin(keep))


def equal_topic_weight(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    counts = {str(k): int(v) for k, v in out["topic_id"].value_counts().items()}
    size = np.array([counts[str(t)] for t in out["topic_id"]], dtype=float)
    out["w"] = 1.0 / size
    return out


def reference_90(df: pd.DataFrame, bins: list) -> tuple[pd.DataFrame, list]:
    """Exploratory: reference bin 90-179 (the 180-364 rows are left out)."""
    out = rows(df, df["bin"] != al.REFERENCE_BIN)
    out.loc[out["bin"] == "90-179", "bin"] = al.REFERENCE_BIN
    return out, [b for b in bins if b != (90, 179)]


def e5(con: duckdb.DuckDBPyConnection, holdout_df: pd.DataFrame) -> dict:
    """Topic videos against the same channel's non-topic videos in the same month (exploratory)."""
    chans = holdout_df["channel_id"].unique().tolist()
    pool = con.execute(
        "SELECT channel_id, published_at, log_mult FROM channel_videos WHERE holdout").df()
    pool = pool[pool["channel_id"].isin(chans)]
    topic = con.execute(
        "SELECT channel_id, published_at, log_mult FROM analysis_rows WHERE holdout").df()
    pool["is_topic"], topic["is_topic"] = 0.0, 1.0
    both = pd.concat([pool, topic], ignore_index=True)
    both["topic_id"] = both["channel_id"] + "|" + both["published_at"].dt.strftime("%Y-%m")
    def est(d: pd.DataFrame) -> float:
        return al.fit_bins(d, {"topic": d["is_topic"].to_numpy()}, channel_fe=False)["topic"]
    point = est(both)
    rng = np.random.default_rng(al.SEED_BOOT)
    draws = []
    for _ in range(al.BOOT_N):
        r = al.resample_clusters(both, "channel_id", rng)
        r["topic_id"] = r["channel_id"] + "|" + r["published_at"].dt.strftime("%Y-%m")
        draws.append(est(r))
    lo, hi = al._ci(np.array(draws, dtype=float))
    return {"beta": point, "percent": math.expm1(point), "ci_channels": [lo, hi]}


def holdout_read_before() -> str:
    """The holdout mark, local or on the public repository's main branch (after a fetch), or ""."""
    if HOLDOUT_MARK.exists():
        return HOLDOUT_MARK.read_text().strip()
    rel = HOLDOUT_MARK_REL
    import subprocess
    if fz.PUBLIC_REPO.exists():
        f = subprocess.run(["git", "-C", str(fz.PUBLIC_REPO), "fetch", "-q", "origin"], capture_output=True)
        if f.returncode != 0:
            raise SystemExit("git fetch of the public repository failed, so a holdout read there cannot be ruled "
                             "out. Fix the network or the remote and run again.")
        r = subprocess.run(["git", "-C", str(fz.PUBLIC_REPO), "show", f"origin/main:{rel}"],
                           capture_output=True, text=True)
        if r.returncode == 0:
            return r.stdout.strip()
    return ""


def stage_holdout(con: duckdb.DuckDBPyConnection, gate: str) -> dict:
    before = holdout_read_before()
    if before:
        raise SystemExit(f"The holdout was already read ({before}). It is read once.")
    # Check every input before the mark, so a missing input cannot use up the one read.
    try:
        power_gate = json.loads((AGG / "power.json").read_text()).get("onset_gate")
    except (OSError, ValueError):
        power_gate = None
    if power_gate != gate:
        raise SystemExit("Run the power stage (same onset gate result) before the holdout read.")
    computed, gate_stats = fz.gate_result(fz.gate_rows())
    if computed != gate:
        raise SystemExit(f"The gate table gives {computed}, the run was given {gate}.")
    kinds = fz.read_kinds()
    need = {r[0] for r in con.execute("SELECT DISTINCT topic_id FROM analysis_rows").fetchall()}
    missing = sorted(need - set(kinds))
    if missing:
        raise SystemExit(f"topic-kinds.tsv has no kind for {len(missing)} topics, e.g. {missing[:3]}")
    for t in ("analysis_rows", "analysis_rows_all", "analysis_pairs", "analysis_rows_365", "analysis_rows_s5",
              "channel_videos"):
        con.execute(f"SELECT 1 FROM {t} LIMIT 1")
    HOLDOUT_MARK.parent.mkdir(exist_ok=True)
    HOLDOUT_MARK.write_text(f"holdout read at {dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')}, "
                            f"onset gate {gate}\n")
    df, bins = load(con, "analysis_rows", holdout=True, gate=gate)
    out: dict = {"onset_gate": gate, "rows": len(df), "channels": int(df["channel_id"].nunique()),
                 "topics": int(df["topic_id"].nunique())}

    # Primary (H1, H2) and the exploration refit next to it.
    head = al.analyse(df, bins=bins)
    out["headline"] = as_dict(head)
    out["headline_wording"] = wording(head)
    expl, _ = load(con, "analysis_rows", holdout=False, gate=gate)
    out["exploration"] = as_dict(al.analyse(expl, bins=bins))
    out["median_multiple_by_bin"] = df.groupby("bin")["multiple"].median().to_dict()
    counts = cast(pd.DataFrame, df.groupby("bin").agg(videos=("video_id", "size"), channels=("channel_id", "nunique"),
                                                       topics=("topic_id", "nunique")))
    out["counts_by_bin"] = counts.to_dict(orient="index")
    # Descriptive: channels with topic videos in one bin only. With two-way fixed effects they still help
    # fix the topic effects, but they add no within-channel contrast between bins.
    out["channels_in_one_bin_only"] = int((df.groupby("channel_id")["bin"].nunique() == 1).sum())

    # H2 and the testable H3 outlier bands form one Benjamini-Hochberg family.
    first = head.order[0]
    h2 = {"bin": first, "beta": head.beta[first], "class": head.classes[first], "p": head.p[first]}
    bands = al.band_risk_ratios(df, bins=bins)
    testable = [r for r in bands if r["testable"]]
    family = [h2] + testable
    for r, ok in zip(family, al.benjamini_hochberg([r["p"] for r in family])):
        r["bh_pass"] = ok
    out["h2"] = h2
    out["h3_bands"] = bands
    out["headline_wording"] = wording(head, bh_pass=bool(h2["bh_pass"]))

    # Three-Analysis Rule.
    w = df.copy()
    w["log_mult_w"] = al.winsorize(cast(pd.Series, w["log_mult"]))
    out["winsorized"] = as_dict(al.analyse(w, bins=bins, y="log_mult_w"))
    out["median_regression"] = al.median_curve(df, bins=bins)

    # Confirmatory forks with veto. They are never skipped; a fork that cannot be fit has no estimates.
    one_sided = df.dropna(subset=["multiple_one_sided"]).reset_index(drop=True)
    one_sided["log_mult"] = np.log(one_sided["multiple_one_sided"])
    pairs, _ = load(con, "analysis_pairs", holdout=True, gate=gate)
    pairs = pairs[pairs["first_video"]].reset_index(drop=True)  # first video of the channel on each topic
    # Every video, first or not. A channel's later videos on a topic it already covered are in here.
    every, _ = load(con, "analysis_rows_all", holdout=True, gate=gate)
    d365, _ = load(con, "analysis_rows_365", holdout=True, gate=gate)
    s5, _ = load(con, "analysis_rows_s5", holdout=True, gate=gate)
    # The 10 channels with the most holdout topic videos; ties by channel id.
    counts = df["channel_id"].value_counts()
    top10 = sorted(counts.index, key=lambda c: (-int(counts[c]), str(c)))[:10]
    forks = {
        "onset-defining videos removed": (df[~df["onset_defining"]].reset_index(drop=True), {}),
        "equal weight per topic": (equal_topic_weight(df), {"weight": "w"}),
        "every video-topic pair": (pairs, {}),
        "launches 2022 to 2025": (df[df["onset_year"] <= 2025].reset_index(drop=True), {}),
        "topics with a reference-bin video": (ref_topics_only(df), {}),
        "every video at least 365 days old": (d365, {}),
        "vendor channel videos removed": (df[~df["vendor_channel"]].reset_index(drop=True), {}),
        "spread rule 5 channels in 30 days": (s5, {}),
        "product and software releases only": (
            rows(df, [kinds[str(t)] == "release" for t in df["topic_id"]]), {}),
        # Needs a channel's 2+ videos on one topic, so it runs on every video (see the pre-registration).
        "same channel and same topic": (every, {"cell_fe": True}),
        # Uploads after a hit video may gain from it, which raises a two-sided baseline. Rows are
        # those with a two-sided baseline and at least 10 earlier pool uploads.
        "baseline from earlier uploads only": (one_sided, {}),
        "without the 10 channels with the most topic videos": (
            df[~df["channel_id"].isin(top10)].reset_index(drop=True), {}),
    }
    out["confirmatory_forks"] = {}
    holds_all = True
    for name, (fdf, kw) in forks.items():
        fr = al.analyse(fdf, bins=bins, **kw)
        ok = al.fork_holds(head, fr)
        holds_all &= ok
        out["confirmatory_forks"][name] = {"rows": len(fdf), "holds": ok, **as_dict(fr)}
    out["headline_stands"] = holds_all
    if not holds_all:
        out["headline_wording"] += " A pre-registered check disagrees with this result, so it is uncertain."
    out["onset_gate_stats"] = gate_stats
    if gate == "pass":
        out["headline_wording"] += (
            " A launch here is the day a new topic first spread on YouTube. For checked topics with a "
            f"public launch, that day was a median of {gate_stats['median_abs_error_days']:g} days from the "
            f"launch. {100 * gate_stats['no_launch_share']:.0f}% of the checked topics had no single public launch.")

    # Exploratory forks (no veto).
    r90, b90 = reference_90(df, list(bins))
    expl_forks = {
        "2+ merged phrases": (df[df["n_phrases"] >= 2], bins, {}),
        "single phrase": (df[df["n_phrases"] == 1], bins, {}),
        "reference bin 90-179": (r90, b90, {}),
        "topics with 20+ channels in 30 days": (df[df["ch_30d"] >= 20], bins, {}),
        "security topics only": (rows(df, [kinds[str(t)] == "security" for t in df["topic_id"]]), bins, {}),
        "topic fixed effects only": (df, bins, {"channel_fe": False}),
        "every video, not only the channel's first on the topic": (every, bins, {}),
        "8 descriptive bins": (df.assign(bin=df["bin_desc"]), al.DESC_BINS, {}),
        # The ad label is built from view and like counts, so it is never a confirmatory filter.
        "corpus ad label AD removed": (df[df["traffic_type"] != "AD"], bins, {}),
    }
    out["exploratory_forks"] = {}
    for name, (fdf, fb, kw) in expl_forks.items():
        fdf = fdf.reset_index(drop=True)
        if len(fdf) < MIN_GROUP_ROWS or fdf["bin"].eq(al.REFERENCE_BIN).sum() == 0:
            out["exploratory_forks"][name] = {"rows": len(fdf), "skipped": "too few rows or no reference rows"}
            continue
        out["exploratory_forks"][name] = {"rows": len(fdf), **as_dict(al.analyse(fdf, bins=fb, **kw))}
    no_fe = {str(k): float(v) for k, v in df.groupby("bin")["log_mult"].mean().items()}
    ref_mean = no_fe.get(al.REFERENCE_BIN, float("nan"))
    out["exploratory_forks"]["simple contrast, no fixed effects"] = {
        b: no_fe.get(b, float("nan")) - ref_mean for b in al.sequence(bins)}
    # Drop shares: one row per holdout topic video (its assigned topic, first video of the channel on
    # it), complete bins only. After a failed gate, the merged bins and their complete-bin rule.
    bin_col = "bin_merged" if gate == "fail" else "bin"
    out["baseline_drop_share"] = con.execute(
        f"""WITH v AS (
              SELECT p.video_id, p.channel_id, p.{bin_col} AS bin, s.video_id IS NOT NULL AS has_reading, o.base
              FROM pairs_binned p JOIN assigned a USING (video_id, topic_id)
              JOIN holdout_flag h ON h.channel_id = p.channel_id
              LEFT JOIN seq s ON s.video_id = p.video_id
              LEFT JOIN outcome o ON o.video_id = p.video_id
              WHERE h.holdout AND p.first_video AND p.onset + CAST(split_part(p.{bin_col}, '-', 2) AS INT) <= DATE '{al.LAST_PUBLISH}')
           SELECT v.bin, ci.channel_format, count(*) AS videos,
                  avg(CASE WHEN NOT v.has_reading THEN 1.0 ELSE 0.0 END) AS no_usable_reading,
                  avg(CASE WHEN v.has_reading AND v.base IS NULL THEN 1.0 ELSE 0.0 END) AS no_baseline
           FROM v LEFT JOIN channel_info ci ON ci.channel_id = v.channel_id
           GROUP BY 1, 2 ORDER BY 1, 2""").df().to_dict("records")

    # Exploratory analyses E1 to E5.
    sizes = con.execute("SELECT channel_id, median(views) AS m FROM channel_videos GROUP BY 1").df()
    df = df.merge(sizes, on="channel_id", how="left")
    # Quartiles over channels (one value per channel), then mapped to that channel's videos.
    chan = cast(pd.DataFrame, df.drop_duplicates("channel_id")[["channel_id", "m"]]).copy()
    chan["size_q"] = pd.qcut(chan["m"], 4, labels=["Q1", "Q2", "Q3", "Q4"], duplicates="drop")
    df = df.merge(chan[["channel_id", "size_q"]], on="channel_id", how="left")
    # Terciles over topics (one value per topic: channels in the first 30 days), ties by topic id.
    tops = cast(pd.DataFrame, df.drop_duplicates("topic_id")[["topic_id", "ch_30d"]]).sort_values(
        ["ch_30d", "topic_id"]).reset_index(drop=True)
    tops["topic_t"] = pd.qcut(tops.index, 3, labels=["small", "mid", "large"])
    df = df.merge(tops[["topic_id", "topic_t"]], on="topic_id", how="left")
    groups = {"E1 channel type": "channel_format", "E2 channel size": "size_q", "E3 topic size": "topic_t",
              "E4 onset year": "onset_year", "E4 version-number topics": "versioned"}
    out["exploratory"] = {}
    for name, col in groups.items():
        out["exploratory"][name] = {}
        for g, gdf in df.groupby(col, observed=True):
            gdf = gdf.reset_index(drop=True)
            if len(gdf) < MIN_GROUP_ROWS or gdf["bin"].eq(al.REFERENCE_BIN).sum() == 0:
                out["exploratory"][name][str(g)] = {"rows": len(gdf), "skipped": "too few rows or no reference rows"}
                continue
            out["exploratory"][name][str(g)] = {"rows": len(gdf), **as_dict(al.analyse(gdf, bins=bins))}
    out["exploratory"]["E5 topic vs non-topic, same channel and month"] = e5(con, df)
    gate_kinds = fz.read_gate_kinds()
    shared = [t for t in gate_kinds if t in kinds]
    out["gate_kind_agreement"] = {"topics": len(shared),
                                  "agree": sum(gate_kinds[t] == kinds[t] for t in shared)}
    out["fits_not_converged"] = al.NOT_CONVERGED[0]
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["power", "holdout"])
    args = ap.parse_args()
    fz.require_locked_files()
    gate = fz.read_gate()
    con = duckdb.connect(str(STORE), read_only=True)
    result = stage_power(con, gate) if args.stage == "power" else stage_holdout(con, gate)
    AGG.mkdir(exist_ok=True)
    path = AGG / f"{args.stage}.json"
    path.write_text(json.dumps(result, indent=2, default=str))
    print(f"wrote {path}")
    for key in ("headline_wording",):
        if key in result:
            print(f"{key}: {result[key]}")


if __name__ == "__main__":
    main()
