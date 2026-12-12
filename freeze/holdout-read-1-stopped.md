holdout read at 2026-12-12T01:25:05+00:00, onset gate fail

This first holdout read stopped before it wrote any result. The Python process crashed at
2026-12-12T02:12:40+00:00 with a segmentation fault (a null-pointer write inside the pandas
internals library, pandas 3.0.3). The holdout stage writes aggregates/holdout.json only at the end,
so no holdout estimate was written or seen.

The pre-registration allows this case: "If it stops after the mark, the same code runs once more on
the same data, and the report logs the error and the rerun in Transparent Changes." This file keeps
the record of the first read. The rerun uses the same locked code and writes freeze/holdout-read.md.
