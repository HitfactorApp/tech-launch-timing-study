"""Study 007 analysis library. Implements preregistration.md; where they differ, the pre-registration governs.

Every function takes plain data (a DataFrame or a DuckDB connection with named tables), so
selftest_analysis.py can check each one on synthetic data with a known answer.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

# Locked constants (preregistration.md, "Locked constants").
READING_FIRST = "2026-11-11"
MIN_AGE_DAYS = 180
LAST_PUBLISH = "2026-05-15"
ONSET_FIRST = "2022-01-01"
ONSET_LAST = "2026-05-08"
CONF_BINS: list[tuple[int, int]] = [(0, 6), (7, 29), (30, 89), (90, 179), (180, 364)]
DESC_BINS: list[tuple[int, int]] = [(0, 2), (3, 6), (7, 13), (14, 29), (30, 59), (60, 89), (90, 179), (180, 364)]
MERGED_BINS: list[tuple[int, int]] = [(0, 29), (30, 89), (90, 179), (180, 364)]  # if the onset gate fails
REFERENCE_BIN = "180-364"
BASELINE_SIDE_N = 15
MIN_SIDE_N = 5
PRIOR_N = 30  # exploratory one-sided baseline: up to 30 pool uploads before, at least 10
VIEW_FLOOR = 1
UP = math.log(1.2)  # +20%, the practical threshold
DOWN = -UP  # -16.7%, the same size in log terms
MULTIPLE_BANDS = [2, 3, 5, 10, 20]
MIN_BAND_HITS = 30
BOOT_N = 2000
MAX_NAN_SHARE = 0.05  # a bin with no estimate in more than 5% of resamples is "unclear"
SEED_BOOT, SEED_BANDS = 7, 11
HOLDOUT_SALT = ":study-007"
HOLDOUT_CUT = 77  # 77/256 = 30.1%


def labels(bins: list[tuple[int, int]]) -> list[str]:
    return [f"{a}-{b}" for a, b in bins]


def sequence(bins: list[tuple[int, int]] = CONF_BINS) -> list[str]:
    """The non-reference bins in the order of the fixed-sequence test."""
    return [b for b in labels(bins) if b != REFERENCE_BIN]


def bin_label(days: int, bins: list[tuple[int, int]] = CONF_BINS) -> str | None:
    for a, b in bins:
        if a <= days <= b:
            return f"{a}-{b}"
    return None


def bin_end(label: str) -> int:
    return int(label.split("-")[1])


def is_holdout(channel_id: str) -> bool:
    """Locked rule: first byte of sha256(channel_id + ':study-007') below 77. channel_id is
    'channel_' followed by the YouTube channel id."""
    return hashlib.sha256((channel_id + HOLDOUT_SALT).encode()).digest()[0] < HOLDOUT_CUT


# Baseline (SQL). Input table `seq(channel_id, video_id, published_at, views, in_pool)` holds the topic
# videos and the pool uploads of each channel. Output `<out>(video_id, base, k, n_before, n_after,
# base_prior, n_prior)`: base = median views of the k nearest pool uploads before and the k nearest after,
# in (published_at, video_id) order, k = min(15, pool before, pool after), NULL if k < 5. base_prior =
# median of up to 30 pool uploads before, NULL if fewer than 10 (exploratory one-sided baseline).
# A pool video is never its own neighbor.
def build_baseline(con, seq: str = "seq", out: str = "baseline") -> None:
    n = BASELINE_SIDE_N
    con.execute(
        f"""
        CREATE OR REPLACE TEMP TABLE _pos AS
        SELECT channel_id, video_id, in_pool,
          coalesce(sum(in_pool::INT) OVER (PARTITION BY channel_id ORDER BY published_at, video_id
                   ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING), 0) AS c
        FROM {seq};
        CREATE OR REPLACE TEMP TABLE _pool AS
        SELECT p.channel_id, p.c + 1 AS r, s.views
        FROM _pos p JOIN {seq} s USING (video_id) WHERE p.in_pool;
        CREATE OR REPLACE TEMP TABLE _cand AS
        SELECT q.video_id, q.pos, pl.r, pl.views
        FROM (SELECT *, CASE WHEN in_pool THEN c + 1 ELSE c + 0.5 END AS pos FROM _pos) q
        JOIN _pool pl ON pl.channel_id = q.channel_id
         AND pl.r BETWEEN q.pos - {PRIOR_N} AND q.pos + {n} AND pl.r <> q.pos;
        CREATE OR REPLACE TABLE {out} AS
        WITH cnt AS (
          SELECT video_id, any_value(pos) AS pos,
            count(*) FILTER (WHERE r < pos AND r >= pos - {n}) AS n_before,
            count(*) FILTER (WHERE r > pos) AS n_after,
            count(*) FILTER (WHERE r < pos) AS n_prior
          FROM _cand GROUP BY 1
        ),
        k AS (SELECT *, least(n_before, n_after) AS k FROM cnt)
        SELECT k.video_id,
          CASE WHEN k.k >= {MIN_SIDE_N} THEN median(c.views) FILTER (WHERE c.r >= k.pos - k.k AND c.r <= k.pos + k.k) END AS base,
          k.k, k.n_before, k.n_after,
          CASE WHEN k.n_prior >= {2 * MIN_SIDE_N} THEN median(c.views) FILTER (WHERE c.r < k.pos) END AS base_prior,
          k.n_prior
        FROM k JOIN _cand c USING (video_id)
        GROUP BY k.video_id, k.pos, k.k, k.n_before, k.n_after, k.n_prior;
        """
    )


# Fits whose alternating projections did not reach `tol` within `iters` passes. The runner reports it.
NOT_CONVERGED = [0]


# Least squares with fixed effects by (weighted) demeaning; alternating projections for two ways.
def _demean(values: np.ndarray, codes: list[np.ndarray], w: np.ndarray, iters: int = 1000, tol: float = 1e-9) -> np.ndarray:
    out = values.astype(float).copy()
    if out.ndim == 1:
        out = out[:, None]
    for _ in range(iters):
        prev = out.copy()
        for c in codes:
            k = int(c.max()) + 1
            wsum = np.bincount(c, weights=w, minlength=k)
            for j in range(out.shape[1]):
                m = np.bincount(c, weights=w * out[:, j], minlength=k) / np.maximum(wsum, 1e-300)
                out[:, j] -= m[c]
        if len(codes) == 1 or np.max(np.abs(out - prev)) < tol:
            break
    else:
        NOT_CONVERGED[0] += 1
    return out


def _fit(X: np.ndarray, yv: np.ndarray, codes: list[np.ndarray], w: np.ndarray) -> np.ndarray:
    """Weighted least squares of yv on X after demeaning by the fixed-effect codes. Rows with weight 0
    are left out. NaN for a coefficient that the data do not identify: a column with no variation left
    after the fixed effects, or a column in a linear combination of the others (for example, the bin
    dummies of a resample with no reference rows). A coefficient is identified when its unit vector is
    orthogonal to the null space of the demeaned design: eigenvectors of its Gram matrix with eigenvalue
    at most 1e-12 times the largest (singular values at most 1e-6 times the largest)."""
    pos = w > 0
    X, yv, w = X[pos], yv[pos], w[pos]
    codes = [np.unique(c[pos], return_inverse=True)[1] for c in codes]
    beta = np.full(X.shape[1], np.nan)
    if not len(w):
        return beta
    Xd = _demean(X, codes, w)
    yd = _demean(yv, codes, w)[:, 0]
    sw = np.sqrt(w)
    keep = (sw[:, None] * Xd).std(axis=0) > 1e-9
    if keep.any():
        A = sw[:, None] * Xd[:, keep]
        sol, *_ = np.linalg.lstsq(A, sw * yd, rcond=None)
        ev, vec = np.linalg.eigh(A.T @ A)
        null = vec[:, ev <= 1e-12 * max(float(ev.max()), 1e-300)]
        ident = np.abs(null).max(axis=1) < 1e-6 if null.shape[1] else np.ones(A.shape[1], dtype=bool)
        sol[~ident] = np.nan
        beta[keep] = sol
    return beta


def _design(df: pd.DataFrame, dummies: dict[str, np.ndarray], channel_fe: bool, y: str, weight: str | None,
            cell_fe: bool = False):
    """Fixed effects: topic and channel (default), topic only (channel_fe False), or one effect per
    channel-topic pair (cell_fe True, the same-channel same-topic fork)."""
    names = list(dummies)
    X = np.column_stack([dummies[k] for k in names]).astype(float)
    w = df[weight].to_numpy(dtype=float) if weight else np.ones(len(df))
    if cell_fe:
        codes = [pd.factorize(df["channel_id"].astype(str) + "|" + df["topic_id"].astype(str))[0]]
    else:
        codes = [pd.factorize(df["topic_id"])[0]]
        if channel_fe:
            codes.append(pd.factorize(df["channel_id"])[0])
    return names, X, df[y].to_numpy(dtype=float), codes, w


def fit_bins(df: pd.DataFrame, dummies: dict[str, np.ndarray], channel_fe: bool = True,
             y: str = "log_mult", weight: str | None = None) -> dict[str, float]:
    """Weighted least squares of y on the given dummies with topic fixed effects (and channel fixed effects).
    Returns {name: beta}; NaN for a dummy with no variation left after the fixed effects."""
    names, X, yv, codes, w = _design(df, dummies, channel_fe, y, weight)
    return dict(zip(names, _fit(X, yv, codes, w)))


def two_way_weights(ch: np.ndarray, tp: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """One two-way (pigeonhole) cluster resample: draw channels with replacement, then topics with
    replacement, from the same generator. A row's weight is (times its channel was drawn) x (times its
    topic was drawn). ch and tp are 0-based codes."""
    n_ch, n_tp = int(ch.max()) + 1, int(tp.max()) + 1
    mc = np.bincount(rng.integers(0, n_ch, n_ch), minlength=n_ch)
    mt = np.bincount(rng.integers(0, n_tp, n_tp), minlength=n_tp)
    return (mc[ch] * mt[tp]).astype(float)


def bin_dummies(df: pd.DataFrame, order: list[str], ref: str = REFERENCE_BIN) -> dict[str, np.ndarray]:
    b = df["bin"].to_numpy()
    return {lab: (b == lab).astype(float) for lab in order if lab != ref}


def resample_clusters(df: pd.DataFrame, cluster: str, rng: np.random.Generator) -> pd.DataFrame:
    """Resample whole clusters with replacement. Each copy of a cluster gets its own id, so a copied
    channel or topic gets its own fixed effect."""
    groups = df.groupby(cluster).indices
    keys = list(groups)
    pick = rng.integers(0, len(keys), len(keys))
    parts = []
    for j, i in enumerate(pick):
        part = df.iloc[groups[keys[i]]].copy()
        part[cluster] = f"{keys[i]}#{j}"
        parts.append(part)
    return pd.concat(parts, ignore_index=True)


def bootstrap_p(draws: np.ndarray, null: float = 0.0) -> float:
    d = draws[~np.isnan(draws)]
    if len(d) == 0:
        return float("nan")
    return float(min(1.0, 2 * min((d <= null).mean(), (d >= null).mean())))


def _ci(a: np.ndarray) -> tuple[float, float]:
    a = a[~np.isnan(a)]
    if not len(a):
        return (float("nan"), float("nan"))
    lo, hi = np.percentile(a, [2.5, 97.5])
    return (float(lo), float(hi))


def classify(ci: tuple[float, float], nan_share: float = 0.0) -> str:
    """One bin against the reference, from its two-way bootstrap interval (log scale). First match wins:
    unclear if the interval is missing or more than MAX_NAN_SHARE of the resamples had no estimate;
    better: lower bound above 0; worse: upper bound below 0; no better: the interval inside
    (-16.7%, +20%); unclear: anything else."""
    lo, hi = ci
    if nan_share > MAX_NAN_SHARE or math.isnan(lo) or math.isnan(hi):
        return "unclear"
    if lo > 0:
        return "better"
    if hi < 0:
        return "worse"
    if lo > DOWN and hi < UP:
        return "no better"
    return "unclear"


@dataclass
class Result:
    order: list[str]
    beta: dict[str, float]
    ci: dict[str, tuple[float, float]]  # two-way (channel and topic) bootstrap, 2.5th to 97.5th percentile
    p: dict[str, float]  # two-sided bootstrap p-value against 0, from the same resamples
    nan_share: dict[str, float]  # share of resamples with no estimate for the bin
    classes: dict[str, str]
    n_better: int  # E: bins classed "better" in the fixed sequence before the first other class
    verdict: str
    closing: str  # the class of the first bin after the window, or "" if every bin is better
    n: dict[str, int] = field(default_factory=dict)


def analyse(df: pd.DataFrame, n_boot: int = BOOT_N, bins: list[tuple[int, int]] = CONF_BINS,
            channel_fe: bool = True, weight: str | None = None, y: str = "log_mult",
            cell_fe: bool = False) -> Result:
    """Primary analysis (preregistration.md): bin estimates with topic and channel fixed effects, a two-way
    (channel and topic) cluster bootstrap interval per bin, classes, the fixed-sequence window and the verdict."""
    order = sequence(bins)
    names, X, yv, codes, w = _design(df, bin_dummies(df, order), channel_fe, y, weight, cell_fe)
    beta = dict(zip(names, _fit(X, yv, codes, w)))
    ch = pd.factorize(df["channel_id"])[0]
    tp = pd.factorize(df["topic_id"])[0]
    rng = np.random.default_rng(SEED_BOOT)
    arr = np.array([_fit(X, yv, codes, w * two_way_weights(ch, tp, rng)) for _ in range(n_boot)], dtype=float)
    arr = arr.reshape(n_boot, len(order))
    draws = {b: arr[:, i] for i, b in enumerate(order)}
    ci = {b: _ci(draws[b]) for b in order}
    nan_share = {b: float(np.isnan(draws[b]).mean()) if n_boot else 1.0 for b in order}
    classes = {b: classify(ci[b], nan_share[b]) for b in order}
    e = 0
    for b in order:
        if classes[b] != "better":
            break
        e += 1
    closing = classes[order[e]] if e < len(order) else ""
    counts = {str(k): int(v) for k, v in df["bin"].value_counts().items()}
    res = Result(order, beta, ci, {b: bootstrap_p(draws[b]) for b in order}, nan_share,
                 classes, e, "", closing, {b: counts.get(b, 0) for b in labels(bins)})
    res.verdict = verdict(res)
    return res


def verdict(res: Result) -> str:
    """Fixed wordings, first match wins (preregistration.md, "Verdicts")."""
    first = res.order[0]
    if res.n_better >= 1:
        return "window found" if res.beta[first] >= UP else "small advantage"
    return {"no better": "no meaningful advantage", "worse": "early videos did worse"}.get(
        res.classes[first], "inconclusive")


CONTRARY = {"better": ("no better", "worse"), "no better": ("better",), "worse": ("better",)}


def fork_holds(head: Result, fork: Result) -> bool:
    """A confirmatory fork vetoes the headline if any of these is true:
    (a) its verdict is not "inconclusive" and differs from the headline verdict, where "window found"
        and "small advantage" count as one verdict (rule (c) checks the size of the advantage);
    (b) on a bin from the first through the headline's closing bin, one of the two is "better" and the
        other is "no better" or "worse";
    (c) the headline has a window and the fork's first-bin estimate is missing or below half of the
        headline's first-bin estimate (log scale).
    A fork that only lost precision ("unclear", "inconclusive") does not veto by (a) or (b)."""
    first = head.order[0]
    def group(v: str) -> str:
        return "advantage" if v in ("window found", "small advantage") else v
    if fork.verdict != "inconclusive" and group(fork.verdict) != group(head.verdict):
        return False
    last = min(head.n_better, len(head.order) - 1)
    for b in head.order[: last + 1]:
        if fork.classes.get(b, "unclear") in CONTRARY.get(head.classes.get(b, "unclear"), ()):
            return False
    if head.n_better >= 1:
        fb = fork.beta.get(first, float("nan"))
        if math.isnan(fb) or fb < head.beta[first] / 2:
            return False
    return True


def projected_halfwidth(expl: Result, n_ch_expl: int, n_ch_hold: int) -> float:
    """Power go/no-go: the first-bin interval half-width on the exploration channels, scaled by
    sqrt(exploration channels / holdout channels) to project the holdout half-width. Both splits share
    the topics, so the topic part of the width grows less than this; the projection is conservative."""
    return projected_halfwidths(expl, n_ch_expl, n_ch_hold)[expl.order[0]]


def projected_halfwidths(expl: Result, n_ch_expl: int, n_ch_hold: int) -> dict[str, float]:
    """The same projection for every bin of the sequence (NaN if the bin has no interval)."""
    scale = math.sqrt(n_ch_expl / max(n_ch_hold, 1))
    return {b: float((expl.ci[b][1] - expl.ci[b][0]) / 2 * scale) if b in expl.ci else float("nan")
            for b in expl.order}


def mh_risk_ratio(hit: np.ndarray, in1: np.ndarray, in0: np.ndarray, topic: np.ndarray, w: np.ndarray) -> float:
    """Mantel-Haenszel risk ratio of bin 1 against bin 0, stratified by topic (0-based codes), with row
    weights. Only topics with rows in both bins add to it, so the topic mix of the two bins cannot
    produce a difference."""
    n_t = int(topic.max()) + 1
    a = np.bincount(topic, weights=w * hit * in1, minlength=n_t)
    n1 = np.bincount(topic, weights=w * in1, minlength=n_t)
    c = np.bincount(topic, weights=w * hit * in0, minlength=n_t)
    n0 = np.bincount(topic, weights=w * in0, minlength=n_t)
    ok = (n1 > 0) & (n0 > 0)
    tot = n1[ok] + n0[ok]
    den = float(np.sum(c[ok] * n1[ok] / tot))
    return float(np.sum(a[ok] * n0[ok] / tot)) / den if den > 0 else float("nan")


def band_risk_ratios(df: pd.DataFrame, bins: list[tuple[int, int]] = CONF_BINS, n_boot: int = BOOT_N) -> list[dict]:
    """For each band and bin: the raw shares at or above the band, the Mantel-Haenszel risk ratio against
    the reference bin stratified by topic, a channel cluster bootstrap interval and p-value. Testable only
    for the first bin with at least MIN_BAND_HITS hits in each bin among the topics with rows in both."""
    order = sequence(bins)
    ch = pd.factorize(df["channel_id"])[0]
    topic = pd.factorize(df["topic_id"])[0]
    n_ch = int(ch.max()) + 1
    rng = np.random.default_rng(SEED_BANDS)
    weights = [np.bincount(rng.integers(0, n_ch, n_ch), minlength=n_ch)[ch].astype(float) for _ in range(n_boot)]
    ones = np.ones(len(df))
    mult = df["multiple"].to_numpy()
    bcol = df["bin"].to_numpy()
    ref = (bcol == REFERENCE_BIN).astype(float)
    rows = []
    for band in MULTIPLE_BANDS:
        hit = (mult >= band).astype(float)
        for b in order:
            m = (bcol == b).astype(float)
            shared = np.isin(topic, np.intersect1d(topic[m > 0], topic[ref > 0]))
            h1, h0 = int(hit[(m > 0) & shared].sum()), int(hit[(ref > 0) & shared].sum())
            boot = np.array([mh_risk_ratio(hit, m, ref, topic, w) for w in weights], dtype=float)
            lo, hi = _ci(boot)
            rows.append({"band": band, "bin": b, "n": int(m.sum()), "hits": int(hit[m > 0].sum()),
                         "share": float(hit[m > 0].mean()) if m.any() else float("nan"),
                         "share_ref": float(hit[ref > 0].mean()) if ref.any() else float("nan"),
                         "hits_shared_topics": h1, "hits_ref_shared_topics": h0,
                         "rr": mh_risk_ratio(hit, m, ref, topic, ones), "rr_lo": lo, "rr_hi": hi,
                         "p": bootstrap_p(boot, 1.0),
                         "testable": bool(b == order[0] and h1 >= MIN_BAND_HITS and h0 >= MIN_BAND_HITS)})
    return rows


def benjamini_hochberg(pvals: list[float], alpha: float = 0.05) -> list[bool]:
    p = np.array(pvals, dtype=float)
    order = np.argsort(p)
    m = len(p)
    passed = np.zeros(m, dtype=bool)
    ok = p[order] <= alpha * (np.arange(1, m + 1) / m)
    if ok.any():
        passed[order[: np.max(np.where(ok)[0]) + 1]] = True
    return passed.tolist()


def winsorize(s: pd.Series, lo: float = 0.01, hi: float = 0.99) -> pd.Series:
    a, b = s.quantile([lo, hi])
    return s.clip(a, b)


def median_curve(df: pd.DataFrame, bins: list[tuple[int, int]] = CONF_BINS) -> dict[str, float]:
    """Median regression of log_mult on bin dummies plus topic dummies (Three-Analysis Rule, item 3)."""
    import statsmodels.api as sm

    order = sequence(bins)
    X = pd.DataFrame(bin_dummies(df, order))
    topics = pd.get_dummies(df["topic_id"].reset_index(drop=True), prefix="t", drop_first=True, dtype=float)
    X = sm.add_constant(pd.concat([X, topics], axis=1), has_constant="add")
    res = sm.QuantReg(df["log_mult"].reset_index(drop=True), X).fit(q=0.5, max_iter=5000)
    return {b: float(res.params[b]) for b in order}
