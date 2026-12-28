# How to explain this project

## Phase 1: data and a fair test

### What was done and why

1. **Downloaded both files and pinned a checksum for each.** If a source changes its file, the code stops instead of giving different numbers. The Criteo checksum matches the one Hugging Face publishes. Hillstrom publishes none, so ours only proves the file has not changed since our first download.
2. **Checked that the groups looked alike before the email.** This is what makes the comparison fair. If they were alike before, a difference afterwards comes from the email or from chance, and the interval covers chance.
3. **Measured the average effect of each email.** This is the difference between two group averages, with a 95% interval. Spend is very uneven, so its interval was checked by resampling customers. Both ways agree.
4. **Worked out the smallest gap between two policies we could detect**, then chose the split.
5. **Set aside half of the customers.** Their file is separate and read-only, and the code will not open it until the analysis plan is committed. Each opening is logged.

### The split: 32,000 to develop, 32,000 held back

Two policies only differ for the customers they treat differently. Among those, only the ones who happened to get the email that one of the policies wanted are useful. So much less than the full sample does the work:

`smallest gap = 2.8 x share treated differently x standard error among those customers`

The 2.8 is 1.96 for the 95% interval plus 0.84 for an 80% chance of catching a real gap.

If two policies send a different email to half of the customers, the smallest gap we would usually catch is:

| Held back | Extra visits per 1,000 |
|---|---|
| 20% | 16.0 |
| 30% | 13.1 |
| **50%** | **10.1** |
| 70% | 8.5 |

The usual 20% would miss most gaps we might hope to see. Going from 50% to 70% gains little and takes away 40% of the development data. Half leaves about 10,700 customers per group on each side.

For Criteo, 4 million random rows are the fixed test set and about 10 million are for training.

### What the data can answer

- Does each email work on average? Yes, both do, for visits, purchases and spend.
- Which email is better on average? The men's email.
- Does targeting beat a simple policy by about 10 or more visits per 1,000? Yes, that size would usually show.
- On Criteo: how do methods compare as training data grows?

### What it cannot answer

- Whether targeting beats a simple policy by a small amount, such as 3 visits per 1,000.
- Whether targeting wins on purchases or spend, unless the win is large. Only 578 customers bought. The detectable gap in spend is about $0.45 per customer, while the men's email adds $0.77 in total.
- Anything about discounts, unsubscribes, effects after two weeks, repeated emails, other retailers, or today.
- How well Criteo's ads really worked, or what they were worth.

### Three hard questions

**1. You looked at the results of all 64,000 customers in phase 1. Is the held-back set still clean?**
Mostly, and here is the limit. I saw the average result of each email on everyone, and those averages were already public. They helped choose the split size. I did not look at how the effect varies between kinds of customer, which is what a targeting model learns. The split itself used only the email group and a random seed. The honest gap is that others have published on this dataset, so no one comes to it fully blind.

**2. Half the data for testing is a lot. Why not cross-validation on everything?**
Cross-validation on everything would give tighter intervals, and I use it inside the development half. But after trying many methods, the best cross-validated score is partly luck. One untouched set, scored once by a plan written first, avoids that. The price is a wider interval, and I can say how wide.

**3. The Criteo data is called randomized, but you can partly predict who was treated. Doesn't that break it?**
It weakens it. The features guess treatment with an AUC of about 0.51, where 0.50 is pure chance. That sounds tiny, but with 14 million rows it is far beyond luck, and it matters: the gap in visits falls from 10.5 to 8.9 per 1,000 after comparing rows with a similar chance of treatment. A likely reason is that the file joins several tests with different treated shares and different kinds of users. I cannot confirm that, because the file has no test label. So phase 4 will adjust for the chance of treatment. That only fixes differences the 12 features can see, which is one more reason to use Criteo only to compare methods.

## Phase 2: prove the measuring tools work

### What was done and why

A mistake in the scoring code would make every later result wrong, and nothing in real data would reveal it, because the true answer is never known. So the tools were tested first on artificial customers whose true answers are known.

**How a policy is scored.** Say a policy picks the men's email for some customers. One third of them happened to get it in the real test, and another third got nothing. Both thirds were picked at random, so the difference between them is a fair estimate of what the policy adds for those customers. Do this for each choice the policy makes, then add the parts up by their share of customers.

