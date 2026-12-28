# Build log

## 2026-12-27, phase 1

**Set up.** New repo, Python 3.13, pinned packages. `econml` 0.17.1 and `scikit-learn` 1.9.1 install together without conflict. Added a small `pyproject.toml` so the code can be installed, and `requirements-lock.txt` with every resolved version.

**Matched the plan.** The Hillstrom group table is reproduced exactly and is now an automated test. Criteo has 13,979,592 rows and 12 features, as the plan says. The "25M rows" and "11 features" on its page are wrong for this file.

**Surprises**

- **The Criteo file is not shuffled.** Over 99.9% of its 1,000-row stretches hold only treated or only untreated rows, and visit rates differ a lot between stretches. Taking the first million rows would give no untreated rows at all. Every sample must be random.
- **Treatment can be partly guessed in Criteo.** AUC is about 0.51. Small, but adjusting for it moves the visit gap from 10.5 to 8.9 per 1,000. Phase 4 must adjust.
- **6,562 Hillstrom rows are identical to an earlier row.** There is no customer number, so real duplicates cannot be ruled out. The columns are coarse and 7,947 customers share the lowest `history` value of $29.99, so matches by chance are expected. All rows are kept.
- **About 2.8 million Criteo rows share all 12 features with another row.** There is no user number, so similar rows can land in both training and test. All rows are kept.
- **Purchases and spend are weaker than hoped for comparing policies.** The plan already expected this. The numbers now say how weak: about 2.8 buyers per 1,000 and $0.45 per customer.

**Decisions**

- Split Hillstrom 50/50, by email group only. Reasons are in `explain.md`.
- Fixed 4 million random Criteo test rows now, so they are never trained on.
- Put the balance and effect code in `checks.py` and the report in `phase1.py`. The plan did not list these files. `evaluate.py` is left for the policy measures in phase 2.

**Limits of the lock.** The held-back file is read-only and guarded in code, but the raw download still holds every row. The lock prevents accidents and leaves a record. It does not stop someone determined to look.

## 2026-12-27, phase 2

**Built.** `evaluate.py` scores policies, compares two policies and computes Qini, all with intervals. `simulate.py` makes artificial customers with known answers. `policy.py` has one function so far, which picks the top share and breaks ties at random. No targeting model has been scored.

**Surprises**

- **One check looked slightly off.** Two random policies should differ by zero. Over 2,000 repeats the average was 0.19 visits per 1,000 below zero, about 2.7 standard errors. With 19 checks, one like that is not rare, but it could have been a bug. Another 9,000 repeats with six new seeds averaged zero, so it was luck. The first seed was kept.
- **Ignoring unequal chances of treatment can be badly wrong.** In an artificial case built to be harsher than Criteo, the simple comparison said 55 extra visits per 1,000 when the truth was 19. Weighting by the chance of treatment fixed it. Phase 4 needs these weights.
- **The first version took 90 seconds.** The Qini resampling was the slow part. Reworking it, using 3,000 instead of 5,000 artificial customers per Qini test, and splitting the work brought all tests to about 46 seconds. The number of repeats stayed the same.

**Checked that the tests can fail.** Three bugs were added to temporary copies: intervals too narrow, weights ignored, and a wrong Qini formula. The tests failed each time.

**Decisions**

- Added `scikit-uplift` 0.8.0, used only in the tests as an outside check.
- Weights are optional, and only for Criteo. Hillstrom does not need them because everyone had the same chance of each email.
- Moved the code version helper from `phase1.py` to `data.py`, since both reports use it.
