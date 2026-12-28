# Sample-size study (Criteo)

Made by `make scale` on 2026-12-28, code version `15ec36b`. Scored on the same 4,000,000 test rows every time.

Numbers are the share of all extra visits in this file that a policy captures. Random picks capture the same share as they treat, so 30% at 30%. Criteo changed the sampling, so this says nothing about how well the ads really worked.

## Treat the top 10%

Share of extra visits captured:

| Training rows | X-learner, LightGBM | likely visitors, LightGBM | likely visitors, logistic | two-model, LightGBM | two-model, logistic |
|---|---|---|---|---|---|
| 10,000 | 52.1% (45.3% to 58.9%) | 62.7% (56.9% to 68.4%) | 61.1% (55.4% to 66.8%) | 52.1% (46.6% to 57.6%) | 55.0% (48.7% to 61.2%) |
| 30,000 | 61.8% (55.7% to 67.9%) | 63.0% (57.3% to 68.7%) | 61.7% (56.0% to 67.4%) | 58.3% (52.6% to 64.0%) | 67.3% (61.6% to 72.9%) |
| 100,000 | 64.8% (59.6% to 69.9%) | 63.6% (57.8% to 69.3%) | 61.8% (56.1% to 67.5%) | 63.5% (58.2% to 68.8%) | 70.3% (64.9% to 75.7%) |
| 300,000 | 69.1% (63.9% to 74.4%) | 64.2% (58.5% to 69.9%) | 62.0% (56.3% to 67.7%) | 69.3% (64.0% to 74.6%) | 73.8% (68.5% to 79.1%) |
| 1,000,000 | 73.4% (68.2% to 78.7%) | 64.3% (58.6% to 70.0%) | 61.9% (56.2% to 67.5%) | 72.3% (67.0% to 77.7%) | 76.3% (71.1% to 81.4%) |
| 3,000,000 | 74.9% (69.7% to 80.1%) | 64.3% (58.6% to 70.1%) | 61.7% (56.0% to 67.4%) | 72.3% (66.9% to 77.7%) | 76.1% (71.1% to 81.2%) |

Uplift minus likely visitors, in percentage points of extra visits captured:

| Training rows | Repeats | X-learner, LightGBM | two-model, LightGBM | two-model, logistic |
|---|---|---|---|---|
| 10,000 | 20 | -12.2 (-18.7 to -5.7), wins 15% | -11.7 (-16.5 to -7.0), wins 0% | -7.3 (-12.9 to -1.8), wins 30% |
| 30,000 | 20 | -3.0 (-8.4 to +2.4), wins 40% | -5.7 (-10.4 to -1.0), wins 10% | +4.9 (+0.4 to +9.3), wins 90% |
| 100,000 | 20 | -0.9 (-4.9 to +3.2), wins 45% | -1.1 (-5.1 to +3.0), wins 35% | +7.5 (+3.6 to +11.5), wins 95% **reliable** |
| 300,000 | 20 | +3.7 (+0.1 to +7.4), wins 95% **reliable** | +4.5 (+0.9 to +8.0), wins 100% **reliable** | +11.4 (+7.9 to +14.9), wins 100% **reliable** |
| 1,000,000 | 10 | +7.6 (+3.9 to +11.3), wins 100% **reliable** | +7.5 (+4.0 to +11.0), wins 100% **reliable** | +13.3 (+9.4 to +17.3), wins 100% **reliable** |
| 3,000,000 | 5 | +9.2 (+5.5 to +12.9), wins 100% **reliable** | +7.5 (+4.0 to +11.0), wins 100% **reliable** | +13.3 (+9.5 to +17.1), wins 100% **reliable** |

## Treat the top 30% (main volume)

Share of extra visits captured:

