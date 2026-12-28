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
