# Phase 1 results

Made by `make phase1` on 2026-12-27, code version `48c9e2c`. Full numbers are in `phase1.json`.

## Hillstrom email test

| Group | Customers | Visited | Bought | Spend per customer |
|---|---|---|---|---|
| Mens E-Mail | 21,307 | 18.28% | 1.25% | $1.42 |
| Womens E-Mail | 21,387 | 15.14% | 0.88% | $1.08 |
| No E-Mail | 21,306 | 10.62% | 0.57% | $0.65 |

### Average effects, with 95% intervals

| Comparison | Measure | Difference | 95% interval | Interval by resampling |
|---|---|---|---|---|
| Mens E-Mail vs No E-Mail | extra visits per 1,000 | 76.6 | 70.0 to 83.2 | 70.3 to 83.3 |
| Mens E-Mail vs No E-Mail | extra buyers per 1,000 | 6.8 | 5.0 to 8.6 | 5.0 to 8.6 |
| Mens E-Mail vs No E-Mail | extra spend per customer, $ | 0.77 | 0.49 to 1.05 | 0.50 to 1.07 |
| Womens E-Mail vs No E-Mail | extra visits per 1,000 | 45.2 | 38.9 to 51.6 | 39.3 to 51.4 |
| Womens E-Mail vs No E-Mail | extra buyers per 1,000 | 3.1 | 1.5 to 4.7 | 1.5 to 4.7 |
| Womens E-Mail vs No E-Mail | extra spend per customer, $ | 0.42 | 0.17 to 0.68 | 0.17 to 0.67 |
| Mens E-Mail vs Womens E-Mail | extra visits per 1,000 | 31.4 | 24.3 to 38.4 | 24.8 to 38.6 |
| Mens E-Mail vs Womens E-Mail | extra buyers per 1,000 | 3.7 | 1.7 to 5.6 | 1.7 to 5.7 |
| Mens E-Mail vs Womens E-Mail | extra spend per customer, $ | 0.35 | 0.03 to 0.66 | 0.04 to 0.67 |

### Balance before the email

Group sizes, p = 0.90. All features together, p = 0.89.

| Feature | Men's email | Women's email | No email | Largest gap (standard deviations) |
|---|---|---|---|---|
| recency | 5.774 | 5.768 | 5.750 | 0.007 |
| history | 242.836 | 242.537 | 240.883 | 0.008 |
| mens | 0.551 | 0.549 | 0.553 | 0.009 |
| womens | 0.551 | 0.550 | 0.548 | 0.008 |
| newbie | 0.502 | 0.503 | 0.502 | 0.003 |
| zip_code_Rural | 0.152 | 0.149 | 0.147 | 0.014 |
| zip_code_Surburban | 0.446 | 0.451 | 0.452 | 0.012 |
| zip_code_Urban | 0.402 | 0.400 | 0.401 | 0.004 |
| channel_Multichannel | 0.121 | 0.121 | 0.122 | 0.005 |
| channel_Phone | 0.434 | 0.442 | 0.438 | 0.017 |
| channel_Web | 0.445 | 0.437 | 0.440 | 0.016 |

### Smallest gap between two policies the held-back data can detect

80% chance of catching it with a 95% interval. Shown for two policies that send a different email to half of the customers.

| Held back | Customers | Visits per 1,000 | Buyers per 1,000 | Spend per customer |
|---|---|---|---|---|
| 20% | 12,800 | 16.0 | 4.4 | $0.71 |
| 30% | 19,200 | 13.1 | 3.6 | $0.58 |
| 40% | 25,600 | 11.3 | 3.1 | $0.50 |
| 50% | 32,000 | 10.1 | 2.8 | $0.45 |
| 60% | 38,400 | 9.2 | 2.5 | $0.41 |
| 70% | 44,800 | 8.5 | 2.4 | $0.38 |

With the chosen split, by how many customers get different treatment:

| Customers treated differently | Visits per 1,000 | Buyers per 1,000 | Spend per customer |
|---|---|---|---|
| 25% | 7.1 | 2.0 | $0.32 |
| 50% | 10.1 | 2.8 | $0.45 |
| 100% | 14.3 | 3.9 | $0.63 |

**Split:** 31,999 development, 32,001 held back. Seed 20261227, fingerprint `1cc35e224d1e4b4a`.

## Criteo ad test

Criteo changed the sampling on purpose, so these gaps are **not** the real effect of the ads.

| Group | Rows | Visited | Converted |
|---|---|---|---|
| treated | 11,882,655 | 4.85% | 0.309% |
| untreated | 2,096,937 | 3.82% | 0.194% |

### Balance

| Feature | Treated | Untreated | Gap (standard deviations) |
|---|---|---|---|
| f0 | 19.615 | 19.652 | 0.007 |
| f1 | 10.070 | 10.068 | 0.024 |
| f2 | 8.446 | 8.448 | 0.006 |
| f3 | 4.169 | 4.233 | 0.049 |
| f4 | 10.339 | 10.337 | 0.008 |
| f5 | 4.027 | 4.039 | 0.031 |
| f6 | -4.183 | -4.000 | 0.040 |
| f7 | 5.106 | 5.080 | 0.021 |
| f8 | 3.933 | 3.935 | 0.022 |
| f9 | 16.053 | 15.886 | 0.024 |
| f10 | 5.334 | 5.332 | 0.011 |
| f11 | -0.171 | -0.171 | 0.005 |

Guessing treatment from the features: AUC 0.5074 (LightGBM), 0.5093 (logistic). No link would give 0.5000, give or take 0.0007.

Share treated runs from 84.6% to 86.5% across ten bands of predicted chance of treatment.

| Measure | Treated minus untreated, per 1,000 | After comparing like with like |
|---|---|---|
| visit | 10.51 (10.03 to 10.99) | 8.92 (8.44 to 9.40) |
| conversion | 1.16 (1.05 to 1.28) | 1.06 (0.94 to 1.17) |

**Split:** 4,000,000 fixed test rows, 9,979,592 for training. Seed 20261228, fingerprint `3274babae1f70460`.

## File checks

| Check | Hillstrom | Criteo |
|---|---|---|
| rows | 64,000 | 13,979,592 |
| missing values | 0 | 0 |
| rows identical to an earlier row | 6,562 |  |
| customers at lowest history 29.99 | 7,947 |  |
| bought without visit | 0 |  |
| spend and purchase disagree | 0 |  |
| no past mens or womens purchase | 0 |  |
| history bands overlap | False |  |
| recency range | [1, 12] |  |
| largest spend | 499.0 |  |
| buyers | 578 |  |
| features |  | 12 |
| rows sharing all features with another row |  | 2,811,714 |
| converted without visit |  | 0 |
| untreated but exposed |  | 0 |
| share of 1000 row stretches with one group only |  | 0.9991415694971028 |
| share treated |  | 0.8500001287591226 |