| Training rows | X-learner, LightGBM | likely visitors, LightGBM | likely visitors, logistic | two-model, LightGBM | two-model, logistic |
|---|---|---|---|---|---|
| 10,000 | 73.7% (65.3% to 82.2%) | 91.9% (84.9% to 99.0%) | 91.7% (84.7% to 98.8%) | 67.2% (60.3% to 74.1%) | 71.5% (63.7% to 79.2%) |
| 30,000 | 80.7% (73.8% to 87.6%) | 91.8% (84.7% to 98.9%) | 91.9% (84.8% to 98.9%) | 73.9% (67.4% to 80.4%) | 83.7% (77.1% to 90.3%) |
| 100,000 | 84.2% (77.9% to 90.6%) | 92.2% (85.1% to 99.3%) | 91.8% (84.8% to 98.9%) | 81.5% (75.3% to 87.8%) | 89.5% (83.0% to 95.9%) |
| 300,000 | 89.5% (83.0% to 95.9%) | 92.2% (85.1% to 99.3%) | 91.8% (84.7% to 98.9%) | 88.1% (81.7% to 94.6%) | 92.0% (85.6% to 98.4%) |
| 1,000,000 | 93.5% (86.9% to 100.1%) | 92.0% (84.9% to 99.1%) | 91.9% (84.8% to 98.9%) | 91.2% (84.7% to 97.7%) | 93.0% (86.7% to 99.3%) |
| 3,000,000 | 94.5% (87.7% to 101.2%) | 91.8% (84.7% to 98.9%) | 91.9% (84.9% to 99.0%) | 91.6% (84.9% to 98.3%) | 93.2% (86.9% to 99.5%) |

Uplift minus likely visitors, in percentage points of extra visits captured:

| Training rows | Repeats | X-learner, LightGBM | two-model, LightGBM | two-model, logistic |
|---|---|---|---|---|
| 10,000 | 20 | -19.3 (-26.4 to -12.2), wins 0% | -25.8 (-31.2 to -20.4), wins 0% | -21.4 (-27.9 to -14.8), wins 0% |
| 30,000 | 20 | -12.5 (-17.6 to -7.4), wins 0% | -19.1 (-24.0 to -14.2), wins 0% | -9.4 (-14.2 to -4.5), wins 0% |
| 100,000 | 20 | -9.5 (-13.8 to -5.3), wins 0% | -12.2 (-16.3 to -8.1), wins 0% | -3.5 (-7.3 to +0.2), wins 5% |
| 300,000 | 20 | -4.3 (-7.8 to -0.9), wins 0% | -5.5 (-9.1 to -2.0), wins 0% | -0.7 (-4.0 to +2.5), wins 30% |
| 1,000,000 | 10 | +0.1 (-3.3 to +3.4), wins 60% | -2.4 (-5.9 to +1.0), wins 0% | -0.1 (-3.7 to +3.4), wins 40% |
| 3,000,000 | 5 | +1.2 (-1.5 to +4.0), wins 80% | -1.8 (-5.2 to +1.6), wins 20% | +0.3 (-3.1 to +3.6), wins 60% |

## Treat the top 50%

Share of extra visits captured:

| Training rows | X-learner, LightGBM | likely visitors, LightGBM | likely visitors, logistic | two-model, LightGBM | two-model, logistic |
|---|---|---|---|---|---|
| 10,000 | 79.1% (70.8% to 87.3%) | 97.1% (89.7% to 104.4%) | 95.8% (88.5% to 103.2%) | 70.0% (62.9% to 77.2%) | 75.3% (67.2% to 83.4%) |
| 30,000 | 84.1% (77.0% to 91.1%) | 97.3% (89.9% to 104.7%) | 95.8% (88.5% to 103.1%) | 77.2% (70.5% to 83.9%) | 87.2% (80.4% to 94.0%) |
| 100,000 | 88.0% (81.5% to 94.6%) | 97.7% (90.3% to 105.0%) | 95.8% (88.4% to 103.1%) | 84.8% (78.3% to 91.3%) | 93.1% (86.4% to 99.8%) |
| 300,000 | 93.4% (86.7% to 100.2%) | 97.7% (90.3% to 105.1%) | 95.7% (88.4% to 103.0%) | 91.2% (84.5% to 97.9%) | 95.8% (89.0% to 102.5%) |
| 1,000,000 | 97.5% (90.5% to 104.4%) | 97.7% (90.3% to 105.1%) | 95.7% (88.4% to 103.1%) | 94.1% (87.3% to 100.8%) | 96.0% (89.4% to 102.6%) |
| 3,000,000 | 98.0% (91.0% to 105.1%) | 97.7% (90.4% to 105.1%) | 95.8% (88.4% to 103.1%) | 95.4% (88.5% to 102.3%) | 96.2% (89.6% to 102.9%) |

Uplift minus likely visitors, in percentage points of extra visits captured:

