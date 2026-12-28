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
