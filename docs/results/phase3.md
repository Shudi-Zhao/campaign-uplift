# Phase 3 results: targeting methods, development customers only

Made by `make phase3` on 2026-12-27, code version `421f936`. 31,999 customers, 5-fold cross-validation repeated 10 times. The held-back customers were not used.

Intervals are 95%. They cover the luck of who was in the test. **These results helped choose the method, so they are not the final answer.**

## Extra visits per 1,000 customers, compared with no email

| Method | Email 10% | Email 30% | Email 50% | Email 100% |
|---|---|---|---|---|
| random pick, men's | 7.2 (4.2 to 10.1) | 21.4 (16.3 to 26.5) | 35.4 (28.7 to 42.0) | 70.3 (61.0 to 79.7) |
| simple rule | 7.4 (4.1 to 10.7) | 23.8 (18.2 to 29.5) | 35.6 (28.5 to 42.7) | 71.0 (61.7 to 80.4) |
| likely visitors, logistic | 9.8 (6.1 to 13.4) | 24.8 (18.8 to 30.7) | 37.4 (30.0 to 44.8) | 70.3 (61.0 to 79.7) |
| likely visitors, LightGBM | 10.3 (6.7 to 13.9) | 25.1 (19.2 to 31.0) | 38.2 (30.9 to 45.5) | 70.3 (61.0 to 79.7) |
| two-model, logistic | 11.8 (8.3 to 15.4) | 19.5 (14.0 to 25.0) | 30.9 (24.1 to 37.7) | 67.0 (57.7 to 76.3) |
| X-learner, linear | 11.7 (8.1 to 15.2) | 22.3 (17.1 to 27.5) | 33.3 (26.8 to 39.8) | 67.9 (58.6 to 77.2) |
| two-model, LightGBM | 6.9 (3.6 to 10.2) | 19.2 (13.9 to 24.5) | 31.9 (25.3 to 38.6) | 64.3 (55.0 to 73.5) |
| X-learner, LightGBM | 7.2 (3.9 to 10.6) | 18.7 (13.4 to 24.1) | 32.4 (25.7 to 39.1) | 65.3 (56.0 to 74.5) |
| causal forest | 6.2 (2.8 to 9.5) | 18.2 (12.9 to 23.6) | 32.2 (25.4 to 38.9) | 69.8 (60.5 to 79.1) |
| men's to all | | | | 70.3 (61.0 to 79.7) |
| women's to all | | | | 40.2 (31.2 to 49.1) |

How much each answer moves when only the random split changes (standard deviation over repeats):

| Method | Email 10% | Email 30% | Email 50% | Email 100% |
|---|---|---|---|---|
| random pick, men's | 1.6 | 1.7 | 1.9 | 0.0 |
| simple rule | 1.2 | 1.1 | 0.4 | 0.0 |
| likely visitors, logistic | 0.4 | 0.7 | 0.4 | 0.0 |
| likely visitors, LightGBM | 0.7 | 1.1 | 1.0 | 0.0 |
| two-model, logistic | 0.6 | 1.6 | 1.9 | 1.7 |
| X-learner, linear | 0.4 | 1.4 | 1.5 | 1.4 |
| two-model, LightGBM | 1.3 | 1.8 | 1.0 | 1.6 |
| X-learner, LightGBM | 1.3 | 1.1 | 1.4 | 1.5 |
| causal forest | 1.3 | 1.0 | 1.7 | 1.1 |

## Which uplift method was chosen

Highest average: **X-learner, linear**. Chosen by the rule fixed in advance (simplest within one standard error of the highest): **two-model, logistic**.

| Method, simplest first | Average gain over volumes | Behind the highest | Standard error |
|---|---|---|---|
| two-model, logistic | 32.3 | 1.5 | 1.5 |
| X-learner, linear | 33.8 | 0.0 | 0.0 |
| two-model, LightGBM | 30.6 | 3.2 | 2.4 |
| X-learner, LightGBM | 30.9 | 2.7 | 2.3 |
| causal forest | 31.6 | 2.1 | 2.3 |

## two-model, logistic against the simpler policies, same number of emails