| Training rows | Repeats | X-learner, LightGBM | two-model, LightGBM | two-model, logistic |
|---|---|---|---|---|
| 10,000 | 20 | -18.3 (-24.7 to -11.9), wins 0% | -27.4 (-33.1 to -21.7), wins 0% | -21.1 (-27.9 to -14.3), wins 0% |
| 30,000 | 20 | -13.6 (-18.6 to -8.6), wins 0% | -20.8 (-25.8 to -15.9), wins 0% | -9.2 (-14.1 to -4.4), wins 0% |
| 100,000 | 20 | -10.1 (-14.2 to -6.0), wins 0% | -13.6 (-17.8 to -9.4), wins 0% | -3.2 (-6.9 to +0.5), wins 5% |
| 300,000 | 20 | -4.9 (-8.2 to -1.5), wins 0% | -6.9 (-10.4 to -3.4), wins 0% | -0.6 (-3.6 to +2.5), wins 35% |
| 1,000,000 | 10 | -1.0 (-4.1 to +2.1), wins 40% | -4.0 (-7.5 to -0.6), wins 0% | -0.6 (-3.9 to +2.7), wins 30% |
| 3,000,000 | 5 | -0.3 (-2.6 to +2.0), wins 20% | -2.6 (-5.7 to +0.4), wins 0% | -0.1 (-3.3 to +3.1), wins 40% |

## Checks added after seeing the first results

**Without weights for the chance of treatment, top 10%:**

| Training rows | X-learner, LightGBM | two-model, LightGBM | two-model, logistic |
|---|---|---|---|
| 10,000 | -13.5 (-20.3 to -6.7), wins 15% | -12.9 (-17.7 to -8.2), wins 0% | -9.4 (-14.9 to -3.9), wins 5% |
| 30,000 | -3.4 (-8.9 to +2.0), wins 35% | -7.1 (-11.8 to -2.3), wins 10% | +3.0 (-1.4 to +7.4), wins 85% |
| 100,000 | -2.4 (-6.5 to +1.6), wins 15% | -3.1 (-7.1 to +1.0), wins 25% | +5.5 (+1.6 to +9.4), wins 95% **reliable** |
| 300,000 | +2.1 (-1.5 to +5.8), wins 85% | +3.0 (-0.6 to +6.6), wins 95% | +9.7 (+6.2 to +13.2), wins 100% **reliable** |
| 1,000,000 | +6.2 (+2.4 to +9.9), wins 100% **reliable** | +6.2 (+2.7 to +9.7), wins 100% **reliable** | +11.6 (+7.7 to +15.5), wins 100% **reliable** |
| 3,000,000 | +7.8 (+4.1 to +11.5), wins 100% **reliable** | +6.2 (+2.7 to +9.7), wins 100% **reliable** | +11.7 (+7.9 to +15.4), wins 100% **reliable** |

**Without weights for the chance of treatment, top 30%:**

| Training rows | X-learner, LightGBM | two-model, LightGBM | two-model, logistic |
|---|---|---|---|
| 10,000 | -23.9 (-32.6 to -15.2), wins 0% | -32.7 (-38.9 to -26.6), wins 0% | -28.1 (-35.4 to -20.7), wins 0% |
| 30,000 | -15.3 (-21.2 to -9.5), wins 0% | -24.7 (-30.2 to -19.3), wins 0% | -12.8 (-17.9 to -7.6), wins 0% |
| 100,000 | -13.6 (-18.0 to -9.2), wins 0% | -17.3 (-21.5 to -13.0), wins 0% | -6.2 (-10.1 to -2.4), wins 0% |
| 300,000 | -7.3 (-10.7 to -3.8), wins 0% | -8.0 (-11.5 to -4.4), wins 0% | -2.4 (-5.6 to +0.8), wins 10% |
| 1,000,000 | -2.5 (-5.9 to +0.9), wins 10% | -4.1 (-7.6 to -0.6), wins 0% | -1.8 (-5.3 to +1.7), wins 0% |
| 3,000,000 | -1.0 (-3.7 to +1.8), wins 20% | -3.0 (-6.4 to +0.3), wins 0% | -1.2 (-4.5 to +2.1), wins 0% |

**Larger trees (300 trees of 31 leaves), 1,000,000 training rows, 5 repeats:**

| Treated | X-learner, LightGBM | two-model, LightGBM |
|---|---|---|
| 10% | +2.9 (-1.1 to +6.9), wins 100% | +2.3 (-1.8 to +6.3), wins 100% |
| 30% | -7.0 (-11.0 to -3.0), wins 0% | -9.4 (-13.8 to -5.0), wins 0% |
| 50% | -7.4 (-11.3 to -3.6), wins 0% | -10.9 (-15.3 to -6.5), wins 0% |
