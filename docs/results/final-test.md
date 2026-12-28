# The final test: held-back customers

Made by `make final-test` on 2026-12-27, code version `d1eace6`, analysis plan `5b8b4a8`. 32,001 customers that no model or decision had seen. Times opened: 1.

## Main comparison: uplift model against the men's email for everyone

| Measure | Uplift model minus men's email to all | Use |
|---|---|---|
| Extra visits per 1,000 | **3.1 (-2.3 to 8.6)** | Decides the result: **cannot tell** |
| Extra buyers per 1,000 | 0.4 (-1.1 to 1.9) | Reported only |
| Extra spend per customer, $ | 0.16 (-0.04 to 0.36) | Reported only |

The two policies differ for 28% of customers.

## Second question 1: uplift model against the likely visitors model

98.3% intervals, because there are three tries.

| Emailed | Difference in visits per 1,000 | Result |
|---|---|---|
| 10% | 1.0 (-2.3 to 4.2) | cannot tell |
| 30% | 1.1 (-5.7 to 7.9) | cannot tell |
| 50% | -2.0 (-10.2 to 6.3) | cannot tell |

## Second question 2: does the pattern hold?

Extra visits per 1,000 from each email, compared with no email:

| Bought before | Customers | Men's email | Women's email |
|---|---|---|---|
| men's only | 14,391 | 74.7 (61.1 to 88.2) | 13.1 (1.0 to 25.3) |
| women's only | 14,405 | 75.6 (62.0 to 89.2) | 81.1 (67.4 to 94.7) |
| both | 3,205 | 146.3 (110.0 to 182.5) | 76.2 (41.2 to 111.2) |

Lift of the women's email, women's only buyers minus men's only buyers: **67.9 (49.7 to 86.2)**. The pattern holds.

## All policies against no email

Extra visits per 1,000, with 95% intervals.

| Policy | Email 10% | Email 30% | Email 50% | Email 100% |
|---|---|---|---|---|
| random pick, men's | 11.5 (8.5 to 14.4) | 28.8 (23.7 to 33.9) | 41.5 (34.8 to 48.1) | 82.9 (73.5 to 92.3) |
| simple rule | 10.7 (7.3 to 14.1) | 27.3 (21.7 to 33.0) | 43.9 (36.8 to 51.0) | 85.3 (75.9 to 94.8) |
| likely visitors, logistic | 13.1 (9.4 to 16.9) | 31.8 (25.8 to 37.8) | 47.2 (39.8 to 54.7) | 82.9 (73.5 to 92.3) |
| likely visitors, LightGBM | 13.8 (10.1 to 17.6) | 31.3 (25.3 to 37.3) | 50.1 (42.7 to 57.5) | 82.9 (73.5 to 92.3) |
| two-model, logistic | 14.8 (11.1 to 18.4) | 32.5 (26.9 to 38.2) | 48.4 (41.3 to 55.4) | 86.0 (76.6 to 95.5) |
| X-learner, linear | 14.5 (10.9 to 18.2) | 29.7 (24.5 to 34.9) | 42.7 (36.1 to 49.3) | 85.6 (76.2 to 95.1) |
| two-model, LightGBM | 9.1 (5.8 to 12.5) | 29.1 (23.7 to 34.5) | 45.5 (38.7 to 52.2) | 82.0 (72.6 to 91.4) |
| X-learner, LightGBM | 11.5 (8.1 to 14.9) | 30.0 (24.5 to 35.5) | 46.5 (39.6 to 53.3) | 84.8 (75.3 to 94.2) |
| causal forest | 8.6 (5.2 to 12.1) | 26.4 (21.0 to 31.8) | 45.0 (38.2 to 51.8) | 83.4 (74.0 to 92.8) |
| men's to all |  |  |  | 82.9 (73.5 to 92.3) |
| women's to all |  |  |  | 50.3 (41.3 to 59.3) |

## Other uplift methods against the men's email for everyone

Reported so that nothing is hidden. These cannot replace the chosen method.

| Method | Difference in visits per 1,000 |
|---|---|
| X-learner, linear | 2.9 (-2.1 to 7.9) |
| two-model, LightGBM | -0.9 (-5.7 to 3.9) |
| X-learner, LightGBM | 1.9 (-2.7 to 6.6) |
| causal forest | 0.6 (-2.1 to 3.3) |

## Qini, in extra visits per 1,000

Zero means the ranking is no better than random.

| Method and email | Qini |
|---|---|
| two-model, logistic, men's email | 2.9 (-0.0 to 5.8) |
| two-model, logistic, women's email | 10.4 (7.7 to 13.2) |
| X-learner, linear, men's email | 2.2 (-1.0 to 5.0) |
| X-learner, linear, women's email | 9.1 (6.6 to 11.6) |
| two-model, LightGBM, men's email | 3.2 (0.4 to 5.9) |
| two-model, LightGBM, women's email | 5.8 (3.4 to 8.2) |
| X-learner, LightGBM, men's email | 2.7 (0.0 to 5.4) |
| X-learner, LightGBM, women's email | 7.4 (4.9 to 9.9) |
| causal forest, men's email | 1.9 (-0.6 to 4.6) |
| causal forest, women's email | 6.5 (4.0 to 9.1) |