**How two policies are compared.** Customers who get the same choice from both policies add exactly zero, so they are left out of the noise. This gives a tighter interval than scoring each policy alone and subtracting.

**What Qini adds.** It scores a ranking, not a policy. Email the top 10%, 20% and so on, and draw the extra results. Random picks give a straight line. Qini is the area between the curve and that line.

**What was checked**

- The estimates average out to the known truth, for visits, purchases and spend.
- 95% intervals contain the truth about 95% of the time, at the same size as the held-back set.
- Random picks and shuffled labels show about zero gain. The shuffle was also done on the real development data, which has the real uneven spend.
- The Qini curve matches the `scikit-uplift` library point by point on the same input, including tied scores.
- The error the formula forecast in phase 1, used to choose the split, matches the simulated error.

**How our Qini differs from the library.** The curve is the same. The library divides the area by the area of a perfect ranking, so its number has no unit. Ours stays in extra results per customer. Multiplying ours by the customer and treated counts, then dividing by the perfect area, gives the library's number exactly.

### Three hard questions

**1. You wrote both the tools and the artificial data. Could the same mistake be in both?**
It could, so there are three checks that do not depend on my artificial data. Small cases are worked out by hand. The Qini is compared with a library written by others. And shuffling the labels in the real data must give zero, whatever the data looks like. I also broke the tools on purpose in three ways, and the tests failed each time.

**2. What do your intervals leave out?**
They treat the policy as fixed. They cover the luck of which customers were in the test, not how the model might change with other training data. That is right for the held-back test, where one finished policy is scored. In phase 3, repeated random splits will show how much the model itself moves. The intervals also say nothing about other retailers or other years.

**3. Why not use the library, and why not rely on Qini alone?**
I want to be able to explain every line, and the library gives no intervals and handles only one email against none. My real question has two emails and a comparison between policies at a fixed number of emails. Qini averages over every possible volume, including ones nobody would choose. Policy value answers the actual decision, so it is the main measure and Qini supports it.

## Phase 3: targeting methods, development customers only

### What was done and why

1. **Compared seven policies**, from sending nothing to choosing an email for each person with an uplift model. Policies that pick people are compared at the same number of emails, so none wins just by sending more.
2. **Tried five uplift methods.** The two-model learner fits one visit model per group and subtracts. The X-learner first estimates each customer's own lift, then learns that lift. Each was tried in a simple version and with LightGBM. The `econml` causal forest is the outside check.
3. **Used 5-fold cross-validation, repeated 10 times.** Every customer is scored by models that never saw them. Repeating shows how much the answer depends on the random split.
4. **Fixed the rule for choosing a method before running it.** The rule picks the simplest method within one standard error of the highest. It is in the commit before the results.
5. **Did not tune the models.** All settings were fixed in advance. Tuning on data this noisy would mostly reward luck.

### What was found

- **No uplift method beat sending everyone the men's email.** The chosen one was 3.4 visits per 1,000 behind, and the interval (8.4 behind to 1.7 ahead) includes zero, so it is not shown to be worse either.
- **At 50% volume the chosen method did worse than the LightGBM likely visitors model,** by 7.1 per 1,000 (0.4 to 13.7). At 10% it beat a random pick by 4.6 (0.3 to 8.9). These are 2 of 16 intervals in that table, and some would miss zero by luck, so neither is a firm finding.
- **The reason is in the customers.** The men's email added about 65 visits per 1,000 both for people who had only bought men's items and for people who had only bought women's items. The women's email matched it for women's only buyers and did little for men's only buyers. So no large group is better off with the women's email, and choosing per person has little to gain.
- **One pattern is solid.** How well the women's email works depends on past purchases. It is far past the strict cutoff for 18 tests. No other customer trait passed.
- **Predictions were exaggerated.** For the men's email, predicted lift said almost nothing about real lift. For the women's email it pointed the right way, but was too spread out.

### Three hard questions

**1. Your ML did not win. Isn't this a failed project?**
The question was whether targeting is worth it here, and the answer so far is no. A company that knows this saves the cost of building and running a model. The data also shows why: the better email works about equally well for the two main groups. Targeting pays when customers respond differently, and that should be checked before building a model.

**2. Why did the simple logistic version do about as well as LightGBM and the causal forest?**
The real pattern is one simple split on past purchases, which a simple model can learn. The rest is mostly noise, and flexible models fit noise. In a test on artificial data, LightGBM's predicted lift for one person was off by about 27 visits per 1,000 on average, even with 30,000 customers.