**Extra visits per 1,000**

| Compared with | Email 10% | Email 30% | Email 50% | Email 100% |
|---|---|---|---|---|
| random pick, men's | 4.6 (0.3 to 8.9) | -2.0 (-8.3 to 4.4) | -4.6 (-11.7 to 2.6) | -3.4 (-8.4 to 1.7) |
| simple rule | 4.4 (-0.0 to 8.9) | -4.4 (-10.5 to 1.8) | -4.8 (-11.5 to 2.0) | -3.9 (-8.2 to 0.3) |
| likely visitors, logistic | 2.2 (-0.7 to 5.0) | -4.9 (-10.6 to 0.8) | -6.2 (-12.8 to 0.4) | -3.4 (-8.4 to 1.7) |
| likely visitors, LightGBM | 1.6 (-1.2 to 4.4) | -5.4 (-11.0 to 0.2) | -7.1 (-13.7 to -0.4) | -3.4 (-8.4 to 1.7) |

**Extra buyers per 1,000**

| Compared with | Email 10% | Email 30% | Email 50% | Email 100% |
|---|---|---|---|---|
| random pick, men's | 0.7 (-0.6 to 2.0) | 0.3 (-1.5 to 2.2) | -0.2 (-2.2 to 1.8) | -0.7 (-2.1 to 0.7) |
| simple rule | 0.2 (-1.1 to 1.6) | -0.0 (-1.7 to 1.7) | -0.1 (-1.9 to 1.7) | -0.2 (-1.4 to 1.1) |
| likely visitors, logistic | -0.2 (-1.1 to 0.7) | -0.7 (-2.4 to 0.9) | -0.3 (-2.2 to 1.5) | -0.7 (-2.1 to 0.7) |
| likely visitors, LightGBM | -0.2 (-1.1 to 0.6) | -1.0 (-2.7 to 0.6) | -0.5 (-2.3 to 1.4) | -0.7 (-2.1 to 0.7) |

**Extra spend per customer, $**

| Compared with | Email 10% | Email 30% | Email 50% | Email 100% |
|---|---|---|---|---|
| random pick, men's | 0.04 (-0.15 to 0.24) | 0.02 (-0.28 to 0.31) | -0.06 (-0.37 to 0.26) | -0.12 (-0.33 to 0.09) |
| simple rule | 0.02 (-0.19 to 0.23) | -0.08 (-0.36 to 0.19) | -0.12 (-0.40 to 0.16) | -0.07 (-0.23 to 0.09) |
| likely visitors, logistic | -0.09 (-0.26 to 0.08) | -0.19 (-0.48 to 0.10) | -0.07 (-0.38 to 0.24) | -0.12 (-0.33 to 0.09) |
| likely visitors, LightGBM | -0.07 (-0.22 to 0.09) | -0.19 (-0.48 to 0.10) | -0.08 (-0.40 to 0.24) | -0.12 (-0.33 to 0.09) |

Groups too small to score hold at most 0.021% of customers in any comparison and count as no difference.

At 100%, random pick and likely visitors are the same as sending the men's email to everyone.

Share given the women's email when everyone gets one: simple rule 45%, two-model, logistic 26%, X-learner, linear 26%, two-model, LightGBM 24%, X-learner, LightGBM 23%, causal forest 8%.

## Do predicted lifts match real ones?

Slope of real on predicted lift. 1 is right, 0 is noise, between 0 and 1 is the right direction but exaggerated.

| Method | men's vs none | women's vs none | men's vs women's |
|---|---|---|---|
| two-model, logistic | 0.26 (-0.27 to 0.79) | 0.62 (0.33 to 0.91) | 0.70 (0.36 to 1.03) |
| X-learner, linear | 0.35 (-0.20 to 0.90) | 0.72 (0.43 to 1.01) | 0.72 (0.39 to 1.05) |
| two-model, LightGBM | -0.07 (-0.40 to 0.26) | 0.42 (0.18 to 0.66) | 0.14 (-0.14 to 0.41) |
| X-learner, LightGBM | -0.08 (-0.52 to 0.35) | 0.62 (0.35 to 0.89) | 0.27 (-0.05 to 0.59) |
| causal forest | -0.49 (-1.22 to 0.24) | 0.75 (0.31 to 1.18) | 0.29 (-0.23 to 0.82) |

