# Campaign Uplift

Most marketing models predict who will buy. Some of those people would have bought anyway. This project asks a different question: whose behavior does an email change, which email should they get, and is targeting worth it at all?

The short version is in the article: [Two emails, 64,000 customers, and a model I decided not to recommend](https://shudizhao.com/posts/email-uplift.html).

## What it found

**1. The uplift model did not clearly beat sending everyone the better email.** On 32,001 customers held back for one final test, it was ahead by 3.1 visits per 1,000, with a 95% interval from 2.3 behind to 8.6 ahead. By the rule written before the test, use the simpler choice.

**2. Customers responded differently, but that did not change the best choice.** The women's email worked well for people who had bought women's items and did little for people who had only bought men's. But the men's email worked about as well for both.

![Extra visits from each email by what customers bought before](docs/results/final-test-who-responds.png)

**3. Uplift needs a lot of data and a small audience.** On 14 million rows of ad data, picking likely visitors already caught about 92% of the possible gain when 30% of people could be reached. Uplift never reliably beat that. When only 10% could be reached, uplift won, but it needed 100,000 to 300,000 training rows.

![Share of extra visits captured by training size](docs/results/scale-sample-size.png)

**Limits.** One retailer, 2008, two emails, two weeks of results. Purchases and spend were too noisy to compare policies. The ad data was resampled by its publisher, so it can compare methods but cannot show how well the ads worked.

## Run it

Needs macOS or Linux with Python 3.13. Raw data goes to `UPLIFT_LOCAL_DIR`, outside this repo. The ad data is a 311 MB download.

```
make setup    # environment
make data     # download both files and check them
make phase1   # data checks, average effects, split
make phase2   # test the measuring tools on data with known answers
make phase3   # compare targeting methods, development customers only (about 90 seconds)
make final-test REASON="reproduce the result"   # opens the held-back customers and logs it
make scale    # sample-size study, about 15 minutes
make charts
make test     # about a minute
```

Tests that need real customers are skipped until `make phase1` has run.

Results: [phase 1](docs/results/phase1.md), [phase 2](docs/results/phase2.md), [phase 3](docs/results/phase3.md), [final test](docs/results/final-test.md), [sample-size study](docs/results/scale.md). Plan for the final test: [docs/analysis-plan.md](docs/analysis-plan.md). Reasoning: [docs/explain.md](docs/explain.md). What changed along the way: [docs/build-log.md](docs/build-log.md).

## Data

Neither file is stored here. `make data` fetches them from the source.

- **Hillstrom email test**, by Kevin Hillstrom, [MineThatData](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html). 64,000 past customers of one retailer, 2008. It tests emails, not discounts.
- **Criteo uplift v2.1**, from [Criteo](https://huggingface.co/datasets/criteo/criteo-uplift), described in Diemert and others, 2018. License CC BY-NC-SA 4.0, non-commercial use. Criteo changed the sampling, so the file cannot show how well the ads really worked. It is used here only to compare methods.

## License

The code is under the [MIT license](LICENSE).

The results made from Criteo's data are not. They are shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), the same license as the data: the sample-size study (`docs/results/scale.md`, `scale.json` and `scale-sample-size.png`) and the Criteo parts of `docs/results/phase1.md` and `phase1.json`. The two datasets keep their owners' terms.

Built with Claude Code.
