# Analysis plan for the held-back test

Written on 2026-12-27, after phase 3 and before the 32,001 held-back customers were opened. The commit date of this file shows the order. The held-back data will be scored once, following this plan. Any change after that will be reported, with the reason.

## The question

Does choosing the email for each customer with an uplift model bring more visits than sending everyone the men's email?

## The method being tested

**Two-model learner with logistic regression.** One model predicts visits for customers who got the men's email, one for the women's email, and one for no email. The predicted lift of an email is the difference from the no email model.

It was chosen by a rule committed before any real comparison was run (commit `2526b9f`): the simplest method within one standard error of the highest average gain. The highest was the linear X-learner. The gap was 1.5 visits per 1,000 with a standard error of 1.5, so it was a close call.

All models are trained once on all 31,999 development customers, with the settings in `models.py`. Shares such as "top 30%" are taken across all held-back customers.

## Main comparison

- **Policies:** the uplift model's better email for each customer, against the men's email for everyone. Both email 100% of customers.
- **Measure:** difference in visits per 1,000 customers, with a 95% interval from `policy_gap`.
- **Why 100%:** an email costs very little, so emailing everyone is the real alternative. It is also the cleanest test of choosing between emails.

| Result | What we will say |
|---|---|
| The whole interval is above zero | The uplift model beat the simple choice |
| The whole interval is below zero | The uplift model did worse |
| The interval includes zero | This test cannot tell them apart, so use the simpler choice: the men's email for everyone |

**What we can detect.** The two policies differ for about 26% of customers. A true gap of about 7 visits per 1,000 would be caught 80% of the time. Smaller gaps would often be missed.

**What we expect.** No win. On development data the uplift model was 3.4 visits per 1,000 behind (interval 8.4 behind to 1.7 ahead).

## Second question 1: is uplift better than the common approach when fewer emails are sent?

Uplift model against the likely visitors model (LightGBM, the stronger of the two on development data), at 10%, 30% and 50% of customers. Measure: visits per 1,000. These are three chances to find something by luck, so each interval is 98.3% instead of 95%. The same win rule applies.

## Second question 2: does the pattern hold?

On development data, the women's email brought 9 extra visits per 1,000 from customers who had only bought men's items, and 67 from customers who had only bought women's items.

Test: the lift from the women's email among women's only buyers, minus the lift among men's only buyers. The pattern holds if the 95% interval for that difference is above zero.

## Also reported, not used to decide

- All seven policies at 10%, 30%, 50% and 100%, against no email, with 95% intervals.
- The main comparison for purchases and spend. Phase 1 showed these are too noisy to decide anything unless the gap is large.
- Qini for each email.
- The other uplift methods, so that a method that would have done better is not hidden. They cannot replace the chosen method.

## Not planned

No new features, tuning, customer groups or email volumes after the data is opened. If something interesting turns up, it will be labeled as found afterwards.