two-model, logistic, customers in fifths from lowest to highest predicted lift. Visits per 1,000:

| Comparison | Fifth | Predicted | Real |
|---|---|---|---|
| men's vs none | 1 | 51.5 | 94.0 (73.0 to 115.1) |
| men's vs none | 2 | 60.6 | 54.5 (35.1 to 73.9) |
| men's vs none | 3 | 65.9 | 68.2 (48.6 to 87.9) |
| men's vs none | 4 | 71.5 | 67.0 (46.8 to 87.2) |
| men's vs none | 5 | 102.5 | 68.2 (44.5 to 91.8) |
| women's vs none | 1 | -5.6 | 19.2 (-2.2 to 40.6) |
| women's vs none | 2 | 18.9 | 2.9 (-13.6 to 19.5) |
| women's vs none | 3 | 48.9 | 69.8 (50.3 to 89.4) |
| women's vs none | 4 | 68.3 | 82.2 (61.7 to 102.7) |
| women's vs none | 5 | 76.3 | 26.6 (5.4 to 47.7) |
| men's vs women's | 1 | -9.4 | 20.7 (-1.4 to 42.8) |
| men's vs women's | 2 | 1.7 | -5.6 (-27.4 to 16.2) |
| men's vs women's | 3 | 29.6 | 20.8 (0.5 to 41.0) |
| men's vs women's | 4 | 51.6 | 69.1 (47.6 to 90.6) |
| men's vs women's | 5 | 71.2 | 43.3 (18.8 to 67.8) |

## Who responds

Extra visits per 1,000. The p value asks whether lift differs between the kinds. With 18 such tests, only p below 0.0028 is treated as real. The last column is how often a random half of the customers shows the same direction.

