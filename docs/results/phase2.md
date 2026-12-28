# Phase 2 results: do the measuring tools work?

Made by `make phase2` on 2026-12-27, code version `f3ce90c-edited`. Every row repeats a whole experiment many times on data with a known answer. No targeting model is scored here.

Good looks like this: the average estimate matches the truth, the stated error matches the real one, and about 95% of intervals contain the truth.

All values are per 1,000 customers. For spend, that is dollars per 1,000 customers.

| Check | Truth | Average estimate | Real error | Stated error | Intervals with the truth | Repeats |
|---|---|---|---|---|---|---|
| match vs nothing, visit | 100.00 | 99.89 | 4.96 | 4.89 | 94.2% | 2,000 |
| match vs nothing, conversion | 6.00 | 6.01 | 1.32 | 1.31 | 95.0% | 2,000 |
| match vs nothing, spend | 689.67 | 688.33 | 209.59 | 210.74 | 95.3% | 2,000 |
| match vs men's to all, visit | 27.00 | 26.96 | 3.42 | 3.36 | 94.0% | 2,000 |
| match vs men's to all, conversion | 1.62 | 1.62 | 0.91 | 0.90 | 94.2% | 2,000 |
| match vs men's to all, spend | 186.21 | 189.31 | 144.20 | 142.97 | 95.5% | 2,000 |
| value of match, visit | 204.00 | 203.92 | 4.01 | 3.90 | 94.4% | 2,000 |
| value of match, conversion | 12.24 | 12.25 | 1.09 | 1.06 | 94.5% | 2,000 |
| value of match, spend | 1406.92 | 1404.60 | 172.75 | 170.87 | 94.5% | 2,000 |
| two random picks of 30% | 0.00 | -0.19 | 3.14 | 3.08 | 94.8% | 2,000 |
| match vs nothing, shuffled labels | 0.00 | 0.13 | 4.93 | 4.83 | 94.5% | 2,000 |
| treat all, no weights | 19.00 | 55.26 | 4.62 | 4.52 | 0.0% | 2,000 |
| treat all, with weights | 19.00 | 19.10 | 6.24 | 6.13 | 94.7% | 2,000 |
| Qini, best | 16.67 | 16.79 | 2.81 | from resampling | 95.2% | 1,000 |
| Qini, random | 0.00 | -0.04 | 2.94 | from resampling | 94.2% | 1,000 |
| Qini, shuffled labels | 0.00 | 0.05 | 2.89 | from resampling | 94.4% | 1,000 |
| real data, shuffled labels, visit | 0.00 | -0.18 | 4.84 | 4.82 | 95.0% | 2,000 |
| real data, shuffled labels, conversion | 0.00 | 0.00 | 1.26 | 1.31 | 95.8% | 2,000 |
| real data, shuffled labels, spend | 0.00 | -1.78 | 209.72 | 215.09 | 95.5% | 2,000 |

"treat all, no weights" is meant to fail. It shows what goes wrong when the chance of treatment differs between customers and is ignored.