**3. You compared many methods and volumes. How do you know the final result will not be luck?**
The method was chosen by a rule fixed before the comparison. The final test has one main comparison, written down before opening the held-back customers. The three volume comparisons use wider intervals. Everything else is reported but cannot decide the result.

## Phase 4, part 1: the final test

### What was done and why

The 32,001 held-back customers were opened once, after the analysis plan was committed and approved. All models were trained on the development customers only.

### What was found

- **Main result: we cannot tell them apart.** The uplift model was ahead of the men's email for everyone by 3.1 visits per 1,000, with an interval from 2.3 behind to 8.6 ahead. By the rule set in advance, use the simpler choice.
- **With fewer emails: also no clear difference** from the likely visitors model at 10%, 30% or 50%.
- **The customer pattern held.** The women's email added 81 visits per 1,000 among women's only buyers and 13 among men's only buyers. The difference is 68 (50 to 86).
- **None of the other four uplift methods** clearly beat the men's email for everyone either.

### Three hard questions

**1. The uplift model was behind in development and ahead in the final test. Which is right?**
Both agree with a small or zero difference. It was 3.4 behind, then 3.1 ahead, and both intervals include zero. The two results differ by about 6.5, which is about 1.7 times the standard error of that difference, so luck can explain it. This is why the rule uses the interval and not the sign.

**2. You found no difference. Does that prove the uplift model is no better?**
No. It could be up to about 9 visits per 1,000 better, or about 2 worse. The test could usually catch a gap of 7 or more. A gain of 3 could be real, and this data is too small to show it. The advice to use the simple choice is about cost and proof: a model has to be built and maintained, and there is no evidence yet that it pays.

**3. If the women's email clearly works better for some customers, why does targeting not win?**
It works better for women's buyers than for men's buyers. But what matters for the choice is whether it beats the men's email for the same person. For women's only buyers the two emails were about equal, 81 and 76 visits per 1,000. A difference between customers is only useful if it changes which email is best.

## Phase 4, part 2: how much data does uplift need?

### What was done and why

The email data is too small to show whether uplift would win with more customers. Criteo has about 14 million rows, so models were trained on random samples from 10,000 to 3 million rows, up to 20 times per size. Every model was scored on the same 4 million rows that no model trained on.

The rival is the common approach, which ranks people by their chance of visiting. Results are shown as the share of all extra visits captured, because Criteo changed the sampling and the real size of the effect cannot be known. The main test, treating the top 30%, and the meaning of "reliably better" were fixed before any result was seen.

### What was found

- **At 30%, the main test, uplift never reliably won.** Likely visitors captured about 92% of the possible gain with only 10,000 rows. Uplift caught up at about 1 million rows and never clearly passed it.
- **At 10%, uplift won with enough data.** The logistic two-model learner was reliably better from 100,000 rows, and the LightGBM versions from 300,000. At 3 million rows they captured 72% to 76%, against about 64% for likely visitors.
- **With little data uplift was worse and unstable.** At 10,000 rows and 30% treated, it was 19 to 26 points behind, and some samples were far worse than others.
- **Why:** an uplift model estimates a difference between two groups. That is a much smaller signal than the visit rate itself, so it needs far more data.

**Two checks were added after seeing the first results.** Without the weights for uneven treatment, the 30% answer is the same. The 10% win stays, although the LightGBM versions then need 1 million rows. Larger trees made uplift worse, not better, at 1 million rows. A full rerun gave exactly the same numbers.

### Three hard questions

**1. Uplift won at 10%. Why is that not the headline?**
Because 30% was fixed as the main test before the results. Three volumes, three methods and six sizes give many chances to find a win. The 10% result is large, grows steadily with data and survives the check without weights, so I believe it. But I report it as the second finding.

**2. How can predicting visits work so well for finding people the ad changes?**
In this data the two go together. People with almost no chance of visiting also cannot be moved much by an ad. The likely visitors model removes them, and that is most of the work when 30% are treated. When only 10% are treated, you have to choose among active people, and then it matters who would have come anyway.

**3. Does this mean a company needs 100,000 customers for uplift?**
No. That number belongs to this data, where about 5% visit and only 15% were untreated. The general lesson is the shape: uplift needs far more data than predicting visits, and it helps most when you can reach only a few people. A company should run its own calculation with its own rates.