| Customers | Comparison | Kind | Number | Extra visits | p | Same direction |
|---|---|---|---|---|---|---|
| bought before | men's vs none | both | 3,243 | 122.7 (87.1 to 158.3) | 0.0083 | 100% |
| bought before | men's vs none | men's only | 14,427 | 63.7 (50.0 to 77.3) | 0.0083 | 100% |
| bought before | men's vs none | women's only | 14,329 | 65.5 (52.2 to 78.9) | 0.0083 | 100% |
| bought before | women's vs none | both | 3,243 | 66.1 (31.4 to 100.8) | 0.0000 | 100% |
| bought before | women's vs none | men's only | 14,427 | 9.0 (-3.4 to 21.4) | 0.0000 | 92% |
| bought before | women's vs none | women's only | 14,329 | 66.9 (53.6 to 80.3) | 0.0000 | 100% |
| bought before | men's vs women's | both | 3,243 | 56.6 (18.7 to 94.5) | 0.0000 | 100% |
| bought before | men's vs women's | men's only | 14,427 | 54.6 (40.8 to 68.5) | 0.0000 | 100% |
| bought before | men's vs women's | women's only | 14,329 | -1.4 (-16.1 to 13.3) | 0.0000 | 58% |
| last purchase | men's vs none | 1 to 4 months | 13,720 | 74.0 (58.6 to 89.4) | 0.7125 | 100% |
| last purchase | men's vs none | 5 to 8 months | 8,367 | 64.3 (46.6 to 82.0) | 0.7125 | 100% |
| last purchase | men's vs none | 9 to 12 months | 9,912 | 71.1 (56.0 to 86.2) | 0.7125 | 100% |
| last purchase | women's vs none | 1 to 4 months | 13,720 | 33.0 (18.3 to 47.7) | 0.1939 | 100% |
| last purchase | women's vs none | 5 to 8 months | 8,367 | 53.7 (36.5 to 70.9) | 0.1939 | 100% |
| last purchase | women's vs none | 9 to 12 months | 9,912 | 39.5 (25.3 to 53.8) | 0.1939 | 100% |
| last purchase | men's vs women's | 1 to 4 months | 13,720 | 41.0 (24.9 to 57.1) | 0.0543 | 100% |
| last purchase | men's vs women's | 5 to 8 months | 8,367 | 10.5 (-8.5 to 29.6) | 0.0543 | 85% |
| last purchase | men's vs women's | 9 to 12 months | 9,912 | 31.6 (15.3 to 47.9) | 0.0543 | 100% |
| past-year spend | men's vs none | above the middle | 15,999 | 71.5 (57.5 to 85.6) | 0.8103 | 100% |
| past-year spend | men's vs none | below the middle | 16,000 | 69.2 (56.9 to 81.5) | 0.8103 | 100% |
| past-year spend | women's vs none | above the middle | 15,999 | 40.7 (27.3 to 54.2) | 0.8680 | 100% |
| past-year spend | women's vs none | below the middle | 16,000 | 39.2 (27.6 to 50.9) | 0.8680 | 100% |
| past-year spend | men's vs women's | above the middle | 15,999 | 30.8 (16.0 to 45.5) | 0.9389 | 100% |
| past-year spend | men's vs women's | below the middle | 16,000 | 30.0 (16.8 to 43.2) | 0.9389 | 100% |
| new customer | men's vs none | new | 16,047 | 72.8 (60.8 to 84.9) | 0.5982 | 100% |
| new customer | men's vs none | not new | 15,952 | 67.8 (53.6 to 82.0) | 0.5982 | 100% |
| new customer | women's vs none | new | 16,047 | 46.4 (35.0 to 57.8) | 0.1920 | 100% |
| new customer | women's vs none | not new | 15,952 | 34.5 (20.8 to 48.2) | 0.1920 | 100% |
| new customer | men's vs women's | new | 16,047 | 26.4 (13.4 to 39.5) | 0.4962 | 100% |
| new customer | men's vs women's | not new | 15,952 | 33.3 (18.5 to 48.1) | 0.4962 | 100% |
| channel | men's vs none | Multichannel | 3,902 | 65.6 (37.3 to 94.0) | 0.6071 | 100% |
| channel | men's vs none | Phone | 14,017 | 75.5 (62.3 to 88.8) | 0.6071 | 100% |
| channel | men's vs none | Web | 14,080 | 66.2 (51.5 to 80.8) | 0.6071 | 100% |
| channel | women's vs none | Multichannel | 3,902 | 47.3 (19.6 to 75.1) | 0.6559 | 100% |
| channel | women's vs none | Phone | 14,017 | 42.8 (30.4 to 55.3) | 0.6559 | 100% |
| channel | women's vs none | Web | 14,080 | 35.5 (21.4 to 49.6) | 0.6559 | 100% |
| channel | men's vs women's | Multichannel | 3,902 | 18.3 (-11.9 to 48.5) | 0.6993 | 89% |
| channel | men's vs women's | Phone | 14,017 | 32.7 (18.4 to 46.9) | 0.6993 | 100% |
| channel | men's vs women's | Web | 14,080 | 30.6 (15.3 to 45.9) | 0.6993 | 100% |
| area | men's vs none | Rural | 4,840 | 67.2 (40.3 to 94.0) | 0.9433 | 100% |
| area | men's vs none | Suburban | 14,331 | 69.3 (55.6 to 83.0) | 0.9433 | 100% |
| area | men's vs none | Urban | 12,828 | 71.9 (57.5 to 86.2) | 0.9433 | 100% |
| area | women's vs none | Rural | 4,840 | 27.3 (1.4 to 53.2) | 0.5449 | 98% |
| area | women's vs none | Suburban | 14,331 | 43.6 (30.5 to 56.7) | 0.5449 | 100% |
| area | women's vs none | Urban | 12,828 | 40.9 (27.2 to 54.6) | 0.5449 | 100% |
| area | men's vs women's | Rural | 4,840 | 39.9 (12.4 to 67.4) | 0.6577 | 99% |
| area | men's vs women's | Suburban | 14,331 | 25.7 (11.1 to 40.3) | 0.6577 | 100% |
| area | men's vs women's | Urban | 12,828 | 31.0 (15.7 to 46.3) | 0.6577 | 100% |
