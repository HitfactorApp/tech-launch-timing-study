# Hitfactor Labs Study 007: Does it pay to be early on a new tech topic?

This repository holds the full replication package of Study 007. The study asks how views change
with the time between the day a new tech topic first spread on YouTube (for example a new model or
framework version) and the day a channel posts its first video on it.

**Result:** cover new releases. A video on a new topic beat the channel's usual video by about 17%.
Earlier probably helps, but late videos are too rare to measure how much: first-month videos did
about 16% better than videos made 6 to 12 months later, with a 95% range of -20% to +66%. Read
[report.md](./report.md). The web version is at
[hitfactorapp.com/labs/2026-early-tech-topics/](https://hitfactorapp.com/labs/2026-early-tech-topics/).

The tag `007-v1-preregistration` fixed the plan before any view count was related to topic timing.
Zenodo archives each tagged release. The record date of the pre-registration
([10.5281/zenodo.25109535](https://doi.org/10.5281/zenodo.25109535)) is the outside timestamp.

## Files

| File | What it is |
|---|---|
| `report.md` | The results, the checks and Transparent Changes |
| `methodology.md` | How the study was done, in short |
| `preregistration.md` | The full plan: data, rules, model, thresholds, verdict wordings and the sha256 of each locked file. It equals the tagged copy. |
| `design-spec.md` | The design notes behind the plan |
| `aggregates/power.json` | The power check, published before the holdout read |
| `aggregates/holdout.json` | Every planned result, as `run_analysis.py holdout` wrote it |
| `aggregates/curve.csv` | The chart table: each analysis, time group, estimate and 95% range |
| `dataset/` | Row-level de-identified data and the baseline neighbors. See [dataset/README.md](./dataset/README.md). |
| `freeze/` | The onset check, the view-read fingerprint, the record of the stopped first read, and the holdout-read mark |
| `topic-kinds.tsv` | The kind of each topic (release, security or other). An AI assistant working for the study author made the labels. No person checked each label. |
| `pilot_topics.py`, `freeze.py` | Topic detection and the data freeze. They need the Hitfactor database, so a reader cannot rerun them. |
| `analysis_lib.py`, `run_analysis.py` | The locked analysis code |
| `rerun/` | The two small files that ran the holdout rerun on one thread, and the twin-run check |
| `build_release.py` | Builds `dataset/` and `aggregates/curve.csv` from the frozen store |
| `selftest_analysis.py`, `dryrun_fake_views.py` | Tests of the analysis code on synthetic data and fake views |

## Check the locked files

Run `sha256sum analysis_lib.py pilot_topics.py run_analysis.py topic-kinds.tsv freeze/onset-gate.md`
and compare the output with the "Locked files" table in `preregistration.md`. For `freeze.py`, first
set its `PREREG_DOI` line to `PREREG_DOI = ""`.

## License

Text, data and code: CC BY 4.0. Topic phrases are short public product and version names.
