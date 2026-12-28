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

## 2026-12-27, phase 3

**Built.** `models.py` has five uplift methods and two versions of the likely visitors model. `policy.py` turns scores into choices. `phase3.py` compares them on development customers. `charts.py` draws three charts. The held-back customers were not opened.

**Order of work.** The methods and the rule for choosing one were committed (`2526b9f`) before any real comparison ran. The first run stopped with an error and showed no results. After the fix (`421f936`) the comparison ran once.

**What went wrong**

- **A tool from phase 2 could not handle rare choices.** When two policies differ in an unusual way for only a few customers, sometimes none of them had received one of the two emails, and scoring stopped. Such groups now count as no difference, their share is reported, and more than 0.5% is an error. The largest share here was 0.021% of customers, too small to matter.
- **A test of the models was too strict.** It asked for accurate lift for each person, and LightGBM missed the cutoff. The cutoff was a guess. The test now checks what should be true: the average lift for each kind of customer, and the right email for each. The miss is useful in itself, because it shows how noisy predictions for one person are.

**Surprises**

- The best email for women's only buyers is a tie. I expected a clear win for the women's email.
- Sending the men's email to random customers did about as well as the uplift models at 30% and 50%.
- The choice of method was a near tie. The chosen method was 1.45 visits per 1,000 behind the highest, and the limit was 1.51. The analysis plan says so.

**Decisions**

- The main comparison uses 100% volume, because email is cheap and the men's email for everyone is the baseline to beat. The uplift model looked best at 10%, so choosing 10% as the main test would have been picking the flattering result.
- The simple rule sends to the most recent customers first when not everyone is emailed. The original plan did not say how to pick them, and recency is a common choice.

## 2026-12-27 and 2026-12-28, phase 4

**Order of work.** The scoring script was rehearsed on a split of the development customers and committed (`d1eace6`). Then the held-back customers were opened once, as `docs/results/held-back-openings.csv` shows. The sample-size study was committed in the same version, before it ran.

**Final test.** No clear difference between the uplift model and the men's email for everyone. The customer pattern from phase 3 held.

**Surprises**

- The sign flipped. The uplift model was 3.4 behind in development and 3.1 ahead in the final test. Both intervals include zero.
- The women's email had a small real effect on men's only buyers this time, 13 per 1,000 (1 to 25). The phase 3 chart title said the women's email "did not" work for every group, which was too strong. The title was changed.
- On Criteo, a likely visitors model trained on 10,000 rows was about as good as one trained on 3 million.
- Larger trees hurt the uplift models even with 1 million rows.

**Changes after seeing results.** Two checks were added to the sample-size study and are labeled in the report: the 10% comparison without weights, and larger trees. The main test and its definition did not change. The rerun gave identical numbers for all 192 results from the first run.

**Limits**

- Only one learner family was tried with two sizes of trees. A tuned model could need less data.
- Repeats at 1 and 3 million rows overlap, because they are drawn from the same 10 million. Their spread is a little too small.
- Weights fix only differences that the 12 features can see.

**Publishing.** The Criteo license is non-commercial and share-alike, so its chart and results are shared under the same license, with credit.

## 2026-12-28, published

- Tests failed on a fresh copy, because one simulation read a file that only exists after `make phase1`. Tests that need real customers are now skipped until then.
- `make setup` used a fixed path to Python. It now uses `python3.13` from the path.
- No result changed.
